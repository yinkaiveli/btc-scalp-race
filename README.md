# cbBTC paper scalper

A deterministic Python strategy for one-minute cbBTC/USDC bars from
[Make.fun's BTC Scalp Race](https://make.fun/bounty/btc-race-4h-20261129-1500).
This portfolio project runs on paper. The contest closed November 30, 2026
at 15:00 UTC without an entry from this project.

## Strategy

The bot keeps a 12-period exponential moving average of closed bars. When
price rises 36 basis points above the EMA, it targets an 88% core allocation.
It exits that regime when price falls 45 basis points below the EMA. Between
large core adjustments, it alternates a 104 USDC tactical position around
the core, at least ten batches after its latest confirmed fill.

Orders fill at the next bar's open and pay the simulator's fees, slippage, and
pool impact. The bot reads JSON Lines from stdin and emits protocol replies on
stdout. It needs Python 3.13 and the vendored SDK from the official kit.
There are no pip dependencies, credentials, wallet connections, or fees to run it.

## Reproduce the backtest

Download the official development kit from the bounty page. With Node and
Docker available, run this from the extracted kit directory.

```sh
node cli/makefun.mjs grade-local --kit . --bot /path/to/btc-scalp-race --driver docker
```

For a local process run with a Python 3.13 executable named `python3.13` on
PATH, replace `docker` with `process`. Use `--worktree` to grade uncommitted
files. The grader verifies the kit, reconstructs bars from pool-state samples,
and replays the bot twice.

## Development backtest

The official kit verified 29 files and re-derived 1,440 bars from 43,129
pool-state samples. The two executions produced identical action logs.

| Metric | Official dev dataset |
| --- | ---: |
| Starting equity | 1,000.000000 USDC |
| Net PnL | +2.799229 USDC |
| Filled orders | 132 |
| Rejected orders | 0 |
| Maximum drawdown | 1.348571% |
| Net PnL with twice the fees | -3.392915 USDC |

The local run used the kit's unisolated process driver with CPython 3.14.10
through a local executable alias because CPython 3.13 and Docker were
unavailable. CPython 3.13 is the contest runtime and remains unverified
for this port. The action log SHA-256 was
`9d055656230a85013395f3ad9bc15b808d4e76aa79dbaf7eb7505cd932e31c6a`.

## Evaluation scope

Parameters were tuned on the 24-hour dev dataset. Five of six four-hour
slices from that dataset lost money in the approximate tuning replay. These
are in-sample checks. There is no official race-window score.

See [sanitized build transcript excerpts](BUILD_TRANSCRIPT.md) for the public
build record.
