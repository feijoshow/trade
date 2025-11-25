import time
from typing import Dict, Optional
import ccxt
import logging


class Executor:
    def __init__(self, exchange_name: str = "binance", api_key: Optional[str] = None, api_secret: Optional[str] = None, dry_run: bool = True,
                 max_loss_percent: float = 1.0, cooldown_seconds: int = 300):
        self.exchange_name = exchange_name
        self.dry_run = dry_run
        self.max_loss_percent = max_loss_percent
        self.cooldown_seconds = cooldown_seconds
        self.last_trade_time = {}
        self.exchange = getattr(ccxt, exchange_name)(
            {
                "apiKey": api_key,
                "secret": api_secret,
                "enableRateLimit": True,
            }
        ) if api_key and api_secret else getattr(ccxt, exchange_name)({"enableRateLimit": True})

    def can_trade(self, symbol: str) -> bool:
        t = time.time()
        last = self.last_trade_time.get(symbol)
        if last is None:
            return True
        if (t - last) >= self.cooldown_seconds:
            return True
        return False

    def execute_market_order(self, symbol: str, side: str, amount: float, price: Optional[float] = None, params: Optional[Dict] = None):
        # side: 'buy' or 'sell'
        if not self.can_trade(symbol):
            logging.warning(f"Trade for {symbol} on cooldown. Skipping")
            return {
                "executed": False,
                "reason": "Cooldown",
            }
        if self.dry_run:
            logging.info(f"Dry run: market {side} {symbol} amount={amount} price={price}")
            return {"executed": False, "dry_run": True}
        # Place market order via CCXT
        try:
            if price is not None:
                order = self.exchange.create_limit_order(symbol, side, amount, price, params or {})
            else:
                order = self.exchange.create_market_order(symbol, side, amount, params or {})
            self.last_trade_time[symbol] = time.time()
            return {"executed": True, "order": order}
        except Exception as e:
            logging.exception("Failed to execute market order")
            return {"executed": False, "error": str(e)}
