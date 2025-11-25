import pandas as pd
from indicators import add_indicators
from signals import evaluate_signals


def _create_dummy_df():
    # Create a simple synthetic series that will generate an SMA crossover and RSI changes
    data = []
    import numpy as np
    ts0 = pd.Timestamp("2023-01-01")
    for i in range(60):
        # Generate incremental close prices
        price = 100 + (i * 0.5)
        data.append([ts0 + pd.Timedelta(minutes=i), price, price + 1, price - 1, price, 1.0])
    df = pd.DataFrame(data, columns=['timestamp','open','high','low','close','volume'])
    df.set_index('timestamp', inplace=True)
    return df


def test_sma_crossover_and_rsi_signals():
    df = _create_dummy_df()
    config = {'sma_short': 3, 'sma_long': 10, 'rsi_period': 14, 'macd_fast': 12, 'macd_slow': 26, 'macd_signal': 9, 'bollinger_window': 20}
    df2 = add_indicators(df, config)
    res = evaluate_signals(df2, config)
    # Since this synthetic series is trending up, we expect a buy suggestion
    assert res['suggestion'] is not None
    assert res['suggestion']['side'] == 'buy'
