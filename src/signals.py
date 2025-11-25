from typing import Dict, List
import pandas as pd


def crossover(a: pd.Series, b: pd.Series) -> int:
    """Detects crossover between series a and b on the last two rows.
    Returns: 1 if a crosses above b (bullish), -1 if a crosses below b (bearish), 0 otherwise.
    """
    if len(a) < 2 or len(b) < 2:
        return 0
    if a.iloc[-2] <= b.iloc[-2] and a.iloc[-1] > b.iloc[-1]:
        return 1
    if a.iloc[-2] >= b.iloc[-2] and a.iloc[-1] < b.iloc[-1]:
        return -1
    return 0


def evaluate_signals(df: pd.DataFrame, config: Dict) -> List[Dict]:
    signals = []
    # Latest values
    last = df.iloc[-1]
    prev = df.iloc[-2] if len(df) >= 2 else None

    # SMA crossover
    sma_short = config.get("sma_short", 9)
    sma_long = config.get("sma_long", 21)
    a = df[f"sma_{sma_short}"]
    b = df[f"sma_{sma_long}"]
    cross = crossover(a, b)
    if cross == 1:
        signals.append({"signal": "SMA Crossover", "side": "buy", "reason": f"sma_{sma_short} crossed above sma_{sma_long}"})
    elif cross == -1:
        signals.append({"signal": "SMA Crossover", "side": "sell", "reason": f"sma_{sma_short} crossed below sma_{sma_long}"})

    # RSI
    rsi_period = config.get("rsi_period", 14)
    rsi_val = last.get(f"rsi_{rsi_period}")
    if rsi_val is not None:
        if rsi_val < 30:
            signals.append({"signal": "RSI", "side": "buy", "reason": f"rsi_{rsi_period}={rsi_val:.2f} (<30)"})
        elif rsi_val > 70:
            signals.append({"signal": "RSI", "side": "sell", "reason": f"rsi_{rsi_period}={rsi_val:.2f} (>70)"})

    # MACD histogram cross
    if "macd_hist" in df.columns:
        if prev is not None:
            prev_hist = prev.get("macd_hist")
            curr_hist = last.get("macd_hist")
            if prev_hist is not None and curr_hist is not None:
                if prev_hist <= 0 and curr_hist > 0:
                    signals.append({"signal": "MACD Histogram", "side": "buy", "reason": f"macd_hist crossed above 0 ({prev_hist:.6f}->{curr_hist:.6f})"})
                elif prev_hist >= 0 and curr_hist < 0:
                    signals.append({"signal": "MACD Histogram", "side": "sell", "reason": f"macd_hist crossed below 0 ({prev_hist:.6f}->{curr_hist:.6f})"})

    # Bollinger breakout
    if "bb_upper" in df.columns and "bb_lower" in df.columns:
        if last["close"] > last["bb_upper"]:
            signals.append({"signal": "BB Breakout", "side": "sell", "reason": f"close {last['close']:.2f} > bb_upper {last['bb_upper']:.2f}"})
        elif last["close"] < last["bb_lower"]:
            signals.append({"signal": "BB Breakout", "side": "buy", "reason": f"close {last['close']:.2f} < bb_lower {last['bb_lower']:.2f}"})

    # Compose an overall suggestion: prefer the side with more signals
    buy_count = sum(1 for s in signals if s["side"] == "buy")
    sell_count = sum(1 for s in signals if s["side"] == "sell")
    suggestion = None
    if buy_count > sell_count:
        suggestion = {"side": "buy", "score": buy_count - sell_count}
    elif sell_count > buy_count:
        suggestion = {"side": "sell", "score": sell_count - buy_count}

    result = {
        "signals": signals,
        "suggestion": suggestion,
    }
    return result
