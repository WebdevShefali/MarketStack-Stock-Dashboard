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


class ErrorClasses(unittest.TestCase):
    CASES = [
        (401, 101, "invalid_access_key"), (403, 105, "function_access_restricted"),
        (404, 103, "invalid_api_function"), (422, 422, "validation_error"),
        (429, 106, "rate_limit_reached"), (429, 104, "usage_limit_reached"),
        (500, 500, "internal_error"), (503, 503, "maintenance_mode"),
    ]

    def test_each_error_raises(self):
        for status, code, typ in self.CASES:
            c, _ = client_with(resp(status, {"error": {"code": code, "type": typ, "info": "x"}}))
            with self.assertRaises(MarketstackError) as cm:
                c.get("/eod")
            self.assertEqual((cm.exception.status, cm.exception.code, cm.exception.type), (status, code, typ))

    def test_error_inside_200_and_non_json(self):
        c, _ = client_with(resp(200, {"success": False, "error": {"code": 101, "type": "x", "info": "y"}}))
        with self.assertRaises(MarketstackError):
            c.get("/eod")
        bad = MagicMock(status_code=502)
        bad.json.side_effect = ValueError
        c, _ = client_with(bad)
        with self.assertRaises(MarketstackError):
            c.get("/eod")

    def test_network_error_hides_the_key(self):
        s = MagicMock()
        s.get.side_effect = requests.ConnectionError("https://x/?access_key=SECRET")
        with self.assertRaises(MarketstackError) as cm:
            MarketstackClient("SECRET", session=s).get("/eod")
        self.assertNotIn("SECRET", str(cm.exception))


class Paging(unittest.TestCase):
    def page(self, n, total):
        return resp(200, {"pagination": {"total": total}, "data": [{"i": i} for i in range(n)]})

    def test_two_pages(self):
        c, s = client_with(self.page(1000, 1500), self.page(500, 1500))
        self.assertEqual(len(c.get_all("/exchanges/XNAS/tickers")), 1500)
        self.assertEqual([k.kwargs["params"]["offset"] for k in s.get.call_args_list], [0, 1000])

    def test_empty_data(self):
        c, _ = client_with(resp(200, {"pagination": {"total": 0}, "data": []}))
        self.assertEqual(c.get_all("/eod"), [])

    def test_wrapped_rows(self):
        c, _ = client_with(resp(200, {"pagination": {"total": 2}, "data": {"tickers": [{"a": 1}, {"a": 2}]}}))
        self.assertEqual(len(c.get_all("/exchanges/XNAS/tickers")), 2)


class NotCached(unittest.TestCase):
    def test_exception_is_not_cached(self):
        import streamlit as st
        calls = []

        @st.cache_data(ttl=60)
        def load(x):
            calls.append(x)
            if len(calls) == 1:
                raise MarketstackError(429, 106, "rate_limit_reached", "slow")
            return "ok"

        with self.assertRaises(MarketstackError):
            load("a")
        self.assertEqual(load("a"), "ok")
        self.assertEqual(len(calls), 2)



if __name__ == "__main__":
    unittest.main()
