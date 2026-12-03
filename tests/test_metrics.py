import sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))
import unittest
from metrics import daily_changes, price_frame


class Metrics(unittest.TestCase):
    def test_split_day_uses_adj_close(self):
        rows = [
            {"symbol": "ZZZ", "date": "2026-11-05T00:00:00+0000", "close": 100.0, "adj_close": 50.0},
            {"symbol": "ZZZ", "date": "2026-11-06T00:00:00+0000", "close": 52.0, "adj_close": 52.0},
        ]
        out = daily_changes(rows)["ZZZ"]
        self.assertAlmostEqual(out["pct"], 4.0)  # close vs close would show -48%

    def test_single_bar_has_no_change(self):
        rows = [{"symbol": "A", "date": "2026-11-06", "close": 1, "adj_close": 1}]
        self.assertIsNone(daily_changes(rows)["A"]["pct"])

    def test_percent_frame(self):
        rows = [{"symbol": s, "date": d, "adj_close": v} for s, d, v in
                [("A", "2026-11-05", 40), ("A", "2026-11-06", 44), ("B", "2026-11-05", 900), ("B", "2026-11-06", 900)]]
        f = price_frame(rows, as_percent=True)
        self.assertAlmostEqual(f["A"].iloc[-1], 10.0)
        self.assertAlmostEqual(f["B"].iloc[-1], 0.0)



if __name__ == "__main__":
    unittest.main()
