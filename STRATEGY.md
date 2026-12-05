# STRATEGY.md — BTC Ledger, account 1 (trend following)

## Idea

Hold BTC by default. Only step into an altcoin (ETH, SOL or RAY, quoted in
BTC) when its trend against BTC is clearly up, and step back to BTC as soon
as that trend breaks. The score is final BTC × (1 − worst drawdown), so
avoiding drawdowns matters as much as catching rises: the bot would rather
sit in BTC than ride an altcoin down.

## Signals (per asset, on 15-minute closes quoted in BTC)

- **Trend:** the 12-candle (3 h) moving average of closes vs the 32-candle
  (8 h) moving average. Uptrend = fast average more than 0.5% above slow.
- **Confirmation:** the close is more than 1% above the close 8 candles
  (2 h) earlier, and the current candle closed up (close > open).
- **Warm-up:** nothing trades until an asset has 32 closes of history.

## Entries

Buy **30% of total holdings** when the trend is up, momentum confirms, the
candle closed up, the asset is not already held, no re-entry cooldown is
running (1 h after selling that asset), and fewer than 3 positions are open
or pending. At most one position per asset.

## Exits

Sell **100%** of a position when any of these fires:

- the fast average falls back below the slow average (trend broken), or
- 2 h momentum drops below −1%, or
- the close falls more than 5% under the highest close since entry
  (trailing stop).

A 1-hour cooldown after each sell keeps the bot from buying straight back
into a whipsaw; each round trip costs 0.3% per trade in fees.

## Bookkeeping

- All price comparisons use exact integers (cross-multiplied sums); no
  floats, no randomness, no clock, no network — two runs answer identically.
- An order fills at the next candle's open, so a pending order is treated
  as filled only when the asset's next line closes exactly one step later.
  A gap means the order was rejected and nothing changed.
- The bot never trades BTC itself (its lines are never sent) and never
  uses volume (always "0") or high/low (information only).

## Practice-window result (local replay, exact-integer engine)

On the kit's practice window (2026-12-01 00:15Z – 2026-12-04 00:00Z,
288 steps): final **1.039457 BTC**, worst drawdown **1.78%**, score
**1.020912 BTC**, **10 filled trades**. The one-candle momentum baseline
scores 0.620892 BTC on the same window.
