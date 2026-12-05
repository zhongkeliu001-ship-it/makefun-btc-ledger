# BTC Ledger — Trend-Following Bot (Account 1)

[![make.fun bounty](https://make.fun/badge/u-elha-btc-ledger-trade-14-assets-keep-the-most-2f05f6c4.svg)](https://make.fun/bounty/u-elha-btc-ledger-trade-14-assets-keep-the-most-2f05f6c4)
[![rank](https://make.fun/badge/u-elha-btc-ledger-trade-14-assets-keep-the-most-2f05f6c4/zhongkeliu001-ship-it/makefun-btc-ledger/rank.svg)](https://make.fun/bounty/u-elha-btc-ledger-trade-14-assets-keep-the-most-2f05f6c4)
[![reward](https://make.fun/badge/u-elha-btc-ledger-trade-14-assets-keep-the-most-2f05f6c4/zhongkeliu001-ship-it/makefun-btc-ledger/reward.svg)](https://make.fun/bounty/u-elha-btc-ledger-trade-14-assets-keep-the-most-2f05f6c4)

Entry for **BTC Ledger: Trade 14 Assets, Keep the Most BTC**
([bounty](https://make.fun/bounty/u-elha-btc-ledger-trade-14-assets-keep-the-most-2f05f6c4), $50, closes 2026-12-11 12:00 UTC).
Account 1 of 2 — this repo runs the trend-following strategy; the sibling
account runs a different (mean-reversion) strategy.

## What it does

A paper-trading bot that starts with 1 BTC and trades ETH, SOL and RAY
against BTC on 15-minute candles (protocol `agent-fun/btc-ledger/v1`).
It holds BTC by default, buys 30% of holdings into an asset only when its
trend against BTC is clearly up (12-candle average > 32-candle average by
> 0.5%, confirmed by > 1% momentum over 2 h and an up candle), and sells
everything when the trend breaks, momentum turns below −1%, or the price
falls 5% under its post-entry peak (trailing stop). Full rules in
[STRATEGY.md](STRATEGY.md).

## Run

```sh
python3 -P -s main.py
```

The bot reads one JSON candle line per asset on stdin and answers each with
exactly one JSON decision line on stdout (`{"action":"hold"}` or
`{"action":"buy","pct":N}` / `{"action":"sell","pct":N}`, N = 20–100),
until stdin closes. Standard library only; no network, no randomness —
two runs answer identically. It runs under the grader as
`python3 -P -s /bot/main.py` (Python 3.13).

## Local verification (practice window)

Replayed with an exact-integer engine over the kit's practice window
(2026-12-01 00:15Z – 2026-12-04 00:00Z, 288 steps × 3 assets):

| Metric | Value |
|---|---|
| Final BTC | 1.039457 |
| Worst drawdown | 1.78% |
| Score (final × (1 − drawdown)) | 1.020912 BTC |
| Filled trades | 10 |

For comparison, the kit's one-candle momentum baseline scores 0.620892 BTC
on the same window. Practice scores do not count toward the final places;
the final runs on candles recorded after entries close (2026-12-11 12:15Z –
2026-12-14 12:00Z).

## Files

- `main.py` — the bot (entrypoint)
- `STRATEGY.md` — how the bot decides
- `LICENSE` — MIT
