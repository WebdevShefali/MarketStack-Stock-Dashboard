# Stock Market Dashboard (marketstack + Python + Streamlit)

A stock market dashboard built with Python, Streamlit and the marketstack v2 API. It is the code for the marketstack blog tutorial "How to Build a Stock Market Dashboard With marketstack and Python (Streamlit)".

## Features

- Exchange selector and symbol search with a multiselect picker.
- A metric card per ticker with the latest close and daily change, calculated from `adj_close`.
- A date-range line chart with a percentage view.
- Intraday mode and a market indices panel on paid plans.
- An exchange overview with the latest close for every ticker, loaded on demand.
- Shared caching, so more viewers do not mean more API requests.
- Clear messages for 401, 403, 404, 422, 429 and 5xx responses, and a "Stale since" notice that keeps the last good data.
- Mocked tests, including a Streamlit AppTest smoke test.
- Extras: a Dockerfile, a Google Sheets script and an Express proxy sketch.

## Quick start

```bash
git clone https://github.com/WebdevShefali/MarketStack-Stock-Dashboard.git
cd MarketStack-Stock-Dashboard
python -m venv .venv
source .venv/bin/activate        # Windows: .\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

Create your secrets file from the example and add your key:

```bash
cp .streamlit/secrets.toml.example .streamlit/secrets.toml
```

```toml
MARKETSTACK_KEY = "YOUR_ACCESS_KEY"
PLAN = "free"
```

`secrets.toml` is git-ignored. Never commit it. You can also set `MARKETSTACK_KEY` as an environment variable.

```bash
streamlit run app.py
```

## Plans and request budget

- Free: 100 requests in total, no intraday, no real-time prices, no commercial use.
- Starter: 10,000 requests a month.
- Intraday data, indices and refresh intervals below 15 minutes are on selected paid plans. Confirm your tier on the [marketstack product page](https://apilayer.com/products/marketstack/).
- Each ticker counts as one request. Check your usage in the APILayer dashboard.

Intraday mode stays off until you add your plan name to `INTRADAY_PLANS` in `app.py`.

## Tests

```bash
pip install -r requirements-dev.txt
python -m pytest -v
```

The tests use mocked HTTP responses. They need no API key.

## Docker

```bash
docker build -t stock-dashboard .
docker run -p 8501:8501 -e MARKETSTACK_KEY=YOUR_ACCESS_KEY stock-dashboard
```

## Google Sheets tracker

Copy `google-sheets/Code.gs` into Apps Script, save your key as `MARKETSTACK_KEY` in Script Properties, then run `installTrigger` once.

## Express proxy sketch

`examples/express-proxy/server.mjs` shows the same server-side key pattern in Node. Run `npm install` and `MARKETSTACK_KEY=YOUR_ACCESS_KEY npm start` inside that folder.

## Project structure

```text
app.py                     Streamlit app
marketstack_client.py      Client with pagination and error handling
metrics.py                 Daily change and chart data
tests/                     Client, metrics and app tests
google-sheets/Code.gs      Apps Script tracker
examples/express-proxy/    Node proxy sketch
Dockerfile
requirements.txt
requirements-dev.txt
.streamlit/secrets.toml.example
```

## Notes

- Keep the API key on the server. Do not call the API from browser JavaScript.
- Do not log full request URLs, because the key is in the query string.
- Educational example. Not investment advice.