import streamlit as st
import pandas as pd
import plotly.graph_objects as go
import time
import queue
import yaml
import os
from datetime import datetime

from data_fetcher import DataFetcher
from realtime_fetcher import RealtimeFetcher
from indicators import add_indicators
from signals import evaluate_signals
from notifier import TelegramNotifier, DummyNotifier
from trade_logger import init_db, log_suggested_trade, fetch_suggested_trades
from executor import Executor


@st.cache_resource
def load_config():
    config_path = os.path.join(os.path.dirname(__file__), "..", "config", "settings.yaml")
    if not os.path.exists(config_path):
        config_path = os.path.join(os.path.dirname(__file__), "..", "config", "settings.example.yaml")
    with open(config_path, "r") as f:
        return yaml.safe_load(f)


config = load_config()

st.set_page_config(page_title="Manual-Assist Trade Agent", layout="wide")

st.title("Manual-Assist Trade Agent 🛠️📈")

# Sidebar
st.sidebar.header("Settings")
symbol = st.sidebar.text_input("Symbol", value=config.get("symbol", "BTC/USDT"))
timeframe = st.sidebar.selectbox("Timeframe", options=["1m", "3m", "5m", "15m", "1h", "4h"], index=0 if config.get("timeframe", "1m") == "1m" else 1)
poll_interval = st.sidebar.number_input("Poll interval (s)", min_value=1, max_value=60, value=config.get("poll_interval_seconds", 5))

# Automation settings
st.sidebar.header("Automation")
auto_enabled = st.sidebar.checkbox("Enable automation (dangerous)", value=config.get("automation", {}).get("enabled", False))
auto_dry_run = st.sidebar.checkbox("Dry run (don't execute)", value=config.get("automation", {}).get("dry_run", True))
max_loss_percent = st.sidebar.number_input("Max loss percent per trade", value=config.get("automation", {}).get("max_loss_percent", 1.0))
cooldown_seconds = st.sidebar.number_input("Trade cooldown (s)", value=config.get("automation", {}).get("cooldown_seconds", 300))

# Notifier
st.sidebar.header("Notifier")
use_telegram = st.sidebar.checkbox("Use Telegram notifications", value=False)
telegram_token = st.sidebar.text_input("Telegram Bot Token", value=config.get("notifier", {}).get("telegram_token", ""))
telegram_chat_id = st.sidebar.text_input("Telegram Chat ID", value=config.get("notifier", {}).get("telegram_chat_id", ""))

# Initialize core components
fetcher = DataFetcher(exchange_name=config.get("exchange", "binance"))
init_db()

notifier = DummyNotifier()
if use_telegram and telegram_token and telegram_chat_id:
    notifier = TelegramNotifier(telegram_token, telegram_chat_id)

executor = Executor(exchange_name=config.get("exchange", "binance"), api_key=None, api_secret=None, dry_run=auto_dry_run,
                    max_loss_percent=max_loss_percent, cooldown_seconds=int(cooldown_seconds))

# Main area
col1, col2 = st.columns((3, 1))

with col1:
    st.header(f"{symbol} {timeframe} chart")
    refresh_button = st.button("Refresh Now")
    auto_refresh = st.checkbox("Auto-refresh", value=False)

    # Fetch data
    try:
        # Prepare session state for real-time
        if "df" not in st.session_state:
            # initial fetch
            df0 = fetcher.fetch_ohlcv(symbol, timeframe=timeframe, limit=500)
            st.session_state.df = add_indicators(df0, config.get("indicators", {}))
        df = st.session_state.df
        # If the queue exists (WS enabled), drain any incoming candles, append to df
        ws_q = st.session_state.get("ws_queue")
        if ws_q is not None:
            changed = False
            while not ws_q.empty():
                c = ws_q.get()
                ts = pd.to_datetime(int(c["timestamp"]) , unit="ms")
                if ts in df.index:
                    # skip duplicates
                    continue
                # Append new candle to price columns
                df.loc[ts, ["open", "high", "low", "close", "volume"]] = [c["open"], c["high"], c["low"], c["close"], c["volume"]]
                changed = True
            if changed:
                df.sort_index(inplace=True)
                df = add_indicators(df, config.get("indicators", {}))
                st.session_state.df = df
                st.session_state.last_ws_ts = str(df.index[-1])
    except Exception as e:
        st.error(f"Failed to fetch data: {e}")
        st.stop()

    # Chart with Plotly
    fig = go.Figure(
        data=[
            go.Candlestick(x=df.index, open=df["open"], high=df["high"], low=df["low"], close=df["close"], name="candles"),
            go.Scatter(x=df.index, y=df[f"sma_{config.get('indicators', {}).get('sma_short', 9)}"], mode='lines', name=f"SMA {config.get('indicators', {}).get('sma_short', 9)}"),
            go.Scatter(x=df.index, y=df[f"sma_{config.get('indicators', {}).get('sma_long', 21)}"], mode='lines', name=f"SMA {config.get('indicators', {}).get('sma_long', 21)}"),
            go.Scatter(x=df.index, y=df['bb_upper'], mode='lines', name='BB Upper', line=dict(dash='dot', color='rgba(0,0,0,0.4)')),
            go.Scatter(x=df.index, y=df['bb_lower'], mode='lines', name='BB Lower', line=dict(dash='dot', color='rgba(0,0,0,0.4)')),
        ]
    )
    fig.update_layout(xaxis_rangeslider_visible=False, height=650)
    st.plotly_chart(fig, use_container_width=True)

with col2:
    st.header("Signals & Actions")
    result = evaluate_signals(df, config.get("indicators", {}))
    st.subheader("Detected Signals")
    if result["signals"]:
        for s in result["signals"]:
            st.info(f"{s['signal']}: {s['side'].upper()} — {s['reason']}")
    else:
        st.write("No signals found.")

    if result["suggestion"]:
        suggestion = result["suggestion"]
        st.success(f"Suggestion: {suggestion['side'].upper()} (score: {suggestion['score']})")
        # Buttons for actions
        if st.button("Log Suggested Trade"):
            ts = datetime.utcnow().isoformat()
            log_suggested_trade(ts, symbol, suggestion['side'], float(df['close'].iloc[-1]), ', '.join([s['reason'] for s in result['signals']]), indicators=str({k: df[k].iloc[-1] for k in df.columns if k.startswith(('sma_','rsi_','macd','bb_'))}))
            st.success("Logged suggested trade")
        if st.button("Send Notification"):
            notifier.send(f"Signal for {symbol}: {suggestion['side'].upper()} — reasons: {', '.join([s['reason'] for s in result['signals']])}")
            st.success("Sent notification")
        if auto_enabled:
            if st.button("Execute Suggestion") or False:
                # Execute using Executor
                amount = float(st.number_input("Amount to trade", value=0.0))
                if amount <= 0:
                    st.warning("Please set a positive amount to execute trade")
                else:
                    res = executor.execute_market_order(symbol, suggestion['side'], amount)
                    st.write(res)
    else:
        st.write("No overall suggestion at this time.")

    st.header("Trade Log (suggested)")
    logs = fetch_suggested_trades(limit=50)
    if logs:
        df_logs = pd.DataFrame(logs)
        st.dataframe(df_logs)
    else:
        st.write("No logs yet.")

    # Auto refresh control
if auto_refresh:
    # Keep refreshing repeatedly until the user unchecks
    while True:
        time.sleep(poll_interval)
        st.experimental_rerun()

# Real-time controls
ws_started = st.sidebar.button("Start WebSocket Real-time")
ws_stopped = st.sidebar.button("Stop WebSocket Real-time")

def _on_ws_candle(candle):
    # Put candle into the queue if present
    if "ws_queue" in st.session_state:
        try:
            st.session_state.ws_queue.put(candle)
        except Exception:
            pass

def start_ws():
    if st.session_state.get("ws_running"):
        return
    st.session_state.ws_queue = queue.Queue()
    fetcher_rt = RealtimeFetcher(symbol=symbol, interval=timeframe, on_candle=_on_ws_candle, use_ws=True)
    st.session_state.ws_fetcher = fetcher_rt
    try:
        fetcher_rt.start()
        st.session_state.ws_running = True
    except Exception:
        st.session_state.ws_running = False

def stop_ws():
    if not st.session_state.get("ws_running"):
        return
    try:
        st.session_state.ws_fetcher.stop()
    except Exception:
        pass
    st.session_state.ws_running = False
    st.session_state.ws_fetcher = None

if ws_started:
    start_ws()
if ws_stopped:
    stop_ws()

# Display WS status
if st.session_state.get("ws_running"):
    st.sidebar.success("WebSocket: running")
    last_ts = st.session_state.get("last_ws_ts")
    st.sidebar.write("Last update:", last_ts)
else:
    st.sidebar.write("WebSocket: stopped")
    # Optionally start realtime feed for websocket updates; update the UI via a cached resource or callback in a more advanced integration.
    if use_telegram or False:
        # just an example: don't actually start realtime here; this is a placeholder for the UI to toggle a websocket listen
        pass

st.markdown("---")
st.caption("Manual-Assist Trade Agent prototype — use with caution. This is a demo; automatic execution defaults to dry run.")
