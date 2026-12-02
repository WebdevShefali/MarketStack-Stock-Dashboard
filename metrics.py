from collections import defaultdict

import pandas as pd


def _day(value):
    """Convert a date or timestamp into a comparable date."""
    return pd.to_datetime(value, utc=True).date()


def daily_changes(rows):
    """Calculate the latest daily percentage change for each symbol."""
    grouped = defaultdict(list)

    for row in rows:
        symbol = row.get("symbol")
        date = row.get("date")
        close = row.get("adj_close")

        if not symbol or not date or close is None:
            continue

        try:
            close = float(close)
        except (TypeError, ValueError):
            continue

        grouped[symbol].append({
            "date": _day(date),
            "close": close
        })

    results = []

    for symbol, records in grouped.items():
        records.sort(key=lambda item: item["date"])

        if len(records) < 2:
            continue

        previous = records[-2]["close"]
        latest = records[-1]

        if previous == 0:
            continue

        percentage = ((latest["close"] - previous) / previous) * 100

        results.append({
            "symbol": symbol,
            "date": latest["date"],
            "close": latest["close"],
            "pct": percentage
        })

    return results


def price_frame(rows, as_percent=False):
    """Create a DataFrame of closing prices for charting."""
    records = []

    for row in rows:
        date = row.get("date")
        symbol = row.get("symbol")
        close = row.get("adj_close")

        if not date or not symbol or close is None:
            continue

        try:
            close = float(close)
        except (TypeError, ValueError):
            continue

        records.append({
            "date": pd.to_datetime(date, utc=True),
            "symbol": symbol,
            "adj_close": close
        })

    if not records:
        return pd.DataFrame()

    frame = pd.DataFrame(records)

    wide = frame.pivot_table(
        index="date",
        columns="symbol",
        values="adj_close",
        aggfunc="last"
    ).sort_index()

    if as_percent:
        base = wide.bfill().iloc[0].replace(0, float("nan"))
        wide = wide.div(base).mul(100).sub(100)

    return wide
