import pandas as pd


def sma(series: pd.Series, window: int) -> pd.Series:
    return series.rolling(window=window, min_periods=1).mean()


def ema(series: pd.Series, span: int) -> pd.Series:
    return series.ewm(span=span, adjust=False).mean()


def rsi(series: pd.Series, period: int = 14) -> pd.Series:
    delta = series.diff()
    up = delta.clip(lower=0)
    down = -1 * delta.clip(upper=0)
    ma_up = up.rolling(period, min_periods=period).mean()
    ma_down = down.rolling(period, min_periods=period).mean()
    rs = ma_up / ma_down
    rsi_ = 100 - (100 / (1 + rs))
    return rsi_


def macd(series: pd.Series, fast: int = 12, slow: int = 26, signal: int = 9):
    fast_ema = ema(series, fast)
    slow_ema = ema(series, slow)
    macd_line = fast_ema - slow_ema
    signal_line = ema(macd_line, signal)
    hist = macd_line - signal_line
    return macd_line, signal_line, hist


def bollinger_bands(series: pd.Series, window: int = 20, stds: float = 2.0):
    middle = series.rolling(window).mean()
    std = series.rolling(window).std()
    upper = middle + stds * std
    lower = middle - stds * std
    return middle, upper, lower


def add_indicators(df: pd.DataFrame, config: dict) -> pd.DataFrame:
    df = df.copy()
    close = df["close"]
    # SMA/EMA
    sma_short = config.get("sma_short", 9)
    sma_long = config.get("sma_long", 21)
    df[f"sma_{sma_short}"] = sma(close, sma_short)
    df[f"sma_{sma_long}"] = sma(close, sma_long)
    df[f"ema_{sma_short}"] = ema(close, sma_short)
    df[f"ema_{sma_long}"] = ema(close, sma_long)

    # RSI
    rsi_period = config.get("rsi_period", 14)
    df[f"rsi_{rsi_period}"] = rsi(close, rsi_period)

    # MACD
    macd_fast = config.get("macd_fast", 12)
    macd_slow = config.get("macd_slow", 26)
    macd_signal = config.get("macd_signal", 9)
    macd_line, signal_line, hist = macd(close, fast=macd_fast, slow=macd_slow, signal=macd_signal)
    df["macd"] = macd_line
    df["macd_signal"] = signal_line
    df["macd_hist"] = hist

    # Bollinger
    bb_window = config.get("bollinger_window", 20)
    bb_std = config.get("bollinger_std", 2.0)
    middle, upper, lower = bollinger_bands(close, window=bb_window, stds=bb_std)
    df["bb_middle"] = middle
    df["bb_upper"] = upper
    df["bb_lower"] = lower

    return df
