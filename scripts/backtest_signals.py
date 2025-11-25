import ccxt
import pandas as pd
from indicators import add_indicators
from signals import evaluate_signals

EXCHANGE = 'binance'
SYMBOL = 'BTC/USDT'
TIMEFRAME = '5m'
LIMIT = 500

exchange = getattr(ccxt, EXCHANGE)({'enableRateLimit': True})

print(f"Fetching {LIMIT} {TIMEFRAME} candles for {SYMBOL} from {EXCHANGE}")
raw = exchange.fetch_ohlcv(SYMBOL, timeframe=TIMEFRAME, limit=LIMIT)

df = pd.DataFrame(raw, columns=['timestamp', 'open', 'high', 'low', 'close', 'volume'])
df['timestamp'] = pd.to_datetime(df['timestamp'], unit='ms')
df.set_index('timestamp', inplace=True)

config = {
    'sma_short': 9,
    'sma_long': 21,
    'rsi_period': 14,
    'macd_fast': 12,
    'macd_slow': 26,
    'macd_signal': 9,
    'bollinger_window': 20,
    'bollinger_std': 2.0,
}

df = add_indicators(df, config)

signals_count = {'buy': 0, 'sell': 0}

# Evaluate signals over the dataset
for i in range(21, len(df)):
    sub = df.iloc[:i]
    res = evaluate_signals(sub, config)
    if res['suggestion'] is not None:
        side = res['suggestion']['side']
        signals_count[side] += 1

print('Signal counts:', signals_count)
print('Done')
