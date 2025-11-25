# Manual-Assist Trade Agent

A simple, extensible trade agent prototype in Python to help with manual-assisted trading (visualization + signals).

Core features:
- Market Data Fetching (poll-based via ccxt)
- Real-time-ish price updates (polling)
- Candlestick charts using Plotly in Streamlit
- Technical indicators: SMA, EMA, RSI, MACD, Bollinger Bands
- Trading Signals and Alerts
- Trade Logging (SQLite)
- Optional notifications (Telegram, Discord via separate modules)
- Optional trading via CCXT with safeties (disabled by default)

Extras & demos:
1. Demo realtime websocket-driven session (requires `websocket-client`):

```powershell
python scripts/demo_live.py
```

2. Backtest the strategy using historical data with `scripts/backtester.py`:

```powershell
python scripts/backtester.py
```

New features:
- WebSocket-based Binance streaming (optional) for real-time candle updates. If the `websocket-client` dependency is present the app will use a Binance websocket stream; otherwise it falls back to REST polling.
- Mock Executor for safe demo and unit tests. Enable automation with the `automation` settings or use the UI to simulate executions safely.
- Backtester script `scripts/backtester.py` that simulates trades using the same signals and outputs basic performance metrics.

Quick start:
1. Create a Python venv and install dependencies:

```powershell
python -m venv .venv;
.\.venv\Scripts\Activate.ps1;
pip install -r requirements.txt
```

2. Run the app with Streamlit:

```powershell
streamlit run src/main.py
```

3. Run a simple signals backtest (quick check):

```powershell
python scripts/backtest_signals.py
```

3. Configure settings in `config/settings.example.yaml` and copy to `config/settings.yaml`.

Security notes:
- Do NOT add real API keys to this repo. Use environment variables or the config file locally and keep them secure.
- Trading modules default to dry-run. Enable live trading explicitly and at your own risk.

Contributions and suggestions welcomed.

Telegram setup:
- Create a new bot by messaging @BotFather on Telegram and get the bot token.
- Find your chat_id by messaging the bot and using a helper script or a third-party service.
- Add `telegram_token` and `telegram_chat_id` to your `config/settings.yaml`, or paste them in the app UI sidebar.