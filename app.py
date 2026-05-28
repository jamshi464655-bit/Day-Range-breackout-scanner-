import concurrent.futures
from io import StringIO
import pandas as pd
import requests
import streamlit as st
import yfinance as yf

# Page Configuration
st.set_page_config(page_title="Nifty 500 Breakout Scanner", page_icon="🚀", layout="wide")


def get_nifty500_tickers():
    """Fetches the official Nifty 500 stock list from NSE India website."""
    url = "https://archives.nseindia.com/content/indices/ind_nifty500list.csv"
    headers = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
    }
    try:
        response = requests.get(url, headers=headers)
        if response.status_code == 200:
            df = pd.read_csv(StringIO(response.text))
            tickers = [str(symbol) + ".NS" for symbol in df["Symbol"].tolist()]
            return tickers
    except Exception:
        pass
    return ["RELIANCE.NS", "TCS.NS", "INFY.NS", "HDFCBANK.NS"]


def check_range_breakout(ticker):
    """Analyzes daily data for a stock to find previous day range breakouts."""
    try:
        # Fetch last 5 days data to safely get 2 consecutive active trading sessions
        df = yf.download(ticker, period="5d", interval="1d", progress=False)

        if len(df) < 2:
            return None

        prev_high = float(df["High"].iloc[-2])
        prev_low = float(df["Low"].iloc[-2])
        current_close = float(df["Close"].iloc[-1])
        current_volume = int(df["Volume"].iloc[-1])

        if current_close > prev_high:
            return {
                "Ticker": ticker.replace(".NS", ""),
                "Signal": "🚀 Bullish Breakout",
                "Close Price": round(current_close, 2),
                "Trigger Level (Prev High)": round(prev_high, 2),
                "Volume": current_volume,
            }
        elif current_close < prev_low:
            return {
                "Ticker": ticker.replace(".NS", ""),
                "Signal": "💥 Bearish Breakdown",
                "Close Price": round(current_close, 2),
                "Trigger Level (Prev Low)": round(prev_low, 2),
                "Volume": current_volume,
            }
    except Exception:
        pass
    return None


# --- STREAMLIT UI DESIGN ---

st.title("🚀 Nifty 500 Day Range Breakout Scanner")
st.markdown("This scanner checks all Nifty 500 stocks to find breakouts above the previous day's high or breakdowns below the previous day's low.")

# Sidebar Settings
st.sidebar.header("Scanner Settings")
max_stocks = st.sidebar.slider("Number of stocks to scan", min_value=10, max_value=500, value=100, step=10)
start_button = st.sidebar.button("📊 START SCANNING")

if start_button:
    with st.spinner(f"Fetching data and scanning top {max_stocks} stocks... Please wait."):
        
        # Step 1: Load Tickers
        all_tickers = get_nifty500_tickers()
        selected_tickers = all_tickers[:max_stocks]
        
        # Step 2: Parallel Scanning
        breakout_results = []
        with concurrent.futures.ThreadPoolExecutor(max_workers=20) as executor:
            results = executor.map(check_range_breakout, selected_tickers)
            for result in results:
                if result is not None:
                    breakout_results.append(result)
        
        # Step 3: Display Results
        st.subheader(f"📊 Scan Results (Total Found: {len(breakout_results)})")
        
        if breakout_results:
            result_df = pd.DataFrame(breakout_results)
            
            # Separate into Bullish and Bearish for better visibility
            bullish_df = result_df[result_df['Signal'].str.contains("Bullish")]
            bearish_df = result_df[result_df['Signal'].str.contains("Bearish")]
            
            tab1, tab2, tab3 = st.tabs(["All Alerts", "🚀 Bullish Breakouts", "💥 Bearish Breakdowns"])
            
            with tab1:
                st.dataframe(result_df, use_container_width=True)
            with tab2:
                if not bullish_df.empty:
                    st.dataframe(bullish_df, use_container_width=True)
                else:
                    st.info("No Bullish breakouts found in this batch.")
            with tab3:
                if not bearish_df.empty:
                    st.dataframe(bearish_df, use_container_width=True)
                else:
                    st.info("No Bearish breakdowns found in this batch.")
        else:
            st.info("Scan complete. No day range breakout setups found for the selected stocks.")
else:
    st.info("Click the **'START SCANNING'** button in the sidebar to begin.")