import sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))
import unittest
from unittest.mock import MagicMock, patch
import requests
from marketstack_client import MarketstackClient, MarketstackError
from metrics import daily_changes, price_frame


def resp(status=200, body=None):
    r = MagicMock()
    r.status_code = status
    r.json.return_value = body if body is not None else {}
    return r


def client_with(*responses):
    s = MagicMock()
    s.get.side_effect = list(responses)
    return MarketstackClient("SECRET", session=s, pause=0), s

class AppSmoke(unittest.TestCase):
    def test_one_metric_per_ticker_and_call_budget(self):
        from streamlit.testing.v1 import AppTest
        calls = []

        def fake_get(self, url, params=None, timeout=None):
            calls.append(url.replace("https://api.apilayer.net/marketstack/v2", ""))
            if url.endswith("/tickerslist"):
                return resp(200, {"data": [{"ticker": "AAPL", "name": "Apple"}, {"ticker": "MSFT", "name": "Microsoft"}]})
            if url.endswith("/eod"):
                rows = []
                for s, base in (("AAPL", 100), ("MSFT", 200)):
                    for d, m in (("2026-11-05", 1.0), ("2026-11-06", 1.02)):
                        rows.append({"symbol": s, "date": d + "T00:00:00+0000", "close": base * m, "adj_close": base * m})
                return resp(200, {"pagination": {"total": 4}, "data": rows})
            return resp(200, {"data": []})

        os.environ["MARKETSTACK_KEY"] = "SECRET"
        with patch("requests.Session.get", fake_get):
            at = AppTest.from_file(os.path.join(os.path.dirname(__file__), "..", "app.py"), default_timeout=30)
            at.run()
            at.sidebar.multiselect[0].set_value(["AAPL", "MSFT"]).run()
        self.assertFalse(at.exception, at.exception)
        self.assertEqual(len(at.metric), 2)
        self.assertEqual([m.delta for m in at.metric], ["2.00%", "2.00%"])
        # Budget: one picker search, one watchlist call and one chart call per page load
        self.assertEqual(calls, ["/tickerslist", "/eod", "/eod"])


class StaleData(unittest.TestCase):
    def test_429_keeps_last_good_cards(self):
        from streamlit.testing.v1 import AppTest
        state = {"fail": False}

        def fake_get(self, url, params=None, timeout=None):
            if url.endswith("/tickerslist"):
                return resp(200, {"data": [{"ticker": "AAPL", "name": "Apple"}]})
            if url.endswith("/eod"):
                if state["fail"]:
                    return resp(429, {"error": {"code": 106, "type": "rate_limit_reached", "info": "slow"}})
                rows = [{"symbol": "AAPL", "date": d, "close": c, "adj_close": c}
                        for d, c in (("2026-11-05", 100.0), ("2026-11-06", 101.0))]
                return resp(200, {"pagination": {"total": 2}, "data": rows})
            return resp(200, {"data": []})

        os.environ["MARKETSTACK_KEY"] = "SECRET"
        with patch("requests.Session.get", fake_get):
            at = AppTest.from_file(os.path.join(os.path.dirname(__file__), "..", "app.py"), default_timeout=30)
            at.run()
            at.sidebar.multiselect[0].set_value(["AAPL"]).run()
            self.assertEqual(len(at.metric), 1)
            state["fail"] = True
            at.sidebar.button[0].click().run()
        self.assertEqual(len(at.metric), 1)
        self.assertTrue(any("Stale since" in w.value for w in at.warning))



class PickerKeepsSelection(unittest.TestCase):
    def test_picks_survive_a_new_search(self):
        from streamlit.testing.v1 import AppTest

        def fake_get(self, url, params=None, timeout=None):
            if url.endswith("/tickerslist"):
                name = {"apple": ("AAPL", "Apple"), "microsoft": ("MSFT", "Microsoft")}[params["search"]]
                return resp(200, {"data": [{"ticker": name[0], "name": name[1]}]})
            if url.endswith("/eod"):
                rows = [{"symbol": s, "date": d, "close": c, "adj_close": c}
                        for s in params["symbols"].split(",") for d, c in (("2026-11-05", 100.0), ("2026-11-06", 101.0))]
                return resp(200, {"pagination": {"total": len(rows)}, "data": rows})
            return resp(200, {"data": []})

        os.environ["MARKETSTACK_KEY"] = "SECRET"
        with patch("requests.Session.get", fake_get):
            at = AppTest.from_file(os.path.join(os.path.dirname(__file__), "..", "app.py"), default_timeout=30)
            at.run()
            at.sidebar.multiselect[0].set_value(["AAPL"]).run()
            at.sidebar.text_input[0].set_value("microsoft").run()
            at.sidebar.multiselect[0].set_value(["AAPL", "MSFT"]).run()
        self.assertFalse(at.exception, at.exception)
        self.assertEqual(len(at.metric), 2)


if __name__ == "__main__":
    unittest.main()