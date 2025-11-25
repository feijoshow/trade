import sqlite3
import os
from typing import Optional, Dict, Any, List

DB_FILE = os.path.join(os.path.dirname(__file__), "..", "data", "trade_log.db")


def _ensure_data_dir():
    data_dir = os.path.join(os.path.dirname(__file__), "..", "data")
    if not os.path.exists(data_dir):
        os.makedirs(data_dir, exist_ok=True)


def init_db(db_file: str = DB_FILE):
    _ensure_data_dir()
    conn = sqlite3.connect(db_file)
    cur = conn.cursor()
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS suggested_trades (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            timestamp TEXT NOT NULL,
            symbol TEXT NOT NULL,
            side TEXT NOT NULL,
            price REAL NOT NULL,
            reason TEXT,
            indicators TEXT
        )
        """
    )
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS executed_trades (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            timestamp TEXT NOT NULL,
            symbol TEXT NOT NULL,
            side TEXT NOT NULL,
            price REAL NOT NULL,
            size REAL,
            result TEXT,
            notes TEXT
        )
        """
    )
    conn.commit()
    conn.close()


def log_suggested_trade(timestamp: str, symbol: str, side: str, price: float, reason: str, indicators: Optional[str] = None, db_file: str = DB_FILE):
    conn = sqlite3.connect(db_file)
    cur = conn.cursor()
    cur.execute(
        "INSERT INTO suggested_trades (timestamp, symbol, side, price, reason, indicators) VALUES (?,?,?,?,?,?)",
        (timestamp, symbol, side, price, reason, indicators),
    )
    conn.commit()
    conn.close()


def log_executed_trade(timestamp: str, symbol: str, side: str, price: float, size: float, result: str, notes: Optional[str] = None, db_file: str = DB_FILE):
    conn = sqlite3.connect(db_file)
    cur = conn.cursor()
    cur.execute(
        "INSERT INTO executed_trades (timestamp, symbol, side, price, size, result, notes) VALUES (?,?,?,?,?,?,?)",
        (timestamp, symbol, side, price, size, result, notes),
    )
    conn.commit()
    conn.close()


def fetch_suggested_trades(limit: int = 100, db_file: str = DB_FILE) -> List[Dict[str, Any]]:
    conn = sqlite3.connect(db_file)
    cur = conn.cursor()
    cur.execute("SELECT id, timestamp, symbol, side, price, reason, indicators FROM suggested_trades ORDER BY id DESC LIMIT ?", (limit,))
    rows = cur.fetchall()
    conn.close()
    columns = ["id", "timestamp", "symbol", "side", "price", "reason", "indicators"]
    return [dict(zip(columns, r)) for r in rows]


def fetch_executed_trades(limit: int = 100, db_file: str = DB_FILE) -> List[Dict[str, Any]]:
    conn = sqlite3.connect(db_file)
    cur = conn.cursor()
    cur.execute("SELECT id, timestamp, symbol, side, price, size, result, notes FROM executed_trades ORDER BY id DESC LIMIT ?", (limit,))
    rows = cur.fetchall()
    conn.close()
    columns = ["id", "timestamp", "symbol", "side", "price", "size", "result", "notes"]
    return [dict(zip(columns, r)) for r in rows]
