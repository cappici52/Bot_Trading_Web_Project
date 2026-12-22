"""Independent, long-only Phase 16 accounts. No access to other studies."""
from dataclasses import dataclass
from pathlib import Path

from .engine import Engine
from .league import HoldLedger, eligible
from .market_data.binance import SOURCE, SYMBOLS
from .market_data.types import QUOTE_TTL_MS
from .models import MINUTE, Settings
from .paper.ledger import amount
from .strategy_forward import AuditedLedger, open_book

ROOT = Path(__file__).resolve().parents[1] / "data" / "phase16"
DAY = 1440 * MINUTE


@dataclass(frozen=True)
class Style:
    interval: str
    minutes: int
    factor: int
    bars: int
    stop: float

    @property
    def step(self):
        return self.minutes * MINUTE

    def settings(self):
        return Settings(allocation_pct=15, stop_loss_pct=self.stop, trailing_stop_pct=self.stop,
                        take_profit_pct=2*self.stop, risk_per_trade_pct=.75)


STYLES = {
    "A": Style("1m", 1, 5, 15, .45),
    "B": Style("5m", 5, 3, 12, .7),
    "C": Style("15m", 15, 4, 32, 1.2),
    "D": Style("1h", 60, 4, 72, 2),
    "E": Style("4h", 240, 6, 126, 4),
    "F": Style("1d", 1440, 1, 0, 2),
}


class Accounts:
    def __init__(self, root, stack, *, pilots=None):
        root.mkdir(exist_ok=True, parents=True)
        self.root = root
        self.source = Engine(stack.enter_context(open_book(root/"feed.sqlite3")))
        self.db = self.source.book.db
        self.db.executescript("""
            CREATE TABLE IF NOT EXISTS trial(id INTEGER PRIMARY KEY, started INTEGER);
            CREATE TABLE IF NOT EXISTS marks(minute INTEGER, role TEXT, at INTEGER, equity REAL,
                PRIMARY KEY(minute,role));
            CREATE TABLE IF NOT EXISTS decisions(role TEXT,symbol TEXT,boundary INTEGER,at INTEGER,
                action TEXT,reason TEXT,PRIMARY KEY(role,symbol,boundary));
        """)
        self.arms = {}
        self.last = {}
        self.started = self.db.execute("SELECT max(started) FROM trial").fetchone()[0]
        self.mark = self.db.execute("SELECT max(minute) FROM marks").fetchone()[0]
        for role, style in (STYLES if pilots is None else pilots).items():
            path = root/f"{role}.sqlite3"
            if self.started and not path.exists():
                raise RuntimeError("Missing Phase 16 account")
            book = stack.enter_context(open_book(path))
            custom = pilots is not None or role=="F"
            arm = Engine(book, production=True, ledger_class=HoldLedger if custom else AuditedLedger)
            if not book.existed:
                arm.configure(style.settings())
            if arm.settings != style.settings():
                raise RuntimeError("Phase 16 configuration changed")
            arm.instrument_rules = self.source.instrument_rules
            arm.bot_mode = "RUNNING"
            self.arms[role] = arm
        if any(a.halted for a in self.arms.values()) or self.source.halted:
            self.halt(True)

    def halt(self, value):
        if value:
            self.source.halt(True)
        for arm in self.arms.values():
            arm.halt(value)
            if not value:
                arm.bot_mode = "RUNNING"
        if not value:
            self.source.halt(False)
        self.last.clear()

    def quotes(self, at):
        if self.source.halted or self.source.feeds.get(SOURCE) != "Connected":
            return {}
        return {s:q for s in SYMBOLS if eligible(q:=self.source.quote(s,at),s,at)}

    def equity(self, role, at):
        ledger = self.arms[role].paper
        value = ledger.value("USDT",at)
        return None if value is None else float(amount(ledger.account("USDT")["cash"])+value)

    def tick(self, at):
        quotes = self.quotes(at)
        for arm in self.arms.values():
            arm.quotes = quotes
            arm.sessions = {s:"OPEN" for s in quotes}
            arm.paper.expire(at)
            for order in arm.paper.open_orders():
                s = order["symbol"]
                if s not in quotes or s not in self.last or quotes[s].received_at-self.last[s].received_at > QUOTE_TTL_MS:
                    arm.paper.cancel(order["id"],"Feed gap")
            for s,q in quotes.items():
                if s not in self.last or q.sequence > self.last[s].sequence:
                    if arm.paper.position(s) or arm.paper.open_orders():
                        arm.paper.on_quote(q,at)
        self.last = quotes
        if len(quotes) != len(SYMBOLS):
            return False
        minute = at//MINUTE
        if minute != self.mark:
            with self.db:
                self.db.execute("INSERT OR IGNORE INTO trial VALUES(1,?)",(at,))
                self.db.executemany("INSERT OR IGNORE INTO marks VALUES(?,?,?,?)",
                                    [(minute,r,at,self.equity(r,at)) for r in self.arms])
            self.started = self.started or at
            self.mark = minute
        return True
