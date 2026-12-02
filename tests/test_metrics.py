
from metrics import daily_changes, price_frame


def test_daily_changes():
    rows = [
        {"symbol": "AAPL", "date": "2026-01-01", "adj_close": 100},
        {"symbol": "AAPL", "date": "2026-01-02", "adj_close": 110},
        {"symbol": "MSFT", "date": "2026-01-02", "adj_close": 200},
    ]

    result = daily_changes(rows)

    assert len(result) == 1
    assert result[0]["symbol"] == "AAPL"
    assert result[0]["close"] == 110
    assert result[0]["pct"] == 10


def test_price_frame():
    rows = [
        {"symbol": "AAPL", "date": "2026-01-01", "adj_close": 100},
        {"symbol": "AAPL", "date": "2026-01-02", "adj_close": 110},
        {"symbol": "MSFT", "date": "2026-01-01", "adj_close": 200},
        {"symbol": "MSFT", "date": "2026-01-02", "adj_close": 220},
    ]

    result = price_frame(rows)

    assert result.shape == (2, 2)
    assert result["AAPL"].iloc[-1] == 110
    assert result["MSFT"].iloc[-1] == 220


def test_percentage_performance():
    rows = [
        {"symbol": "AAPL", "date": "2026-01-01", "adj_close": 100},
        {"symbol": "AAPL", "date": "2026-01-02", "adj_close": 110},
    ]

    result = price_frame(rows, as_percent=True)

    assert result["AAPL"].iloc[0] == 0
    assert round(result["AAPL"].iloc[-1], 2) == 10
