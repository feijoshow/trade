"""Demo script to simulate a safe 'live' trading session using the MockExecutor and RealtimeFetcher.
This runs only in dry-run/demo mode and prints actions; useful for testing integration and logic.
"""
import time
from realtime_fetcher import RealtimeFetcher
from mock_executor import MockExecutor
from indicators import add_indicators
from signals import evaluate_signals

SYMBOL = 'BTC/USDT'
TIMEFRAME = '1m'

executor = MockExecutor(starting_balance=10000.0)

def on_candle(candle):
    # Convert candle dict into a minimal DataFrame-like structure for indicators/signals
    import pandas as pd
    df = pd.DataFrame([candle])
    df['timestamp'] = pd.to_datetime(df['timestamp'], unit='ms')
    df.set_index('timestamp', inplace=True)
    df = add_indicators(df, {'sma_short': 9, 'sma_long': 21, 'rsi_period': 14, 'macd_fast': 12, 'macd_slow': 26, 'macd_signal': 9, 'bollinger_window': 20})
    res = evaluate_signals(df, {'sma_short': 9, 'sma_long': 21, 'rsi_period': 14, 'macd_fast': 12, 'macd_slow': 26, 'macd_signal': 9, 'bollinger_window': 20})
    if res['suggestion'] is not None:
        # Only do a mock execute using mean usage
        price = candle['close']
        amount = executor.balance * 0.01
        print('Suggestion:', res['suggestion'])
        executor.execute_market_order(SYMBOL, res['suggestion']['side'], amount, price=price)
        print('Positions:', executor.get_positions())


if __name__ == '__main__':
    print('Starting demo live loop (websocket).')
    fetcher = RealtimeFetcher(SYMBOL, TIMEFRAME, on_candle=on_candle, use_ws=True)
    try:
        fetcher.start()
        # Run for a short time
        time.sleep(60)
    finally:
        fetcher.stop()
        print('Demo finished. Trade history:')
        print(executor.get_trade_history())
