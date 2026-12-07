"""SPY opening-range breakout research. Simulated fills only."""
import math
from collections import deque

LABEL = "SPY opening-range breakout"


def session(day, bars, balance, cost, complete=True):
    """Bars are consecutive regular-session [open, high, low, close] candles."""
    if not math.isfinite(balance) or balance <= 0 or not 0 <= cost < 1:
        raise ValueError("Invalid balance or per-side cost")
    for bar in bars:
        if (len(bar) != 4 or any(not isinstance(value, (int, float)) or
                not math.isfinite(value) or value <= 0 for value in bar)
                or not bar[2] <= min(bar[0], bar[3]) <= max(bar[0], bar[3]) <= bar[1]):
            raise ValueError("Invalid OHLC candle")
    cash, units = balance, 0.
    fills, traded = [], False
    if not bars:
        return dict(day=day, bars=0, value=balance, symbol=None, units=0, halted=False, fills=[])
    range_high, stop = bars[0][1], bars[0][2]
    for i in range(1, len(bars)):
        opening, high, low, close = bars[i]
        if (not traded and i > 1 and bars[i - 1][3] > range_high
                and opening > stop and not (complete and i == len(bars) - 1)):
            risk_per_share = opening - stop + cost * (opening + stop)
            units = min(balance * .005 / risk_per_share, cash / (opening * (1 + cost)))
            cash -= units * opening * (1 + cost)
            fills.append([day, i, "Buy", opening, cash, "SPY", "Opening range breakout"])
            traded = True
        if units and low <= stop:
            price = min(opening, stop)
            cash += units * price * (1 - cost)
            units = 0.
            fills.append([day, i, "Sell", price, cash, "SPY", "Opening range stop"])
        if units and complete and i == len(bars) - 1:
            cash += units * close * (1 - cost)
            units = 0.
            fills.append([day, i, "Sell", close, cash, "SPY", "Session close"])
    return dict(day=day, bars=len(bars), value=cash + units * bars[-1][3],
                symbol="SPY" if units else None, units=units, halted=False, fills=fills)


def replay(days, market, cost):
    """Market maps dates to [session_start_timestamp, OHLC candles]."""
    balance = peak = 100.
    drawdown, fills = 0., 0
    history, activity = [], deque(maxlen=20)
    entries = 0
    for day in days:
        result = session(day, market[day][1], balance, cost)
        balance = result["value"]
        history.append([day, balance])
        activity.extend(result["fills"])
        fills += len(result["fills"])
        entries += sum(fill[2] == "Buy" for fill in result["fills"])
        peak = max(peak, balance)
        drawdown = min(drawdown, balance / peak - 1)
    return dict(rows=[[LABEL, balance, drawdown, fills]], history=history,
                activity=list(activity), entries={"Opening range breakout": entries})
