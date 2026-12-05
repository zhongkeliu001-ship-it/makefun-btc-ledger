#!/usr/bin/env python3
"""BTC Ledger bot, account 1: trend following (acct1).

Protocol (agent-fun/btc-ledger/v1): one JSON candle line per asset on stdin,
one JSON decision line on stdout, in lockstep, until stdin closes.
  in:  {"asset":"ETH","t":<close ms>,"open":"...","high":"...","low":"...","close":"...","volume":"0"}
       prices are decimal integer strings in pBTC (10^-12 BTC) per whole unit.
  out: {"action":"hold"} | {"action":"buy","pct":N} | {"action":"sell","pct":N}, N whole 20..100.
Anything else counts as a hold. Read lines until EOF, then exit. Standard library only.

Strategy -- trend following, per asset, all comparisons in exact integers
(no floats touch a price):
  * Trend: 12-candle (3h) moving average of closes vs 32-candle (8h) average.
    Uptrend when the fast average beats the slow one by more than 0.5%.
  * Confirmation: the close is more than 1% above the close 8 candles ago
    (2h momentum) and this candle itself closed up (close > open).
  * Entry: buy 30% of total holdings when in an uptrend with confirmation,
    not already holding, not inside the 1h re-entry cooldown after a sell,
    and fewer than 3 positions open or pending.
  * Exit (sell 100%): the fast average falls back below the slow one, or
    2h momentum drops below -1%, or the close falls more than 5% under the
    highest close seen since entry (trailing stop).
  * Nothing is traded before 32 closes of history exist for an asset.
  * A pending order is treated as filled only when the asset's next line
    closes exactly one step (15 min) later; a gap means it was rejected
    (no_candle) and nothing changed. Deterministic: no randomness, no time,
    no network, no environment reads.

The grader runs `python3 -P -s /bot/main.py` with this directory at /bot.
"""

import json
import sys

STEP_MS = 15 * 60_000
BUY_PCT = 30
SELL_PCT = 100

FAST_N = 12          # fast average window, candles (3h)
SLOW_N = 32          # slow average window, candles (8h)
MOM_N = 8            # momentum lookback, candles (2h)
# Thresholds as integer per-mille, compared by cross-multiplication.
ENTRY_EDGE_PM = 5    # fast average must beat slow by > 0.5%
MOM_UP_PM = 10       # close must beat the close MOM_N ago by > 1%
MOM_DOWN_PM = 10     # exit when momentum is worse than -1%
TRAIL_PM = 50        # trailing stop: close > 5% under the peak since entry
COOLDOWN_STEPS = 4   # do not re-buy an asset within 4 steps (1h) of selling it
MAX_POSITIONS = 3    # at most three assets held or pending at once

HOLD = {"action": "hold"}


class AssetState:
    """One asset's view: its close history and what the bot thinks it holds."""

    def __init__(self):
        self.closes = []        # closes seen, oldest first, as ints (pBTC)
        self.held = False       # a buy filled and no sell filled since
        self.pending = None     # ("buy"|"sell", t of the line it was decided on)
        self.peak = 0           # highest close since the current entry filled
        self.last_sell_step = -10 ** 9

    def settle(self, t, open_now):
        """Apply the pending order if this line is the very next step.

        A fill happens at this candle's open, so a filled buy starts its
        trailing-stop peak at that open price.
        """
        pending = self.pending
        if pending is not None and t == pending[1] + STEP_MS:
            self.held = pending[0] == "buy"
            if self.held:
                self.peak = open_now
        self.pending = None


def _valid_price(s):
    return (
        isinstance(s, str)
        and s.isascii()
        and s.isdigit()
        and 0 < len(s) <= 20
    )


# One state object per asset, created on first sight.
_states = {}


def decide(line):
    """The decision for one candle line. Unreadable lines are answered hold."""
    try:
        candle = json.loads(line)
    except (ValueError, RecursionError):
        return HOLD
    if not isinstance(candle, dict):
        return HOLD
    asset = candle.get("asset")
    t = candle.get("t")
    open_s = candle.get("open")
    close_s = candle.get("close")
    if not isinstance(asset, str) or type(t) is not int:
        return HOLD
    if not _valid_price(open_s) or not _valid_price(close_s):
        return HOLD

    state = _states.setdefault(asset, AssetState())
    open_p = int(open_s)
    close_p = int(close_s)
    state.settle(t, open_p)

    closes = state.closes
    closes.append(close_p)
    step = t // STEP_MS

    if state.held and close_p > state.peak:
        state.peak = close_p

    # Warm-up: no signal until the slow average has a full window.
    # Sitting in BTC while the averages form is the whole point of the
    # warm-up: an early guess would be noise, and BTC is the safe seat.
    if len(closes) < SLOW_N:
        return HOLD

    fast_sum = sum(closes[-FAST_N:])
    slow_sum = sum(closes[-SLOW_N:])
    # fast average vs slow average, cross-multiplied so no division happens:
    # fast_sum / FAST_N against slow_sum / SLOW_N.
    fast_gt_slow = fast_sum * SLOW_N > slow_sum * FAST_N
    fast_beats_slow = fast_sum * SLOW_N * 1000 > slow_sum * FAST_N * (1000 + ENTRY_EDGE_PM)
    old_close = closes[-MOM_N - 1]
    mom_up = close_p * 1000 > old_close * (1000 + MOM_UP_PM)
    mom_down = close_p * 1000 < old_close * (1000 - MOM_DOWN_PM)
    trail_hit = state.held and close_p * 1000 < state.peak * (1000 - TRAIL_PM)

    if state.held:
        if not fast_gt_slow or mom_down or trail_hit:
            state.pending = ("sell", t)
            state.last_sell_step = step
            return {"action": "sell", "pct": SELL_PCT}
        return HOLD

    # Not holding: buy only into a confirmed uptrend.
    if (
        fast_beats_slow
        and mom_up
        and close_p > open_p
        and step - state.last_sell_step >= COOLDOWN_STEPS
    ):
        open_positions = sum(
            1 for s in _states.values() if s.held or s.pending is not None
        )
        if open_positions < MAX_POSITIONS:
            state.pending = ("buy", t)
            return {"action": "buy", "pct": BUY_PCT}
    return HOLD


def main():
    """Answer every line on stdin with one decision line on stdout, flushed
    at once, until end of input."""
    src = sys.stdin.buffer
    out = sys.stdout
    while True:
        raw = src.readline()
        if not raw:
            return
        line = raw.decode("utf-8", errors="replace").rstrip("\r\n")
        out.write(json.dumps(decide(line), separators=(",", ":")) + "\n")
        out.flush()


main()
