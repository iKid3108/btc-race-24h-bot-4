"""Deterministic cbBTC/USDC recovery bot for make.fun's 24-hour BTC race.

Rules, all integer math, no clock, no randomness, no model calls:
- watch the close of every 1-minute bar;
- buy when the close crosses up through the lowest close of the previous
  90 bars plus a recovery margin;
- the first entry spends all cash, later entries spend half of the cash;
- exit the whole position when the close falls 1% below the best close
  seen since entry;
- at most three entries, at least 30 bars between them, and no new
  entries once $15 of realised loss has accumulated;
- no entries after bar 1380; a small $5 buy at bar 1380 if nothing has
  traded yet, so the run always records a trade;
- skip entries on bars whose pool depth is below $400,000.
"""

import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "vendor"))
import makefun_bars

SYMBOL = "CBBTC"
LOOKBACK = 90
RECOVERY_BPS = 180
TRAIL_BPS = 100
MAX_ENTRIES = 3
COOLDOWN_BARS = 30
MAX_REALISED_LOSS_QUOTE = 15_000_000
CUTOFF_BAR = 1380
FALLBACK_QUOTE = 5_000_000
DEPTH_FLOOR_RAW = 400_000_000_000
MAX_SLIPPAGE_BPS = 200
MIN_NOTIONAL_QUOTE = 1_000_000


class Trader:
    """Per-run state, all of it derived from the bars the harness sent."""

    def __init__(self):
        self.closes = []
        self.bar = -1
        self.entries = 0
        self.last_buy_bar = -1000000
        self.realised = 0
        self.best_since_entry = None
        self.pending_sell = None


TRADER = Trader()


def on_batch(state, batch):
    if state.warming_up:
        return []
    TRADER.bar += 1
    bar = None
    for candidate in batch["bars"]:
        if candidate["symbol"] == SYMBOL:
            bar = candidate
            break
    if bar is None:
        return []
    close = int(bar["c"])
    holding = state.positions.get(SYMBOL)
    if TRADER.pending_sell is not None:
        cost, cash_then = TRADER.pending_sell
        if holding is None:
            TRADER.realised += state.cash - cash_then - cost
        TRADER.pending_sell = None
    if holding is not None:
        if TRADER.best_since_entry is None or close > TRADER.best_since_entry:
            TRADER.best_since_entry = close
    else:
        TRADER.best_since_entry = None
    orders = []
    if holding is not None and TRADER.best_since_entry is not None:
        if close * 10000 < TRADER.best_since_entry * (10000 - TRAIL_BPS):
            orders.append(
                {
                    "side": "sell",
                    "symbol": SYMBOL,
                    "qty": holding.qty,
                    "max_slippage_bps": MAX_SLIPPAGE_BPS,
                }
            )
            TRADER.pending_sell = (holding.cost, state.cash)
            TRADER.closes.append(close)
            return orders

    if holding is None and TRADER.entries < MAX_ENTRIES and TRADER.bar < CUTOFF_BAR:
        prev = TRADER.closes
        if (
            len(prev) >= LOOKBACK
            and TRADER.bar - TRADER.last_buy_bar >= COOLDOWN_BARS
            and TRADER.realised > -MAX_REALISED_LOSS_QUOTE
        ):
            low = min(prev[-LOOKBACK:])
            threshold = low * (10000 + RECOVERY_BPS) // 10000
            depth = state.depth_at(SYMBOL)
            deep_enough = depth is not None and min(depth) >= DEPTH_FLOOR_RAW
            if prev[-1] <= threshold < close and deep_enough:
                if TRADER.entries == 0:
                    amount = state.cash
                else:
                    amount = state.cash // 2
                if amount >= MIN_NOTIONAL_QUOTE:
                    orders.append(
                        {
                            "side": "buy",
                            "symbol": SYMBOL,
                            "notional_quote_units": amount,
                            "max_slippage_bps": MAX_SLIPPAGE_BPS,
                        }
                    )
                    TRADER.entries += 1
                    TRADER.last_buy_bar = TRADER.bar
    if (
        not orders
        and holding is None
        and TRADER.entries == 0
        and TRADER.bar == CUTOFF_BAR
    ):
        amount = FALLBACK_QUOTE if state.cash >= FALLBACK_QUOTE else state.cash
        if amount >= MIN_NOTIONAL_QUOTE:
            orders.append(
                {
                    "side": "buy",
                    "symbol": SYMBOL,
                    "notional_quote_units": amount,
                    "max_slippage_bps": MAX_SLIPPAGE_BPS,
                }
            )
            TRADER.entries += 1
            TRADER.last_buy_bar = TRADER.bar
    TRADER.closes.append(close)
    return orders


makefun_bars.run(on_batch)
