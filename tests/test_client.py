import pytest
import requests

from marketstack_client import MarketstackClient, MarketstackError


class MockResponse:
    def __init__(self, data, status_code=200):
        self.data = data
        self.status_code = status_code

    def json(self):
        return self.data


class MockSession:
    def __init__(self, responses):
        self.responses = responses
        self.calls = []

    def get(self, url, params=None, timeout=None):
        self.calls.append({
            "url": url,
            "params": params,
            "timeout": timeout
        })

        response = self.responses.pop(0)

        if isinstance(response, Exception):
            raise response

        return response


def test_successful_api_request():
    session = MockSession([
        MockResponse({"data": [{"symbol": "AAPL"}]})
    ])

    client = MarketstackClient("test-key", session=session)

    result = client.get("/eod", symbols="AAPL")

    assert result["data"][0]["symbol"] == "AAPL"
    assert session.calls[0]["params"]["access_key"] == "test-key"


def test_api_error():
    session = MockSession([
        MockResponse(
            {"error": {
                "code": "function_access_restricted",
                "type": "access_restricted",
                "message": "Access denied"
            }},
            status_code=403
        )
    ])

    client = MarketstackClient("test-key", session=session)

    with pytest.raises(MarketstackError) as error:
        client.get("/eod", symbols="AAPL")

    assert error.value.status == 403
    assert error.value.info == "Access denied"


def test_invalid_json_response():
    session = MockSession([
        MockResponse(None)
    ])

    session.responses[0].json = lambda: (_ for _ in ()).throw(ValueError())

    client = MarketstackClient("test-key", session=session)

    with pytest.raises(MarketstackError) as error:
        client.get("/eod", symbols="AAPL")

    assert error.value.code == "invalid_response"


def test_network_error():
    session = MockSession([
        requests.ConnectionError("Connection failed")
    ])

    client = MarketstackClient("test-key", session=session)

    with pytest.raises(MarketstackError) as error:
        client.get("/eod", symbols="AAPL")

    assert error.value.code == "network_error"


def test_pagination():
    session = MockSession([
        MockResponse({
            "data": [{"symbol": "AAPL"}],
            "pagination": {"total": 2}
        }),
        MockResponse({
            "data": [{"symbol": "MSFT"}],
            "pagination": {"total": 2}
        })
    ])

    client = MarketstackClient(
        "test-key",
        session=session,
        pause=0
    )

    result = client.get_all("/eod", limit=1)

    assert len(result) == 2
    assert result[0]["symbol"] == "AAPL"
    assert result[1]["symbol"] == "MSFT"
    assert len(session.calls) == 2
    assert session.calls[0]["params"]["offset"] == 0
    assert session.calls[1]["params"]["offset"] == 1
