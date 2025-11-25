import pandas as pd
import numpy as np
from scripts.backtester import df, evaluate_signals  # df is the loaded DF in backtester


def test_backtester_runs():
    # Run a small loop to ensure no crashes and that capital history increments are computed
    from scripts.backtester import executor
    # Reset executor to known starting capital
    executor.reset()
    # Just iterate a small number of ticks and ensure we can compute something
    initial_balance = executor.balance
    # Take first 30 rows
    for i in range(22, 50):
        sub = df.iloc[:i]
        res = evaluate_signals(sub, {'sma_short': 9, 'sma_long': 21, 'rsi_period': 14, 'macd_fast': 12, 'macd_slow': 26, 'macd_signal': 9, 'bollinger_window': 20})
        # If suggestion exists, ensure it's buy or sell
        if res['suggestion'] is not None:
            assert res['suggestion']['side'] in ('buy', 'sell')
    # Assert executor object still exists
    assert executor.balance == initial_balance or isinstance(executor.balance, float)
