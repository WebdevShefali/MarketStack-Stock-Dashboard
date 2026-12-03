import os
from datetime import date, datetime, timedelta
from zoneinfo import ZoneInfo

import pandas as pd
import streamlit as st

from marketstack_client import MarketstackClient, MarketstackError
from metrics import daily_changes, pick_price, price_frame

st.set_page_config(page_title="Stock market dashboard", layout="wide")

EXCHANGES = {"Nasdaq": "XNAS", "NYSE": "XNYS", "London Stock Exchange": "XLON"}
INTRADAY_PLANS = set()  # add your plan name after you confirm the tier on the product page


def secret(name, default=None):
    try:
        return st.secrets[name]
    except (KeyError, FileNotFoundError):
        return os.environ.get(name, default)


PLAN = str(secret("PLAN", "free")).lower()


@st.cache_resource
def client():
    return MarketstackClient(secret("MARKETSTACK_KEY"))


@st.cache_data(ttl=86400)
def search_tickers(mic, query):
    body = client().get("/tickerslist", exchange=mic, search=query, limit=50)
    return [(r["ticker"], r.get("name", "")) for r in body["data"]]


@st.cache_data(ttl=86400)
def ticker_flags(symbol):
    data = client().get(f"/tickers/{symbol}")
    return {"has_eod": data.get("has_eod"), "has_intraday": data.get("has_intraday")}


@st.cache_data(ttl=3600)
def recent_eod(symbols):
    start = (date.today() - timedelta(days=10)).isoformat()
    return client().get_all("/eod", symbols=",".join(symbols), date_from=start, limit=1000)


@st.cache_data(ttl=12 * 3600)
def eod_range(symbols, date_from, date_to):
    return client().get_all(
        "/eod", symbols=",".join(symbols), date_from=date_from, date_to=date_to, sort="ASC"
    )


@st.cache_data(ttl=900)
def intraday_latest(symbols):
    return client().get("/intraday/latest", symbols=",".join(symbols))["data"]


@st.cache_data(ttl=86400)
def exchange_timezone(mic):
    rows = client().get("/exchanges", search=mic, limit=5)["data"]
    tz = rows[0].get("timezone") if rows else None
    return tz.get("timezone") if isinstance(tz, dict) else tz


@st.cache_data(ttl=86400)
def index_codes():
    return client().get("/indexlist")["data"]


@st.cache_data(ttl=1800)
def index_info(code):
    return client().get("/indexinfo", index=code)


def market_is_open(tz_name):
    """Weekdays 09:30 to 16:00 in the exchange timezone. Holidays are not covered."""
    if not tz_name:
        return True
    now = datetime.now(ZoneInfo(tz_name))
    return now.weekday() < 5 and (9, 30) <= (now.hour, now.minute) < (16, 0)


def show_error(err):
    admin = err.status == 401 or err.code in (101, 102, 107) or (err.status == 403 and err.code == 104)
    if admin:
        st.error("The API key is missing, invalid or blocked. Ask the admin to check the account.")
        st.stop()
    elif err.status == 403:
        st.info("This feature is not on your plan. Upgrade to see it.")
    elif err.status in (429, 500, 503):
        st.warning("marketstack is busy. We will retry on the next refresh.")
    elif err.status == 422:
        st.warning("One of the tickers or dates is not valid. Check your input.")
    else:
        st.error("Could not load data. Try again in a minute.")


if not secret("MARKETSTACK_KEY"):
    st.error("Set MARKETSTACK_KEY in .streamlit/secrets.toml or as an environment variable.")
    st.stop()

# Sidebar: exchange, symbols, dates, mode
exchange = st.sidebar.selectbox("Exchange", list(EXCHANGES))
mic = EXCHANGES[exchange]
query = st.sidebar.text_input("Search by name", "apple")
options = []
try:
    options = search_tickers(mic, query) if query else []
except MarketstackError as err:
    show_error(err)
names = st.session_state.setdefault("names", {})
names.update({t: n for t, n in options})
st.session_state.setdefault("picked", [])
# Earlier picks stay first, so the option order does not shift when the search changes
choices = list(dict.fromkeys(st.session_state["picked"] + [t for t, _ in options]))
picked = st.sidebar.multiselect(
    "Symbols", choices, key="picked",
    format_func=lambda t: f"{t} - {names[t]}" if names.get(t) else t,
)
manual = st.sidebar.text_input("Or type a ticker (BRK.B becomes BRK-B)")
if manual:
    symbol = manual.strip().upper().replace(".", "-")
    try:
        flags = ticker_flags(symbol)
        if flags["has_eod"]:
            picked = picked + [symbol]
        else:
            st.sidebar.warning(f"No data for {symbol}")
    except MarketstackError:
        st.sidebar.warning(f"No data for {symbol}")
symbols = tuple(sorted(set(s.upper() for s in picked)))

today = date.today()
date_from, date_to = (
    list(st.sidebar.date_input("Date range", (today - timedelta(days=90), today))) + [today]
)[:2]
intraday_on = PLAN in INTRADAY_PLANS
mode = st.sidebar.radio("Data mode", ["End of day", "Intraday"] if intraday_on else ["End of day"])
if st.sidebar.button("Refresh"):
    st.cache_data.clear()

st.title("Stock market dashboard")
if not symbols:
    st.info("Pick a few symbols in the sidebar. Try AAPL, MSFT or NVDA on Nasdaq.")
    st.stop()


def draw_cards(changes):
    cols = st.columns(len(changes) or 1)
    for col, (symbol, c) in zip(cols, changes.items()):
        delta = None if c["pct"] is None else f"{c['pct']:.2f}%"
        col.metric(symbol, f"{c['close']:.2f}", delta=delta)


@st.fragment(run_every="15m")
def cards():
    try:
        if mode == "Intraday":
            if not market_is_open(exchange_timezone(mic)) and "last_intraday" in st.session_state:
                bars = st.session_state["last_intraday"]  # skip the API outside market hours
                st.caption("Market closed. Showing the last prices we have.")
            else:
                bars = intraday_latest(symbols)
                st.session_state["last_intraday"] = bars
            cols = st.columns(len(bars) or 1)
            for col, bar in zip(cols, bars):
                col.metric(bar["symbol"], pick_price(bar))
            return
        changes = daily_changes(recent_eod(symbols))
    except MarketstackError as err:
        show_error(err)
        last = st.session_state.get("last_cards")
        if last:  # keep the last good data on screen and mark it stale
            st.warning(f"Stale since {last['at']}")
            draw_cards(last["changes"])
        return
    for symbol in symbols:
        if symbol not in changes:
            st.warning(f"No data for {symbol}")
    st.session_state["last_cards"] = {"changes": changes, "at": datetime.now().strftime("%H:%M")}
    draw_cards(changes)
    if changes:
        st.caption(f"Last trading day: {max(c['date'] for c in changes.values())}")


cards()

# Chart
as_percent = st.toggle("Show as % change from start")
try:
    frame = price_frame(eod_range(symbols, date_from.isoformat(), date_to.isoformat()), as_percent)
    if frame.empty:
        st.info("No prices in this date range. It may be older than your plan allows.")
    else:
        st.line_chart(frame)
except MarketstackError as err:
    show_error(err)

# Indices (optional, selected plans)
with st.expander("Market indices"):
    if st.button("Load indices"):
        try:
            st.write(pd.DataFrame(index_codes()).head(20))
        except MarketstackError as err:
            show_error(err)
    codes = st.text_input("Index codes, comma separated (copy them from the list)")
    for code in [c.strip() for c in codes.split(",") if c.strip()]:
        try:
            st.write(index_info(code))
        except MarketstackError as err:
            show_error(err)

# Exchange overview (quick recipe 2), loaded on demand
with st.expander("Exchange overview"):
    if st.button("Load latest closes for the whole exchange"):
        try:
            rows = client().get_all(f"/exchanges/{mic}/eod/latest")
            st.write(pd.DataFrame(rows).sort_values("volume", ascending=False).head(25))
        except MarketstackError as err:
            show_error(err)

st.caption(f"Data as of {today}, source marketstack. Cached to protect your request budget.")