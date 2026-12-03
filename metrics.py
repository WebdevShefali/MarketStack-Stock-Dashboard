from collections import defaultdict

import pandas as pd


def _day(row):
    return str(row["date"])[:10]


def daily_changes(rows):
    """Latest close and daily % change per symbol, from adj_close of the two newest days."""
    by_symbol = defaultdict(list)
    for row in rows:
        by_symbol[row["symbol"]].append(row)
    out = {}
    for symbol, bars in by_symbol.items():
        bars = sorted(bars, key=_day, reverse=True)
        latest = bars[0]
        pct = None
        if len(bars) > 1 and bars[1]["adj_close"]:
            pct = (latest["adj_close"] / bars[1]["adj_close"] - 1) * 100
        out[symbol] = {"date": _day(latest), "close": latest["close"], "pct": pct}
    return out


def price_frame(rows, as_percent=False):
    """One adj_close column per symbol, indexed by date."""
    df = pd.DataFrame(
        [{"date": _day(r), "symbol": r["symbol"], "adj_close": r["adj_close"]} for r in rows]
    )
    if df.empty:
        return df
    wide = df.pivot_table(index="date", columns="symbol", values="adj_close").sort_index()
    if as_percent:
        wide = wide / wide.bfill().iloc[0] * 100 - 100
    return wide


def pick_price(bar):
    """Intraday: use whichever price field is filled. Do not build on `last`."""
    for field in ("close", "marketstack_last"):
        if bar.get(field) is not None:
            return bar[field]
    return None
