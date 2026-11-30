import json
import sqlite3
from contextlib import contextmanager
from dataclasses import asdict
from pathlib import Path

from .models import Bar, Settings

SCHEMA = """
CREATE TABLE IF NOT EXISTS control (
    id INTEGER PRIMARY KEY CHECK (id = 1), config TEXT NOT NULL, halted INTEGER NOT NULL DEFAULT 0
);
CREATE TABLE IF NOT EXISTS accounts (
    currency TEXT PRIMARY KEY, cash REAL NOT NULL, high_water REAL NOT NULL,
    risk_halted INTEGER NOT NULL DEFAULT 0
);
CREATE TABLE IF NOT EXISTS positions (
    symbol TEXT PRIMARY KEY, quantity REAL NOT NULL, entry REAL NOT NULL,
    entry_fee REAL NOT NULL, peak REAL NOT NULL
);
CREATE TABLE IF NOT EXISTS fills (
    id INTEGER PRIMARY KEY, symbol TEXT NOT NULL, time INTEGER NOT NULL,
    side TEXT NOT NULL, quantity REAL NOT NULL, price REAL NOT NULL, fee REAL NOT NULL,
    friction REAL NOT NULL, pnl REAL, reason TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS bars (
    symbol TEXT NOT NULL, time INTEGER NOT NULL, open REAL NOT NULL, high REAL NOT NULL,
    low REAL NOT NULL, close REAL NOT NULL, volume REAL NOT NULL, PRIMARY KEY (symbol, time)
);
"""


class Book:
    def __init__(self, path: Path):
        path.parent.mkdir(parents=True, exist_ok=True)
        self.db = sqlite3.connect(path)
        self.db.row_factory = sqlite3.Row
        self.db.execute("PRAGMA journal_mode = WAL")
        self.db.executescript(SCHEMA)
        with self.db:
            self.db.execute("INSERT OR IGNORE INTO control(id,config) VALUES (1,?)",
                            (Settings().model_dump_json(),))
            self.db.executemany("INSERT OR IGNORE INTO accounts(currency,cash,high_water) VALUES (?,?,?)",
                                [(currency, self.settings.capital(currency), self.settings.capital(currency))
                                 for currency in ("USDT", "USD")])

    @property
    def settings(self) -> Settings:
        row = self.db.execute("SELECT config FROM control WHERE id=1").fetchone()
        return Settings(**json.loads(row["config"]))

    @property
    def halted(self) -> bool:
        return bool(self.db.execute("SELECT halted FROM control WHERE id=1").fetchone()[0])

    @contextmanager
    def transaction(self):
        with self.db:
            self.db.execute("BEGIN IMMEDIATE")
            yield

    def configure(self, settings: Settings):
        old = self.settings
        with self.transaction():
            for currency in ("USDT", "USD"):
                if old.capital(currency) == settings.capital(currency):
                    continue
                change = settings.capital(currency) - old.capital(currency)
                result = self.db.execute(
                    "UPDATE accounts SET cash=cash+?,high_water=max(0,high_water+?) "
                    "WHERE currency=? AND cash+?>=0", (change, change, currency, change),
                )
                if not result.rowcount:
                    raise ValueError(f"Insufficient unallocated {currency} to reduce capital.")
            self.db.execute("UPDATE control SET config=? WHERE id=1", (settings.model_dump_json(),))

    def set_halt(self, halted: bool):
        with self.db:
            self.db.execute("UPDATE control SET halted=? WHERE id=1", (int(halted),))

    def positions(self):
        return [dict(row) for row in self.db.execute("SELECT * FROM positions ORDER BY symbol")]

    def accounts(self):
        return [dict(row) for row in self.db.execute("SELECT * FROM accounts ORDER BY currency DESC")]

    def fills(self):
        return [dict(row) for row in self.db.execute("SELECT * FROM fills ORDER BY id DESC LIMIT 100")]

    def save_bars(self, symbol: str, bars: list[Bar], *, historical=False):
        policy = "IGNORE" if historical else "REPLACE"
        with self.db:
            self.db.executemany(
                f"INSERT OR {policy} INTO bars VALUES (:symbol,:time,:open,:high,:low,:close,:volume)",
                [dict(symbol=symbol, **asdict(bar)) for bar in bars],
            )

    def bars(self, symbol: str, limit: int, before: int | None = None) -> list[Bar]:
        rows = self.db.execute(
            "SELECT time,open,high,low,close,volume FROM bars WHERE symbol=? AND time<? "
            "ORDER BY time DESC LIMIT ?", (symbol, before or 2**63 - 1, limit)
        ).fetchall()
        return [Bar(**dict(row)) for row in reversed(rows)]
