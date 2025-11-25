import ccxt
import pandas as pd
import time
from typing import List, Optional


class DataFetcher:
    def __init__(self, exchange_name: str = "binance"):
        self.exchange_name = exchange_name
        self.exchange = getattr(ccxt, exchange_name)({"enableRateLimit": True})

    def fetch_ohlcv(self, symbol: str, timeframe: str = "1m", since: Optional[int] = None, limit: int = 500) -> pd.DataFrame:
        # CCXT returns [time, open, high, low, close, volume]
        since = since
        if since is None:
            ohlcv = self.exchange.fetch_ohlcv(symbol, timeframe=timeframe, limit=limit)
        else:
            ohlcv = self.exchange.fetch_ohlcv(symbol, timeframe=timeframe, since=since, limit=limit)
        df = pd.DataFrame(ohlcv, columns=["timestamp", "open", "high", "low", "close", "volume"])
        df["timestamp"] = pd.to_datetime(df["timestamp"], unit="ms")
        df.set_index("timestamp", inplace=True)
        return df

    def fetch_ticker(self, symbol: str) -> dict:
        return self.exchange.fetch_ticker(symbol)

    def polling_loop(self, symbol: str, timeframe: str = "1m", poll_interval: int = 5):
        # Generates updated OHLC dataframe every `poll_interval` seconds.
        while True:
            df = self.fetch_ohlcv(symbol, timeframe=timeframe, limit=500)
            yield df
            time.sleep(poll_interval)
