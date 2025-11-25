"""A mock executor that simulates order execution and a simple position manager for safe demo and tests."""

from typing import Optional, Dict
import time


class MockExecutor:
    def __init__(self, starting_balance: float = 10000.0):
        self.balance = starting_balance
        self.positions = {}  # {symbol: {side, entry_price, size, timestamp}}
        self.trade_history = []

    def can_trade(self, symbol: str) -> bool:
        return True

    def execute_market_order(self, symbol: str, side: str, amount: float, price: Optional[float] = None, params: Optional[Dict] = None):
        """Simulate a market order. amount represents notional (USD) amount when price provided.  For simplicity, size = amount / price if price supplied.
        If price is None, caller expects to provide 'price' for simulation.
        """
        if price is None:
            # If there's a current position and price not provided, fail for safety
            return {"executed": False, "error": "price required for mock executor"}
        size = amount / price if price > 0 else 0
        timestamp = time.time()
        # Execute: If we're buying, create a position; if selling, close an existing position if any
        if side == "buy":
            # close existing if opposite?
            if symbol in self.positions and self.positions[symbol]["side"] == "short":
                # close short
                prev = self.positions.pop(symbol)
                pnl = (prev["entry_price"] - price) * prev["size"]
                self.balance += pnl
                self.trade_history.append({"action": "close_short", "symbol": symbol, "entry_price": prev["entry_price"], "exit_price": price, "size": prev["size"], "pnl": pnl, "timestamp": timestamp})
            # open/increase long
            self.positions[symbol] = {"side": "long", "entry_price": price, "size": size, "timestamp": timestamp}
            self.trade_history.append({"action": "buy", "symbol": symbol, "price": price, "size": size, "timestamp": timestamp})
            return {"executed": True, "side": side, "price": price, "size": size}
        elif side == "sell":
            if symbol in self.positions and self.positions[symbol]["side"] == "long":
                prev = self.positions.pop(symbol)
                pnl = (price - prev["entry_price"]) * prev["size"]
                self.balance += pnl
                self.trade_history.append({"action": "close_long", "symbol": symbol, "entry_price": prev["entry_price"], "exit_price": price, "size": prev["size"], "pnl": pnl, "timestamp": timestamp})
                return {"executed": True, "side": side, "price": price, "size": prev["size"], "pnl": pnl}
            else:
                # open short
                self.positions[symbol] = {"side": "short", "entry_price": price, "size": size, "timestamp": timestamp}
                self.trade_history.append({"action": "sell", "symbol": symbol, "price": price, "size": size, "timestamp": timestamp})
                return {"executed": True, "side": side, "price": price, "size": size}
        return {"executed": False, "error": "unknown side"}

    def get_positions(self):
        return self.positions

    def get_trade_history(self):
        return self.trade_history

    def reset(self):
        self.balance = 10000.0
        self.positions = {}
        self.trade_history = []
