
import streamlit as st
import pandas as pd

from marketstack_client import MarketstackClient, MarketstackError
from metrics import daily_changes, price_frame


st.set_page_config(
    page_title="Stock Market Dashboard",
    page_icon="📈",
    layout="wide"
)

st.title("📈 Stock Market Dashboard")
st.write("Explore stock market data using Marketstack.")


def get_api_key():
    try:
        return st.secrets["MARKETSTACK_KEY"]
    except (KeyError, FileNotFoundError):
        return None


@st.cache_resource
def get_client(api_key):
    return MarketstackClient(api_key)


@st.cache_data(ttl=300)
def fetch_stock_data(api_key, symbols, date_from, date_to):
    client = get_client(api_key)

    return client.get_all(
        "/eod",
        symbols=symbols,
        date_from=date_from,
        date_to=date_to,
        sort="ASC",
        limit=1000
    )


api_key = get_api_key()

if not api_key:
    st.error(
        "Marketstack API key not found. "
        "Add MARKETSTACK_KEY to .streamlit/secrets.toml."
    )
    st.stop()


st.sidebar.header("Dashboard Settings")

symbols = st.sidebar.text_input(
    "Stock symbols",
    value="AAPL,MSFT"
).upper().replace(" ", "")

date_from = st.sidebar.date_input(
    "Start date",
    value=pd.Timestamp.today() - pd.Timedelta(days=30)
)

date_to = st.sidebar.date_input(
    "End date",
    value=pd.Timestamp.today()
)

if date_from > date_to:
    st.error("Start date must be before or equal to end date.")
    st.stop()

if not symbols:
    st.warning("Enter at least one stock symbol.")
    st.stop()

if st.button("Load stock data"):
    try:
        with st.spinner("Fetching stock market data..."):
            rows = fetch_stock_data(
                api_key,
                symbols,
                date_from.isoformat(),
                date_to.isoformat()
            )

        if not rows:
            st.warning("No stock data found for the selected dates.")
            st.stop()

        st.subheader("Latest Stock Prices")

        changes = daily_changes(rows)

        if changes:
            st.dataframe(
                pd.DataFrame(changes),
                use_container_width=True
            )
        else:
            st.info("Not enough data to calculate daily changes.")

        st.subheader("Stock Price Chart")

        prices = price_frame(rows)

        if not prices.empty:
            st.line_chart(prices)
        else:
            st.info("No chart data is available.")

        st.subheader("Percentage Performance")

        performance = price_frame(rows, as_percent=True)

        if not performance.empty:
            st.line_chart(performance)
        else:
            st.info("No percentage performance data is available.")

    except MarketstackError as error:
        st.error(f"Marketstack API error: {error}")
    except Exception as error:
        st.error(f"Something went wrong: {error}")
