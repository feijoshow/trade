"""Backtesting script for the Manual-Assist trade agent.
This simulates a simple strategy using the evaluate_signals voting suggestion and tracks P&L, win rate, and drawdown.
"""

import ccxt
import pandas as pd
import numpy as np
from indicators import add_indicators
from signals import evaluate_signals
from mock_executor import MockExecutor

EXCHANGE = 'binance'
SYMBOL = 'BTC/USDT'
TIMEFRAME = '5m'
LIMIT = 500
STARTING_CAPITAL = 10000.0
POSITION_RISK = 0.02  # 2% of account per trade default

exchange = getattr(ccxt, EXCHANGE)({'enableRateLimit': True})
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

# Simple backtester loop: enter on suggestion buy, close on suggestion sell. Position size determined by risk fraction.
executor = MockExecutor(starting_balance=STARTING_CAPITAL)
trades = []

capital_history = [STARTING_CAPITAL]
max_equity = STARTING_CAPITAL

def close_position(price, ts, symbol=SYMBOL):
    pos = executor.positions.get(symbol)
    if pos is None:
        return
    if pos['side'] == 'long':
        res = executor.execute_market_order(symbol, 'sell', amount=pos['size'] * price, price=price)
    else:
        res = executor.execute_market_order(symbol, 'buy', amount=pos['size'] * price, price=price)
    trades.append({**res, 'exit_ts': ts})

for i in range(22, len(df)):
    sub = df.iloc[:i]
    ts = sub.index[-1]
    price = sub['close'].iloc[-1]
    result = evaluate_signals(sub, config)
    suggestion = result['suggestion']
    # If suggestion is buy and no long position, buy
    pos = executor.positions.get(SYMBOL)
    if suggestion is not None and suggestion['side'] == 'buy':
        # Enter long if not already long
        if not pos or pos['side'] != 'long':
            risk_amount = executor.balance * POSITION_RISK
            size = risk_amount / price
            res = executor.execute_market_order(SYMBOL, 'buy', amount=risk_amount, price=price)
            trades.append({**res, 'entry_ts': ts})
    elif suggestion is not None and suggestion['side'] == 'sell':
        # Close long if in long
        if pos and pos['side'] == 'long':
            close_position(price, ts)
        # Enter short if not in short
        elif not pos or pos['side'] != 'short':
            risk_amount = executor.balance * POSITION_RISK
            size = risk_amount / price
            res = executor.execute_market_order(SYMBOL, 'sell', amount=risk_amount, price=price)
            trades.append({**res, 'entry_ts': ts})

    # Track equity
    equity = executor.balance
    # Simulate mark-to-market for open positions:
    if executor.positions.get(SYMBOL):
        p = executor.positions[SYMBOL]
        if p['side'] == 'long':
            equity += (price - p['entry_price']) * p['size']
        else:
            equity += (p['entry_price'] - price) * p['size']
    capital_history.append(equity)
    max_equity = max(max_equity, equity)

# Close any remaining positions at last price
last_price = df['close'].iloc[-1]
if executor.positions.get(SYMBOL):
    close_position(last_price, df.index[-1])

# Compute metrics
returns = np.array(capital_history) / capital_history[0] - 1
total_return = returns[-1]
# Win rate
wins = [t for t in executor.trade_history if t.get('pnl') is not None and t.get('pnl') > 0]
losses = [t for t in executor.trade_history if t.get('pnl') is not None and t.get('pnl') <= 0]
win_rate = len(wins) / max(1, (len(wins) + len(losses)))

# Max drawdown
running_max = np.maximum.accumulate(capital_history)
drawdowns = (running_max - capital_history) / running_max
max_dd = float(np.max(drawdowns)) if len(drawdowns) > 0 else 0.0

print('Backtest results:')
print(f'Initial capital: {STARTING_CAPITAL}')
print(f'Final capital: {executor.balance:.2f}')
print(f'Total return: {total_return * 100:.2f}%')
print(f'Win rate: {win_rate * 100:.2f}% (wins={len(wins)}, losses={len(losses)})')
print(f'Max drawdown: {max_dd * 100:.2f}%')
print('Trades:')
for t in executor.trade_history:
    print(t)

print('\nDone')
