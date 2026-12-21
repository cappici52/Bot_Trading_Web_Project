"""Independent 90-day Phase 12 forward study. Only audited, eligible spot quotes can fill."""
import asyncio
import json
from datetime import UTC, datetime
from decimal import Decimal

import numpy as np
import pandas as pd

from .allocation_audit import WEIGHTS, match
from .engine import Engine, now_ms
from .league import HoldLedger, eligible
from .market_data.binance import SOURCE, SYMBOLS, VENUE
from .market_data.types import QUOTE_TTL_MS
from .models import Settings
from .paper.ledger import amount, floor_step
from .strategy_forward import HOUR, open_book

DAY = 24*HOUR
MINUTE = 60_000
CONFIG = Settings(usdt_capital=10_000, allocation_pct=18, max_exposure_pct=50)
PROTOCOL = dict(version=1, days=90, symbols=list(SYMBOLS), weights=WEIGHTS, ema=[10,30],
                lookback=45, decision_hour=1, settings=CONFIG.model_dump())
ROLES = ("active","passive")


def history(book, symbol, interval, count, end):
    step = DAY if interval=="1d" else 4*HOUR
    rows = book.db.execute(
        "SELECT time,open,close FROM market_candles WHERE source=? AND venue=? AND currency='USDT' "
        "AND symbol=? AND timeframe=? AND closed=1 AND time>=? AND time<? ORDER BY time",
        (SOURCE,VENUE,symbol,interval,end-count*step,end)).fetchall()
    if [r[0] for r in rows] != list(range(end-count*step,end,step)):
        return None
    values = np.asarray([(r[1],r[2]) for r in rows],dtype=float)
    return values if np.isfinite(values).all() and values.min()>0 else None


def daily_trend(closes):
    fast,slow = (closes.ewm(span=n,adjust=False).mean() for n in (10,30))
    states = np.select([(closes>fast)&(fast>slow),(closes<fast)&(fast<slow)],
                       ["up","down"], default="range")
    return fast, slow, states


def signal(book, day, passive):
    bars = history(book,"BTCUSDT","1d",120,day)
    if bars is None:
        return None
    closes = pd.Series(bars[:,1])
    fast,slow,states = daily_trend(closes)
    if passive is None:
        parts = [history(book,s,"4h",45*6,day) for s in SYMBOLS]
        if any(p is None for p in parts):
            return None
        # Calibration only. The last day of the replay uses the preceding day's signal.
        passive = min(.50,match(np.stack(parts,axis=1),np.repeat(states[-46:-1],6),CONFIG,6))
    return dict(regime=str(states[-1]),close=float(closes.iloc[-1]),fast=float(fast.iloc[-1]),
                slow=float(slow.iloc[-1]),active=WEIGHTS[states[-1]],passive=passive)


def periods(marks, capital):
    result = {}
    for key,pattern in (("daily","%Y-%m-%d"),("weekly","%G-W%V"),("monthly","%Y-%m")):
        groups = {}
        for row in marks:
            label = datetime.fromtimestamp(row["at"]/1000,UTC).strftime(pattern)
            groups[label] = row
        previous = dict.fromkeys(ROLES,capital)
        rows = []
        for label,row in groups.items():
            rows.append(dict(period=label,at=row["at"],**{
                r:100*(row[r]/previous[r]-1) for r in ROLES}))
            previous = row
        result[key] = rows[::-1]
    return result


class AllocationForward:
    def __init__(self, source, stack):
        self.source = source
        root = source.book.path.parent/(source.book.path.name+".phase15")
        self.db = stack.enter_context(open_book(root/"study.sqlite3")).db
        self.db.executescript("""
            CREATE TABLE IF NOT EXISTS protocol(id INTEGER PRIMARY KEY, config TEXT, started INTEGER,
                passive REAL, completed INTEGER);
            CREATE TABLE IF NOT EXISTS decisions(day INTEGER PRIMARY KEY, at INTEGER, evidence TEXT);
            CREATE TABLE IF NOT EXISTS marks(minute INTEGER PRIMARY KEY, at INTEGER, active REAL, passive REAL);
            CREATE TABLE IF NOT EXISTS gaps(started INTEGER PRIMARY KEY, resumed INTEGER, reason TEXT);
        """)
        with self.db:
            self.db.execute("INSERT OR IGNORE INTO protocol(id,config) VALUES(1,?)",(json.dumps(PROTOCOL),))
        raw,self.started,self.passive,self.completed = self.db.execute(
            "SELECT config,started,passive,completed FROM protocol").fetchone()
        self.arms = {}
        self.locked = json.loads(raw)!=PROTOCOL
        for role in ROLES:
            path = root/(role+".sqlite3")
            if self.started and not path.exists():
                self.locked = True
                break
            book = stack.enter_context(open_book(path))
            arm = Engine(book,production=True,ledger_class=HoldLedger)
            if not book.existed:
                arm.configure(CONFIG)
            self.locked |= arm.settings != CONFIG
            arm.bot_mode = "RUNNING"
            arm.instrument_rules = source.instrument_rules
            self.arms[role] = arm
        self.last_day, self.count = self.db.execute("SELECT MAX(day),COUNT(*) FROM decisions").fetchone()
        self.last_mark = self.db.execute("SELECT MAX(at) FROM marks").fetchone()[0]
        self.last_seen = self.last_mark
        self.last_quotes = {}
        self.ready = None
        self.state = "waiting"
        self.retry = 0
        self.cached_mark = None
        self.summary = {}
        self.vols = {}

    def quotes(self, at):
        if (not self.source.production or self.source.halted or self.source.feeds[SOURCE]!="Connected"
                or self.source.entitlements.get(SOURCE)!="PUBLIC"):
            return {}
        quotes = {}
        for s in SYMBOLS:
            q = self.source.quote(s,at)
            if not eligible(q,s,at) or s not in self.source.instrument_rules:
                return {}
            try:
                self.arms["active"].paper.rules(s,"MARKET")
            except (KeyError,ValueError,ArithmeticError):
                return {}
            quotes[s] = q
        return quotes

    def cancel(self, reason):
        for arm in self.arms.values():
            for order in arm.paper.open_orders():
                arm.paper.cancel(order["id"],reason)
        self.last_quotes = {}

    def wait(self, at, reason):
        if self.state!=reason or self.last_quotes:
            self.cancel(reason)
            if self.started and not self.completed:
                with self.db:
                    self.db.execute("INSERT OR IGNORE INTO gaps VALUES(?,NULL,?)",(at,reason))
        self.state = reason

    def equity(self, role, at):
        paper = self.arms[role].paper
        return amount(paper.account("USDT")["cash"])+paper.value("USDT",at)

    def decide(self, day, at, evidence, quotes):
        previous = self.db.execute("SELECT evidence FROM decisions ORDER BY day DESC LIMIT 1").fetchone()
        old = json.loads(previous[0]) if previous else {}
        prior = {(a["role"],a["symbol"]):a for a in old.get("actions",[])}
        orders = []
        evidence["actions"] = []
        for role,arm in self.arms.items():
            paper = arm.paper
            target = self.equity(role,at)*Decimal(str(evidence[role]))/len(SYMBOLS)
            for s,q in quotes.items():
                step,minimum,maximum,tick,notional = paper.rules(s,"MARKET")
                position = paper.position(s)
                held = amount(position["quantity"]) if position else Decimal(0)
                buy_price = paper.adjusted(q.ask,"BUY",tick)
                delta = target-held*q.bid
                side = "BUY" if delta>0 else "SELL"
                qty = floor_step(abs(delta)/(buy_price if delta>0 else q.bid),step)
                action = dict(role=role,symbol=s,side="HOLD",reason="unchanged")
                past = prior.get((role,s),{})
                incomplete = past.get("side") in ("BUY","SELL") and (
                    not past.get("order") or paper.order(past["order"])["status"]!="FILLED")
                if old.get(role)!=evidence[role] or incomplete:
                    action["reason"] = "below_minimum" if target or held else "cash"
                    if qty>=minimum and qty>0 and qty*(q.ask if delta>0 else q.bid)>=notional:
                        reason = evidence["regime"] if role=="active" else "matched"
                        action.update(side=side,quantity=str(min(qty,maximum)),
                                      reason="retry" if incomplete and old.get(role)==evidence[role] else reason)
                        orders.append(action)
                evidence["actions"].append(action)
        with self.db:
            self.db.execute("INSERT INTO decisions VALUES(?,?,?)",(day,at,json.dumps(evidence)))
            if not self.started:
                self.db.execute("UPDATE protocol SET started=?,passive=?",(at,evidence["passive"]))
                self.started,self.passive = at,evidence["passive"]
        self.last_day = day
        self.count += 1
        for action in sorted(orders,key=lambda r:r["side"]=="BUY"):
            role,s = action["role"],action["symbol"]
            try:
                order = self.arms[role].paper.submit(s,action["side"],"MARKET",Decimal(action["quantity"]),
                    None,f"phase15:{day}:{s}",at,action["reason"])
                action["order"] = order["id"]
            except ValueError as exc:
                action["error"] = str(exc)
            with self.db:
                self.db.execute("UPDATE decisions SET evidence=? WHERE day=?",(json.dumps(evidence),day))

    def step(self, at):
        if self.locked or self.completed:
            self.state = "locked" if self.locked else "complete"
            return
        quotes = self.quotes(at)
        if not quotes:
            self.wait(at,"halted" if self.source.halted else "waiting")
            return
        day = (at-HOUR)//DAY*DAY
        if (not self.last_day or day>self.last_day) and (not self.ready or self.ready[0]!=day):
            if at<self.retry:
                return
            evidence = signal(self.source.book,day,self.passive)
            if evidence is None:
                self.retry = at+10_000
                self.wait(at,"history")
                return
            self.ready = day,evidence
            # Revalidate prices after calibration on the next worker tick.
            return
        if self.last_seen and at-self.last_seen>QUOTE_TTL_MS:
            self.cancel("Feed gap")
            if self.started and at-self.last_seen>2*MINUTE:
                with self.db:
                    self.db.execute("INSERT OR IGNORE INTO gaps VALUES(?,?,'offline')",(self.last_seen,at))
        if self.state!="running":
            with self.db:
                self.db.execute("UPDATE gaps SET resumed=? WHERE resumed IS NULL",(at,))
        self.last_seen = at
        self.state = "running"
        changed = [s for s,q in quotes.items() if q.sequence>self.last_quotes.get(s,-1)]
        self.last_quotes = {s:q.sequence for s,q in quotes.items()}
        for arm in self.arms.values():
            arm.quotes = quotes
            arm.sessions = {s:"OPEN" for s in quotes}
            arm.paper.expire(at)
            pending = {o["symbol"] for o in arm.paper.open_orders()}
            for s in changed:
                if s in pending:
                    arm.paper.on_quote(quotes[s],at)
        done = self.started and at-self.started>=90*DAY and self.count>=90
        if done:
            self.cancel("Study complete")
        elif not self.last_day or day>self.last_day:
            if any(min(q.received_at,q.event_time-q.clock_offset_ms)<day+HOUR for q in quotes.values()):
                return
            self.decide(day,at,self.ready[1],quotes)
        if done or not self.last_mark or at//MINUTE>self.last_mark//MINUTE:
            values = []
            for role,arm in self.arms.items():
                with arm.book.transaction():
                    arm.paper.risk.observe("USDT",arm.paper.value("USDT",at),at)
                values.append(float(self.equity(role,at)))
            with self.db:
                self.db.execute("INSERT OR REPLACE INTO marks VALUES(?,?,?,?)",(at//MINUTE,at,*values))
                if done:
                    self.db.execute("UPDATE protocol SET completed=?",(at,))
                    self.completed,self.state = at,"complete"
            self.last_mark = at

    def report(self, at):
        fresh = (not self.locked and self.state=="running" and self.last_seen is not None
                 and 0<=at-self.last_seen<=QUOTE_TTL_MS and bool(self.quotes(at)))
        rows = {}
        if self.last_mark and self.last_mark!=self.cached_mark:
            daily = self.db.execute("""SELECT * FROM marks WHERE minute IN
                (SELECT MAX(minute) FROM marks GROUP BY minute/1440) ORDER BY minute""").fetchall()
            self.summary = periods(daily,CONFIG.usdt_capital)
            for role in ROLES:
                returns = [r[role] for r in self.summary["daily"][1:-1]]
                self.vols[role] = float(np.std(returns,ddof=1)*np.sqrt(365)) if len(returns)>=2 else None
            self.cached_mark = self.last_mark
        last = self.db.execute("SELECT * FROM marks ORDER BY minute DESC LIMIT 1").fetchone()
        for role,arm in self.arms.items():
            paper = arm.paper
            account = paper.account("USDT")
            equity = last[role] if self.completed and last else float(self.equity(role,at)) if fresh and self.started else None
            fills,fees = paper.db.execute("SELECT COUNT(*),COALESCE(SUM(fee),0) FROM paper_fills").fetchone()
            rows[role] = dict(equity=equity,net=100*(equity/CONFIG.usdt_capital-1) if equity is not None else None,
                              cash=float(amount(account["cash"])),fills=fills,fees=float(amount(fees)),
                              vol=self.vols.get(role),blocked=bool(account["risk_halted"]),pending=len(paper.open_orders()))
        decisions = []
        for day,stamp,raw in self.db.execute("SELECT * FROM decisions ORDER BY day DESC"):
            evidence = json.loads(raw)
            for action in evidence["actions"]:
                if "order" in action and action["role"] in self.arms:
                    order = self.arms[action["role"]].paper.order(action["order"])
                    action.update(status=order["status"],filled=order["quantity"]-order["remaining"],
                                  error=order["terminal_reason"])
            decisions.append(dict(day=day,at=stamp,**evidence))
        status = "waiting" if self.state=="running" and not fresh else self.state
        return dict(state=status,started=self.started,completed=self.completed,updated=self.last_seen,
                    earliest_end=self.started+90*DAY if self.started else None,observed=self.count,
                    capital=CONFIG.usdt_capital,rows=rows,periods=self.summary,decisions=decisions,
                    gaps=self.db.execute("SELECT COUNT(*) FROM gaps").fetchone()[0])

    async def run(self):
        while True:
            self.step(now_ms())
            await asyncio.sleep(.5)
