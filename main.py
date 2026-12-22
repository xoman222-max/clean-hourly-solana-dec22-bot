"""Clean Hourly Solana paper bot: near-full exposure, cross-sectional reversal tilt.

Design notes (written for this entry):
- The prize requires beating buy-and-hold, so sitting in cash forfeits the
  baseline's return. This bot targets 97% exposure from the first tradable
  bar and never de-risks into cash; it only rotates *between* assets.
- Weights blend an equal-weight anchor (40%) with a reversal tilt (60%):
  assets that fell most over the trailing 24 hourly bars get more weight,
  scaled down by their recent hourly volatility (inverse-vol^0.5). Hourly
  crypto cross-sections mean-revert more than they trend at this horizon,
  and the equal anchor keeps any single call from dominating.
- Rebalance every 12 tradable bars, only when a position is at least 0.5%
  of equity away from target, to keep fee/slippage drag small.
- Per-asset weight is capped at 24% of equity (harness cap is 25%).
- Deterministic: no clock, no environment, no randomness.
"""

import math
import os
import statistics
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "vendor"))
import makefun_bars

TARGET_EXPOSURE = 0.97
EQUAL_ANCHOR = 0.40
REVERSAL_SHARE = 0.60
LOOKBACK = 24
TEMPERATURE = 0.04
VOL_POWER = 0.5
MAX_WEIGHT = 0.24
REBALANCE_EVERY = 12
BAND_FRACTION = 0.005
MAX_SLIPPAGE_BPS = 500

history = {}  # symbol -> list of closes (ints), oldest first
tradable_bars = 0
pending_buy = False  # sells filled last bar; spend the proceeds this bar


def record(state, batch):
    for bar in batch["bars"]:
        history.setdefault(bar["symbol"], []).append(int(bar["c"]))


def target_weights(symbols):
    """Target weight per symbol, summing to TARGET_EXPOSURE."""
    if not symbols:
        return {}
    scores = {}
    for sym in symbols:
        closes = history.get(sym, [])
        if len(closes) >= 2 and closes[-1] > 0:
            ref = closes[-1 - min(LOOKBACK, len(closes) - 1)]
            reversal = -math.log(closes[-1] / ref) if ref > 0 else 0.0
            rets = [
                math.log(closes[i] / closes[i - 1])
                for i in range(max(1, len(closes) - LOOKBACK), len(closes))
                if closes[i] > 0 and closes[i - 1] > 0
            ]
            vol = statistics.pstdev(rets) if len(rets) > 2 else 0.01
            vol = max(vol, 0.0005)
        else:
            reversal = 0.0
            vol = 0.01
        scores[sym] = (reversal, vol)
    best = max(v[0] for v in scores.values())
    raw = {
        sym: math.exp((rev - best) / TEMPERATURE) * (0.01 / vol) ** VOL_POWER
        for sym, (rev, vol) in scores.items()
    }
    total_raw = sum(raw.values()) or 1.0
    weights = {
        sym: TARGET_EXPOSURE
        * (EQUAL_ANCHOR / len(symbols) + REVERSAL_SHARE * raw[sym] / total_raw)
        for sym in symbols
    }
    # Cap any overweight name and hand the excess to the rest, repeatedly.
    for _ in range(12):
        over = [s for s in symbols if weights[s] > MAX_WEIGHT]
        if not over:
            break
        excess = sum(weights[s] - MAX_WEIGHT for s in over)
        for s in over:
            weights[s] = MAX_WEIGHT
        under = [s for s in symbols if weights[s] < MAX_WEIGHT]
        if not under:
            break
        for s in under:
            weights[s] += excess / len(under)
    return weights


def on_batch(state, batch):
    global tradable_bars, pending_buy
    record(state, batch)
    if state.warming_up:
        return []
    bar_index = tradable_bars
    tradable_bars += 1
    buy_only = pending_buy
    pending_buy = False
    if not buy_only and bar_index % REBALANCE_EVERY != 0:
        return []
    symbols = [s for s in state.symbols if state.close(s) is not None]
    if not symbols or state.equity <= 0:
        return []
    weights = target_weights(symbols)
    band = max(1, int(state.equity * BAND_FRACTION))
    orders = []
    # Sells first in the reply; sale proceeds cannot fund same-bar buys, so
    # after a selling rebalance the buys are finished on the next bar
    # (pending_buy), keeping exposure near target instead of idling in cash.
    for sym in symbols if not buy_only else []:
        held = state.positions.get(sym)
        if not held or held.qty <= 0:
            continue
        current = state.value(sym, held.qty)
        target = int(weights[sym] * state.equity)
        if current - target > band and current > 0:
            sell_qty = held.qty * (current - target) // current
            if sell_qty > 0:
                orders.append(
                    {
                        "side": "sell",
                        "symbol": sym,
                        "qty": sell_qty,
                        "max_slippage_bps": MAX_SLIPPAGE_BPS,
                    }
                )
    cash = state.cash
    for sym in symbols:
        held = state.positions.get(sym)
        current = state.value(sym, held.qty) if held else 0
        target = int(weights[sym] * state.equity)
        gap = target - current
        if gap > band and cash > band:
            spend = min(gap, cash, state.weight_room(sym))
            if spend > band:
                orders.append(
                    {
                        "side": "buy",
                        "symbol": sym,
                        "notional_quote_units": spend,
                        "max_slippage_bps": MAX_SLIPPAGE_BPS,
                    }
                )
                cash -= spend
    if any(o["side"] == "sell" for o in orders):
        pending_buy = True
    return orders[: state.hello["caps"]["max_orders_per_bar"]]


if __name__ == "__main__":
    makefun_bars.run(on_batch)
