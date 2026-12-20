import argparse
import asyncio
import json
import sqlite3
from collections import defaultdict
from contextlib import ExitStack, closing, contextmanager
from datetime import UTC, datetime
from decimal import Decimal
from pathlib import Path

from .book import Book
from .decisions import WARMUP, decide, swing_frame
from .engine import Engine, now_ms
from .market_data.binance import SOURCE, SYMBOLS, run_binance
from .market_data.types import QUOTE_TTL_MS
from .model_experiment import cost_stress
from .models import Settings
from .paper.ledger import PaperLedger, amount
from .research_history import HOUR
from .runtime import execution_lock
from .shadow import COST_STRESS_BPS, MIN_CLOSED_TRADES, expectancy_interval
from .strategy_audit import COOLDOWN_HOURS, COST_FLOOR_MULTIPLIER, efficient_entry

ROOT = Path(__file__).resolve().parents[1] / "data" / "strategy-forward"
ROLES = ("original", "candidate", "higher_costs")
NORMAL = Settings()
STRESSED = cost_stress(NORMAL)
PROTOCOL = {"version": 1, "symbols": list(SYMBOLS), "timeframe": "1h",
            "cooldown_hours": COOLDOWN_HOURS, "atr_cost_multiple": COST_FLOOR_MULTIPLIER,
            "minimum_closed_trades": MIN_CLOSED_TRADES, "stress_add_bps": COST_STRESS_BPS,
            "settings": {role: (STRESSED if role == "higher_costs" else NORMAL).model_dump() for role in ROLES}}


class AuditedLedger(PaperLedger):
    def __init__(self, engine):
        super().__init__(engine)
        self.db.executescript("""
            CREATE TABLE IF NOT EXISTS study_quotes (
                id INTEGER PRIMARY KEY, order_id INTEGER NOT NULL REFERENCES paper_orders(id),
                fill_id INTEGER UNIQUE REFERENCES paper_fills(id), recorded_at INTEGER NOT NULL,
                event_time INTEGER NOT NULL, received_at INTEGER NOT NULL,
                venue TEXT NOT NULL, sequence INTEGER NOT NULL,
                bid TEXT NOT NULL, ask TEXT NOT NULL, bid_size TEXT NOT NULL, ask_size TEXT NOT NULL
            );
            CREATE UNIQUE INDEX IF NOT EXISTS study_quote_at_submission
                ON study_quotes(order_id) WHERE fill_id IS NULL;
        """)

    def record_quote(self, order_id, quote, at, fill_id=None):
        self.db.execute("INSERT INTO study_quotes(order_id,fill_id,recorded_at,event_time,received_at,venue,sequence,"
                        "bid,ask,bid_size,ask_size) VALUES (?,?,?,?,?,?,?,?,?,?,?)",
                        (order_id, fill_id, at, quote.event_time, quote.received_at, quote.venue, quote.sequence,
                         str(quote.bid), str(quote.ask), str(quote.bid_size), str(quote.ask_size)))


class ForwardStudy(Engine):
    def __init__(self, directory, books):
        super().__init__(books.enter_context(open_book(directory / "market.sqlite3")))
        self.book.db.executescript("""
            CREATE TABLE IF NOT EXISTS study_protocol (
                id INTEGER PRIMARY KEY CHECK(id=1), started_at INTEGER NOT NULL, config TEXT NOT NULL
            );
            CREATE TABLE IF NOT EXISTS study_signals (
                symbol TEXT NOT NULL, candle_time INTEGER NOT NULL, decided_at INTEGER NOT NULL,
                baseline TEXT NOT NULL, candidate TEXT NOT NULL,
                PRIMARY KEY(symbol,candle_time)
            );
            CREATE TABLE IF NOT EXISTS study_progress (
                id INTEGER PRIMARY KEY CHECK(id=1), checked_at INTEGER NOT NULL, state TEXT NOT NULL
            );
            CREATE TABLE IF NOT EXISTS study_checkpoint (
                id INTEGER PRIMARY KEY CHECK(id=1), result TEXT NOT NULL
            );
            CREATE TABLE IF NOT EXISTS study_gaps (
                last_seen INTEGER PRIMARY KEY, resumed_at INTEGER NOT NULL
            );
        """)
        with self.book.transaction():
            self.book.db.execute("INSERT OR IGNORE INTO study_protocol VALUES (1,?,?)",
                                 (now_ms(), json.dumps(PROTOCOL, sort_keys=True)))
            self.started_at, existing = self.book.db.execute("SELECT started_at,config FROM study_protocol").fetchone()
            if json.loads(existing) != PROTOCOL:
                raise ValueError("The study protocol changed. Use a different study directory.")
        self.arms = {}
        for name in ROLES:
            book = books.enter_context(open_book(directory / f"{name}.sqlite3"))
            arm = Engine(book, production=True, ledger_class=AuditedLedger)
            expected = STRESSED if name == "higher_costs" else NORMAL
            if book.existed and arm.settings != expected:
                raise ValueError(f"The locked configuration no longer matches {name}.")
            if not book.existed:
                arm.configure(expected)
            arm.quotes, arm.sessions = self.quotes, self.sessions
            arm.session_guards, arm.instrument_rules = self.session_guards, self.instrument_rules
            arm.bot_mode = "RUNNING"
            self.arms[name] = arm
        prior = self.book.db.execute("SELECT checked_at,state FROM study_progress").fetchone()
        self.last_seen = prior[0] if prior else None
        self.received = json.loads(prior[1]).get("received", {}) if prior else {}
        self.publish(now_ms())

    def status(self, provider, status):
        super().status(provider, status)
        if status != "Connected":
            for arm in self.arms.values():
                with arm.book.transaction():
                    for order in arm.paper.open_orders():
                        arm.paper.terminate(order["id"], "CANCELLED", "Forward study feed interrupted")
        self.publish(now_ms())

    def on_quote(self, quote, at=None):
        at = now_ms() if at is None else at
        self.quotes[quote.symbol] = quote
        if not self.quote(quote.symbol, at):
            return
        for arm in self.arms.values():
            arm.paper.on_quote(quote, at)
        key = quote.symbol, "1h"
        candle = self.live_candles.pop(key, None)
        if candle is not None and self.started_at < candle + HOUR <= at < candle + 2 * HOUR:
            self.signal(quote.symbol, candle, at)

    def signal(self, symbol, candle, at):
        bars = self.book.market_bars(SOURCE, symbol, "1h", 500, candle + HOUR)
        if (len(bars) < WARMUP or bars[-1].time != candle or
                any(b.time - a.time != HOUR for a, b in zip(bars, bars[1:]))):
            return
        row = swing_frame(bars).iloc[-1]
        baseline = decide(row, NORMAL.strategy)[0]
        candidate = baseline
        if baseline == "BUY":
            last_accepted = self.book.db.execute(
                "SELECT max(candle_time) FROM study_signals WHERE symbol=? AND candidate='BUY'", (symbol,),
            ).fetchone()[0]
            if not (row.close > row.ema_50 > row.ema_200 and
                    efficient_entry(candle, row.atr / row.close, last_accepted, NORMAL)):
                candidate = "HOLD"
        with self.book.transaction():
            saved = self.book.db.execute("INSERT OR IGNORE INTO study_signals VALUES (?,?,?,?,?)",
                                         (symbol, candle, at, baseline, candidate))
        if not saved.rowcount:
            return
        for name, arm in self.arms.items():
            side = baseline if name == "original" else candidate
            position = arm.paper.position(symbol)
            if (side == "BUY" and position is None) or (side == "SELL" and position is not None):
                try:
                    arm.paper.submit(symbol, side, "MARKET", None, None, f"forward:{symbol}:{candle}", at, "Strategy signal")
                except ValueError as exc:
                    arm.paper.risk.event(at, "FORWARD_ORDER_REJECTION", str(exc), symbol)

    def publish(self, at):
        valid = {symbol: q.received_at for symbol in SYMBOLS if (q := self.quote(symbol, at))}
        self.received.update(valid)
        fresh = len(valid) == len(SYMBOLS)
        state = {"feed": self.feeds[SOURCE], "fresh": fresh, "equity": {},
                 "received": self.received, "valid": list(valid)}
        for name, arm in self.arms.items():
            exposure = arm.paper.value("USDT", at) if fresh else None
            state["equity"][name] = float(amount(arm.paper.account("USDT")["cash"]) + exposure) if exposure is not None else None
        with self.book.db:
            if self.last_seen and at - self.last_seen > QUOTE_TTL_MS:
                self.book.db.execute("INSERT OR IGNORE INTO study_gaps VALUES (?,?)", (self.last_seen, at))
            self.book.db.execute("INSERT OR REPLACE INTO study_progress VALUES (1,?,?)",
                                 (at, json.dumps(state, allow_nan=False)))
        self.last_seen = at

    async def monitor(self, pulse=None):
        minute = None
        while True:
            at = now_ms()
            for arm in self.arms.values():
                arm.paper.expire(at)
            self.publish(at)
            if pulse:
                pulse()
            current_minute = at // 60_000
            if current_minute != minute:
                minute = current_minute
                self.checkpoint(at)
            await asyncio.sleep(2)

    def checkpoint(self, at):
        if self.book.db.execute("SELECT 1 FROM study_checkpoint").fetchone():
            return
        state = report(self.book.path.parent, at)
        if state["fresh_quotes"] and state["checks"]["enough_trades"]:
            decision = {"checked_at": state["checked_at"], "arms": state["arms"], "checks": state["checks"]}
            with self.book.db:
                self.book.db.execute("INSERT OR IGNORE INTO study_checkpoint VALUES (1,?)",
                                     (json.dumps(decision, allow_nan=False),))


@contextmanager
def open_book(path):
    book = Book(path)
    try:
        yield book
    finally:
        book.db.close()


async def collect(directory, pulse=None):
    with execution_lock(directory / "market.sqlite3"), ExitStack() as books:
        study = ForwardStudy(directory, books)
        print(f"Forward study started at {iso_time(study.started_at)}", flush=True)
        try:
            async with asyncio.TaskGroup() as tasks:
                monitor = tasks.create_task(study.monitor(pulse))
                await tasks.create_task(run_binance(study))
                monitor.cancel()
        finally:
            if study.feeds[SOURCE] != "Provider access unavailable":
                study.status(SOURCE, "Stopped")


def open_readonly(path):
    db = sqlite3.connect(path.resolve().as_uri() + "?mode=ro", uri=True)
    db.row_factory = sqlite3.Row
    return db


def execution_summary(db, gaps=()):
    totals = defaultdict(Decimal)
    positions = {}
    opened = {}
    closed = []
    interrupted = 0
    latest = None
    for fill in db.execute("""
        SELECT f.*, s.bid AS start_bid,s.ask AS start_ask, s.recorded_at AS submit_at,
               e.bid AS fill_bid,e.ask AS fill_ask,e.recorded_at AS fill_at
        FROM paper_fills f JOIN study_quotes s ON s.order_id=f.order_id AND s.fill_id IS NULL
        JOIN study_quotes e ON e.fill_id=f.id ORDER BY f.id
    """):
        bid, ask = Decimal(fill["fill_bid"]), Decimal(fill["fill_ask"])
        mid = (bid + ask) / 2
        start_mid = (Decimal(fill["start_bid"]) + Decimal(fill["start_ask"])) / 2
        buy = fill["side"] == "BUY"
        sign = 1 if buy else -1
        touch = ask if buy else bid
        quantity = amount(fill["quantity"])
        totals["fees"] += amount(fill["fee"])
        totals["spread"] += sign * (touch - mid) * quantity
        totals["move_after_submit"] += sign * (mid - start_mid) * quantity
        totals["slippage"] += sign * (amount(fill["price"]) - touch) * quantity
        totals["fill_records"] += 1
        totals["fill_delay_ms"] += fill["fill_at"] - fill["submit_at"]
        held, pnl = positions.get(fill["symbol"], (0, 0))
        if not held:
            opened[fill["symbol"]] = fill["fill_at"]
        position = (held + sign * fill["quantity"], pnl + (fill["pnl"] or 0))
        if position[0]:
            positions[fill["symbol"]] = position
        else:
            closed.append({"net_pnl": float(amount(position[1]))})
            start = opened.pop(fill["symbol"])
            crossed = any(start < end and fill["fill_at"] > begin for begin, end in gaps)
            interrupted += int(crossed)
            latest = {"symbol": fill["symbol"], "at": fill["fill_at"], "reason": fill["reason"],
                      "net": closed[-1]["net_pnl"], "crossed_gap": crossed}
            positions.pop(fill["symbol"], None)
    interval = expectancy_interval(closed)
    return {"closed_trades": len(closed), "expectancy": sum(row["net_pnl"] for row in closed) / len(closed) if closed else None,
            "expectancy_interval": interval, "costs": {key: float(totals[key]) for key in
                                                      ("fees", "spread", "move_after_submit", "slippage")},
            "fills": int(totals["fill_records"]),
            "interrupted_trades": interrupted, "latest_close": latest,
            "average_fill_delay_ms": float(totals["fill_delay_ms"] / totals["fill_records"]) if totals["fill_records"] else None}


def iso_time(at):
    return datetime.fromtimestamp(at / 1_000, UTC).isoformat(timespec="seconds")


def report(directory, at):
    with closing(open_readonly(directory / "market.sqlite3")) as market:
        started_at = market.execute("SELECT started_at FROM study_protocol").fetchone()[0]
        checked_at, payload = market.execute("SELECT checked_at,state FROM study_progress").fetchone()
        progress = json.loads(payload)
        signals = market.execute("SELECT count(*) FROM study_signals").fetchone()[0]
        saved = market.execute("SELECT result FROM study_checkpoint").fetchone()
        checkpoint = json.loads(saved[0]) if saved else None
        gaps = []
        if market.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='study_gaps'").fetchone():
            gaps = market.execute("SELECT last_seen,resumed_at FROM study_gaps ORDER BY resumed_at DESC").fetchall()
    alive = 0 <= at - checked_at <= QUOTE_TTL_MS
    quotes = {symbol: {"received_at": stamp, "fresh": alive and symbol in progress.get("valid", [])
                       and stamp is not None and 0 <= at - stamp <= QUOTE_TTL_MS}
              for symbol in SYMBOLS for stamp in [progress.get("received", {}).get(symbol)]}
    fresh = progress["fresh"] and alive and all(q["fresh"] for q in quotes.values())
    arms = {}
    for name in ROLES:
        with closing(open_readonly(directory / f"{name}.sqlite3")) as db:
            metrics = execution_summary(db, gaps)
            metrics["positions"] = [{"symbol": symbol, "quantity": float(amount(quantity)), "entry": cost / quantity}
                                    for symbol, quantity, cost in db.execute(
                                        "SELECT symbol,quantity,cost FROM paper_positions WHERE quantity>0 ORDER BY symbol")]
            drawdown = db.execute("SELECT max(100.0 * max(0, high_water-equity)/high_water) "
                                  "FROM paper_equity_points WHERE currency='USDT' AND high_water>0").fetchone()[0]
            halted = db.execute("SELECT risk_halted FROM paper_accounts WHERE currency='USDT'").fetchone()[0]
        equity = progress["equity"][name] if fresh else None
        arms[name] = metrics | {"net_return_pct": 100 * (equity / NORMAL.usdt_capital - 1) if equity is not None else None,
                                "max_drawdown_pct": drawdown, "risk_halted": bool(halted)}
    base, candidate, stress = (arms[name] for name in ROLES)
    interval = candidate["expectancy_interval"]
    checks = {"enough_trades": candidate["closed_trades"] >= MIN_CLOSED_TRADES,
              "positive_expectancy_interval": interval is not None and interval[0] > 0,
              "beats_original": fresh and candidate["net_return_pct"] > base["net_return_pct"],
              "positive_stressed_return": fresh and stress["net_return_pct"] > 0,
              "drawdown_within_limit": fresh and not candidate["risk_halted"] and candidate["max_drawdown_pct"] is not None
              and base["max_drawdown_pct"] is not None
              and candidate["max_drawdown_pct"] <= min(NORMAL.max_drawdown_pct, base["max_drawdown_pct"] + 1)}
    return {"started_at": iso_time(started_at), "checked_at": iso_time(checked_at),
            "as_of": at, "ttl_ms": QUOTE_TTL_MS, "paused": (directory / "paused").exists(),
            "feed": progress["feed"], "alive": alive, "quotes": quotes, "target": MIN_CLOSED_TRADES,
            "gap_count": len(gaps), "last_gap": list(gaps[0]) if gaps else None,
            "fresh_quotes": bool(fresh), "signals_recorded": signals, "arms": arms,
            "checks": checks, "decision_checkpoint": checkpoint,
            "eligible_for_further_research": checkpoint is not None and all(checkpoint["checks"].values())}


def main():
    parser = argparse.ArgumentParser(description="Run or inspect the prospective Binance paper strategy study.")
    parser.add_argument("command", choices=("run", "status"))
    parser.add_argument("--directory", type=Path, default=ROOT)
    args = parser.parse_args()
    try:
        if args.command == "run":
            asyncio.run(collect(args.directory))
        else:
            print(json.dumps(report(args.directory, now_ms()), indent=2, allow_nan=False))
    except KeyboardInterrupt:
        return
    except (OSError, RuntimeError, ValueError, sqlite3.Error) as exc:
        parser.exit(1, f"{exc}\n")


if __name__ == "__main__":
    main()
