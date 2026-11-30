"""Deterministic cbBTC strategy for Make.fun's one-minute paper replay."""

from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent / "vendor"))
from makefun_bars import BPS, run

SYMBOL = "CBBTC"
EMA_ALPHA = 2 / 13
ENTER_TREND_BPS = 36
EXIT_TREND_BPS = -45
TREND_WEIGHT_BPS = 8_800
TACTICAL_NOTIONAL = 104_000_000
REBALANCE_BARS = 10
CORE_RESET_THRESHOLD = 230_000_000
MAX_SLIPPAGE_BPS = 250


class Scalper:
    def __init__(self):
        self.ema = None
        self.in_trend = False
        self.last_fill = -REBALANCE_BARS

    def on_batch(self, state, batch):
        if any(
            fill["symbol"] == SYMBOL and fill["status"] == "filled"
            for fill in batch["fills"]
        ):
            self.last_fill = batch["seq"]

        bar = next((bar for bar in batch["bars"] if bar["symbol"] == SYMBOL), None)
        if bar is None:
            return []

        close = int(bar["c"])
        if self.ema is None:
            self.ema = close
        else:
            self.ema += EMA_ALPHA * (close - self.ema)
        strength_bps = (close / self.ema - 1) * BPS
        if self.in_trend:
            self.in_trend = strength_bps > EXIT_TREND_BPS
        else:
            self.in_trend = strength_bps >= ENTER_TREND_BPS

        if state.warming_up:
            return []

        holding = state.positions.get(SYMBOL)
        quantity = holding.qty if holding else 0
        position_value = state.value(SYMBOL, quantity)
        core = state.equity * TREND_WEIGHT_BPS // BPS if self.in_trend else 0
        reset_core = abs(core - position_value) > CORE_RESET_THRESHOLD
        if not reset_core and batch["seq"] - self.last_fill < REBALANCE_BARS:
            return []

        # Rebalance the tactical sleeve only after its last confirmed fill.
        target = core
        if not reset_core and position_value < core + TACTICAL_NOTIONAL // 2:
            target += TACTICAL_NOTIONAL

        delta = target - position_value
        minimum = int(state.hello["fees"]["min_notional_quote_units"])
        if delta > 0:
            spend = min(delta, state.cash, state.weight_room(SYMBOL))
            if spend >= minimum:
                return [{
                    "side": "buy",
                    "symbol": SYMBOL,
                    "notional_quote_units": spend,
                    "max_slippage_bps": MAX_SLIPPAGE_BPS,
                }]

        if delta < 0 and quantity:
            sell_quantity = quantity if target == 0 else quantity * -delta // position_value
            if sell_quantity and (
                sell_quantity == quantity or state.value(SYMBOL, sell_quantity) >= minimum
            ):
                return [{
                    "side": "sell",
                    "symbol": SYMBOL,
                    "qty": sell_quantity,
                    "max_slippage_bps": MAX_SLIPPAGE_BPS,
                }]

        return []


if __name__ == "__main__":
    run(Scalper().on_batch)
