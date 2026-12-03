import time

import requests

BASE_URL = "https://api.apilayer.net/marketstack/v2"


class MarketstackError(Exception):
    def __init__(self, status, code, type_, info):
        super().__init__(f"{status} {code}: {info}")
        self.status = status
        self.code = code
        self.type = type_
        self.info = info


class MarketstackClient:
    def __init__(self, key, session=None, pause=0.25, timeout=10):
        self.key = key
        self.session = session or requests.Session()
        self.pause = pause
        self.timeout = timeout

    def get(self, path, **params):
        params["access_key"] = self.key
        try:
            resp = self.session.get(BASE_URL + path, params=params, timeout=self.timeout)
        except requests.RequestException:
            # The default message of a requests error holds the full URL, key included.
            raise MarketstackError(0, "network_error", "network_error", "Could not reach marketstack") from None
        try:
            body = resp.json()
        except ValueError:
            body = {}
        has_error = isinstance(body, dict) and "error" in body
        if resp.status_code != 200 or has_error:
            err = body.get("error") if isinstance(body, dict) else None
            err = err if isinstance(err, dict) else {}
            raise MarketstackError(
                resp.status_code, err.get("code"), err.get("type"), err.get("info") or err.get("message")
            )
        return body

    def get_all(self, path, **params):
        limit = params.setdefault("limit", 1000)
        rows, offset = [], 0
        while True:
            body = self.get(path, offset=offset, **params)
            data = body.get("data") or []
            if isinstance(data, dict):  # some routes wrap the rows, for example {"tickers": [...]}
                data = data.get("tickers") or []
            rows.extend(data)
            total = (body.get("pagination") or {}).get("total", len(rows))
            offset += limit
            if not data or offset >= total:
                break
            time.sleep(self.pause)  # the API allows 5 requests per second
        return rows
