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
            response = self.session.get(
                BASE_URL + path,
                params=params,
                timeout=self.timeout
            )
        except requests.RequestException:
            raise MarketstackError(
                0, "network_error", "network_error",
                "Could not reach Marketstack"
            ) from None

        try:
            body = response.json()
        except ValueError:
            raise MarketstackError(
                response.status_code,
                "invalid_response",
                "invalid_response",
                "Marketstack returned an invalid JSON response"
            ) from None

        has_error = isinstance(body, dict) and "error" in body

        
        if response.status_code != 200 or has_error:
            error = body.get("error") if isinstance(body, dict) else None
            error = error if isinstance(error, dict) else {}

            code = error.get("code") or body.get("code") if isinstance(body, dict) else None
            message = (
                error.get("message")
                or error.get("info")
                or (body.get("message") if isinstance(body, dict) else None)
                or "Request failed"
            )

            request_id = body.get("request_id") if isinstance(body, dict) else None

            if request_id:
                message += f" (Request ID: {request_id})"

            raise MarketstackError(
                response.status_code,
                code,
                error.get("type"),
                message
            )


        return body

    def get_all(self, path, **params):
        limit = params.setdefault("limit", 1000)
        rows = []
        offset = 0

        while True:
            body = self.get(path, offset=offset, **params)
            data = body.get("data") or []

            if isinstance(data, dict):
                data = data.get("tickers") or []

            rows.extend(data)

            total = (body.get("pagination") or {}).get(
                "total", len(rows)
            )

            offset += limit

            if not data or offset >= total:
                break

            time.sleep(self.pause)

        return rows
