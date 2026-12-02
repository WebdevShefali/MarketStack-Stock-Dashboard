# Stock Market Dashboard

A simple stock market dashboard built with Python and Streamlit. It uses the Marketstack API to fetch historical stock data and display price movements.

## Features

- Fetch historical end-of-day stock data.
- View data for multiple stock symbols.
- Calculate daily percentage changes.
- Display historical stock prices in a line chart.
- Compare stock performance using percentage-based charts.
- Handle API errors and network issues.

## Tech Stack

- Python
- Streamlit
- Pandas
- Requests
- Marketstack API
- Pytest

## Getting Started

### 1. Clone the repository

```bash
git clone https://github.com/WebdevShefali/MarketStack-Stock-Dashboard.git
cd MarketStack-Stock-Dashboard
```

### 2. Create a virtual environment

```bash
python -m venv .venv
```

Activate it:

**macOS / Linux**
```bash
source .venv/bin/activate
```

**Windows**
```bash
.\.venv\Scripts\Activate.ps1
```

### 3. Install dependencies

```bash
pip install -r requirements.txt
```

### 4. Add your Marketstack API key

Create a `.streamlit` folder in the project root if it doesn't already exist.

Inside it, create a file named `secrets.toml`:

```toml
MARKETSTACK_KEY = "YOUR_ACCESS_KEY"
```

Replace `YOUR_ACCESS_KEY` with your Marketstack API key.

Keep this file private. It should not be committed to GitHub.

### 5. Run the dashboard

```bash
streamlit run app.py
```

The dashboard will open in your browser.

## Run Tests

Run the automated tests with:

```bash
python -m pytest -v
```

## Project Structure

```text
MarketStack-Stock-Dashboard/
├── app.py
├── marketstack_client.py
├── metrics.py
├── requirements.txt
├── .gitignore
├── .streamlit/
│   └── secrets.toml
└── tests/
    ├── test_client.py
    └── test_metrics.py
```

## Notes

- A valid Marketstack API key is required to fetch stock data.
- Available data and API request limits depend on your Marketstack plan.
- The dashboard currently focuses on historical end-of-day stock data.


