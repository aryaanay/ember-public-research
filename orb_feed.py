"""Public SPY data and paper opening-range report. No account access."""
import json
import math
from datetime import datetime, timezone
from urllib.request import Request, urlopen
import orb

URL = "https://query1.finance.yahoo.com/v8/finance/chart/SPY?range=1mo&interval=15m"


def collect(now):
    with urlopen(Request(URL, headers={"User-Agent": "EmberResearch/1.0"}), timeout=20) as response:
        payload = json.loads(response.read(4_000_000))
    result = payload["chart"]["result"][0]
    meta = result["meta"]
    if (meta["symbol"] != "SPY" or meta["dataGranularity"] != "15m"
            or meta["exchangeTimezoneName"] != "America/New_York"):
        raise ValueError("Unexpected SPY feed")
    quote = result["indicators"]["quote"][0]
    grouped = {}
    for index, stamp in enumerate(result["timestamp"]):
        if stamp + 900 > now:
            continue
        candle = [quote[key][index] for key in ("open", "high", "low", "close")]
        if any(type(value) not in (int, float) or not math.isfinite(value) or value <= 0 for value in candle):
            continue
        day = datetime.fromtimestamp(stamp, timezone.utc).date().isoformat()
        grouped.setdefault(day, []).append((stamp, candle))
    complete = {}
    for day, rows in grouped.items():
        rows.sort()
        start = rows[0][0]
        if (len(rows) == 26 and start % 86400 in (48600, 52200)
                and all(stamp == start + i * 900 for i, (stamp, _) in enumerate(rows))):
            complete[day] = [start, [bar for _, bar in rows]]
    if not complete:
        raise ValueError("No complete regular SPY sessions")
    return complete


def report(market):
    days = sorted(market)
    split = len(days) // 2
    past, future = days[:split], days[split:]
    result = dict(universe=["SPY"], minutes=15, last=days[-1],
                  status="SPY completed-session research; chronological holdout",
                  historical_sessions=len(past), forward_sessions=len(future))
    for key, dates in (("historical", past), ("forward", future)):
        result[key] = orb.replay(dates, market, .002)
        result[key + "_stress"] = orb.replay(dates, market, .006)
    result["limitations"] = "One month of delayed public bars; half days skipped; holdout is historical; no profitability claim."
    result["checked"] = datetime.now(timezone.utc).isoformat()
    return result


if __name__ == "__main__":
    import time
    from pathlib import Path
    result = report(collect(time.time()))
    Path("latest.json").write_text(json.dumps(result, allow_nan=False, indent=2), encoding="utf-8")
    print(result["status"])


def hosted_report():
    """Fetch public research, rejecting stale or malformed output."""
    url = "https://raw.githubusercontent.com/aryaanay/ember-public-research/main/latest.json"
    with urlopen(Request(url, headers={"User-Agent": "EmberResearch/1.0"}), timeout=15) as response:
        data = json.loads(response.read(1_000_000))
    checked = datetime.fromisoformat(data["checked"])
    if not 0 <= (datetime.now(timezone.utc) - checked).total_seconds() <= 345600:
        raise ValueError("Stale hosted report")
    if data.get("universe") != ["SPY"] or data.get("minutes") != 15:
        raise ValueError("Unexpected hosted report")
    for key in ("historical", "forward", "historical_stress", "forward_stress"):
        if not isinstance(data[key]["rows"], list) or not isinstance(data[key]["history"], list):
            raise ValueError("Malformed hosted report")
    return data
