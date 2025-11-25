"""
Simple realtime fetcher using Binance websockets with a fallback to REST polling via DataFetcher.
The Binance websocket provides streaming kline (candle) updates at `wss://stream.binance.com:9443/ws/{symbol_lower}@kline_{interval}`.
"""

import threading
import json
import time
try:
    import websocket  # websocket-client
    WEBSOCKET_AVAILABLE = True
except Exception:
    WEBSOCKET_AVAILABLE = False

from typing import Callable, Optional, Dict
from data_fetcher import DataFetcher


class BinanceWebsocketFetcher:
    def __init__(self, symbol: str, interval: str = "1m", on_candle: Optional[Callable] = None):
        """symbol: 'BTC/USDT' (converted to lowercase 'btcusdt' for streams)
        interval: '1m', '5m', etc.
        on_candle: callback called with DataFrame-like dict {timestamp, open, high, low, close, volume}
        """
        self.symbol = symbol
        self.interval = interval
        self.on_candle = on_candle
        self.ws = None
        self.thread = None
        self.running = False

    def _handle_message(self, message: str):
        data = json.loads(message)
        # Binance kline data: data['k'] contains the kline object
        if "k" not in data:
            return
        k = data["k"]
        # We only want closed kline updates (k['x'] == True) to represent complete candles
        if not k.get("x", False):
            return
        candle = {
            "timestamp": int(k.get("t", 0)),
            "open": float(k.get("o", 0.0)),
            "high": float(k.get("h", 0.0)),
            "low": float(k.get("l", 0.0)),
            "close": float(k.get("c", 0.0)),
            "volume": float(k.get("v", 0.0)),
        }
        if self.on_candle:
            try:
                self.on_candle(candle)
            except Exception:
                pass

    def _run(self):
        url = f"wss://stream.binance.com:9443/ws/{self.symbol.replace('/', '').lower()}@kline_{self.interval}"
        self.ws = websocket.WebSocketApp(url, on_message=lambda ws, msg: self._handle_message(msg), on_error=lambda ws, err: None)
        self.ws.run_forever()

    def start(self):
        if not WEBSOCKET_AVAILABLE:
            raise RuntimeError("websocket-client not available; please install 'websocket-client' or fallback to polling")
        if self.running:
            return
        self.running = True
        self.thread = threading.Thread(target=self._run, daemon=True)
        self.thread.start()

    def stop(self):
        self.running = False
        try:
            if self.ws:
                self.ws.close()
        except Exception:
            pass


class RealtimeFetcher:
    def __init__(self, symbol: str, interval: str = "1m", on_candle: Optional[Callable] = None, use_ws: bool = True):
        self.symbol = symbol
        self.interval = interval
        self.on_candle = on_candle
        self.use_ws = use_ws and WEBSOCKET_AVAILABLE
        self.ws_fetcher: Optional[BinanceWebsocketFetcher] = None
        self.poller_thread: Optional[threading.Thread] = None
        self.stop_poll = False

    def start(self):
        if self.use_ws:
            self.ws_fetcher = BinanceWebsocketFetcher(self.symbol, self.interval, on_candle=self.on_candle)
            try:
                self.ws_fetcher.start()
                return
            except Exception:
                # Fall back to polling
                self.use_ws = False
        # Polling fallback
        self.stop_poll = False
        self.poller_thread = threading.Thread(target=self._poll_loop, daemon=True)
        self.poller_thread.start()

    def stop(self):
        if self.ws_fetcher:
            self.ws_fetcher.stop()
            self.ws_fetcher = None
        self.stop_poll = True

    def _poll_loop(self):
        dfetch = DataFetcher()
        last_ts = None
        while not self.stop_poll:
            try:
                df = dfetch.fetch_ohlcv(self.symbol, timeframe=self.interval, limit=2)
                if not df.empty:
                    row = df.iloc[-1]
                    ts = int(df.index[-1].timestamp() * 1000)
                    if last_ts is None or ts != last_ts:
                        last_ts = ts
                        candle = {
                            "timestamp": ts,
                            "open": float(row["open"]),
                            "high": float(row["high"]),
                            "low": float(row["low"]),
                            "close": float(row["close"]),
                            "volume": float(row["volume"]),
                        }
                        if self.on_candle:
                            try:
                                self.on_candle(candle)
                            except Exception:
                                pass
            except Exception:
                pass
            time.sleep(1)
