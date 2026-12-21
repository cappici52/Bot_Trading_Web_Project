"""Independent forward portfolios fed only by the running desk's spot stream."""
import asyncio
import json
from collections import defaultdict
from contextlib import ExitStack

from .decisions import WARMUP, decide, swing_frame
from .engine import Engine, now_ms
from .market_data.binance import SOURCE, SYMBOLS, VENUE
from .market_data.types import QUOTE_TTL_MS
from .models import Settings
from .paper.ledger import amount
from .shadow import apply_model
from .strategy_forward import AuditedLedger, HOUR, open_book

ROLES = "ABCDEFGH"


class HoldLedger(AuditedLedger):
    def protect(self, quote, at):
        # The passive comparison has no discretionary or protective exits.
        return


def eligible(q, symbol, at):
    return (q is not None and q.symbol == symbol and q.source == SOURCE and q.venue == VENUE
            and q.currency == "USDT" and q.current(at)
            and -1000 <= at - q.event_time + q.clock_offset_ms <= QUOTE_TTL_MS
            and 0 < q.bid < q.ask and min(q.bid_size, q.ask_size) > 0)


def choices(row, depth):
    result = {key:decide(row, strategy)[0] for key,strategy in
              zip("ABCD", ("regime", "trend", "reversion", "momentum"))}
    base = result["A"]
    flow = depth and depth["flow"]
    for key,allowed in (("E",depth and depth["imbalance"] > 0), ("F",flow and flow["delta"] > 0)):
        result[key] = "HOLD" if base=="BUY" and not allowed else base
    return result


def outcomes(db):
    positions = {}
    days = defaultdict(float)
    regimes = defaultdict(lambda: {"closed":0,"wins":0,"net":0.})
    fees = slippage = 0
    for r in db.execute("SELECT * FROM paper_fills ORDER BY id"):
        fees += r["fee"]
        slippage += r["friction"]
        held, net, regime = positions.get(r["symbol"], (0,0,r["reason"]))
        held += r["quantity"] if r["side"]=="BUY" else -r["quantity"]
        net += r["pnl"] or 0
        if held:
            positions[r["symbol"]] = held, net, regime
        else:
            positions.pop(r["symbol"])
            pnl = float(amount(net))
            days[r["time"]//86_400_000] += pnl
            group = regimes[regime]
            group["closed"] += 1
            group["wins"] += int(pnl>0)
            group["net"] += pnl
    return dict(regimes=dict(regimes), closed=sum(g["closed"] for g in regimes.values()),
                wins=sum(g["wins"] for g in regimes.values()), days=len(days),
                green=sum(v>0 for v in days.values()), fees=float(amount(fees)), slippage=float(amount(slippage)))


class League:
    def __init__(self, source, books: ExitStack, at):
        self.source = source
        root = source.book.path.parent / (source.book.path.name+".league")
        self.db = books.enter_context(open_book(root/"league.sqlite3")).db
        self.db.executescript("""
            CREATE TABLE IF NOT EXISTS league_config(id INTEGER PRIMARY KEY, started INTEGER, settings TEXT);
            CREATE TABLE IF NOT EXISTS league_signals(symbol TEXT, candle INTEGER, observed INTEGER,
                actions TEXT, PRIMARY KEY(symbol,candle));
            CREATE TABLE IF NOT EXISTS league_drawdown(role TEXT PRIMARY KEY, worst REAL);
        """)
        with self.db:
            self.db.execute("INSERT OR IGNORE INTO league_config VALUES (1,?,?)",
                            (at,source.settings.model_dump_json()))
        self.started, raw = self.db.execute("SELECT started,settings FROM league_config").fetchone()
        self.settings = Settings.model_validate_json(raw)
        self.arms = {}
        self.seen = {}
        self.hold_attempt = {}
        self.last = {}
        self.updated = 0
        self.cache = {}
        self.worst = dict(self.db.execute("SELECT role,worst FROM league_drawdown"))
        for role in ROLES:
            book = books.enter_context(open_book(root/f"{role}.sqlite3"))
            arm = Engine(book, production=True, ledger_class=HoldLedger if role=="H" else AuditedLedger)
            if not book.existed:
                arm.configure(self.settings)
            if arm.settings != self.settings:
                raise ValueError("League account configuration mismatch")
            arm.bot_mode = "RUNNING"
            arm.instrument_rules = source.instrument_rules
            self.arms[role] = arm

    def versions(self):
        registry = self.source.shadow
        return {s:registry.active(s,"1h") if registry else None for s in SYMBOLS}

    def quotes(self, at):
        if self.source.halted or self.source.feeds[SOURCE] != "Connected":
            return {}
        return {s:q for s in SYMBOLS if eligible(q:=self.source.quote(s,at),s,at)}

    def submit(self, role, symbol, side, at, key, regime):
        ledger = self.arms[role].paper
        if side=="HOLD" or (side=="BUY") == bool(ledger.position(symbol)):
            return
        try:
            ledger.submit(symbol,side,"MARKET",None,None,key,at,regime)
        except ValueError as exc:
            ledger.risk.event(at,"LEAGUE_REJECTED",str(exc),symbol)

    def signal(self, symbol, candle, at, q):
        bars = self.source.book.market_bars(SOURCE,symbol,"1h",250,candle+HOUR)
        if len(bars)<WARMUP or bars[-1].time!=candle or any(
                b.time-a.time!=HOUR for a,b in zip(bars,bars[1:])):
            return
        row = swing_frame(bars).iloc[-1]
        depth = self.source.liquidity(q,at)
        actions = choices(row,depth)
        regime = decide(row,"regime")[1]
        versions = self.versions()
        model = self.source.models.get(versions[symbol]) if all(versions.values()) else None
        if model and model["config"]["dataset_end"] <= candle:
            actions["G"] = apply_model(bars,model,"hybrid",actions["A"],[])[0]
        else:
            actions["G"] = "SELL" if actions["A"]=="SELL" else "HOLD"
        evidence = dict(actions=actions,regime=regime,version=versions[symbol],sequence=q.sequence,
                        imbalance=depth and depth["imbalance"],delta=depth and depth["flow"] and depth["flow"]["delta"])
        with self.db:
            saved = self.db.execute("INSERT OR IGNORE INTO league_signals VALUES (?,?,?,?)",
                                    (symbol,candle,at,json.dumps(evidence)))
        if saved.rowcount:
            for role,side in actions.items():
                self.submit(role,symbol,side,at,f"league:{symbol}:{candle}",regime)
        self.seen[symbol] = candle

    def cancel(self, arm, symbol):
        with arm.book.db:
            for order in arm.paper.open_orders():
                if order["symbol"]==symbol:
                    arm.paper.terminate(order["id"],"CANCELLED","League feed interrupted or halted")

    def step(self, at):
        quotes = self.quotes(at)
        full = len(quotes)==len(SYMBOLS)
        changed = set()
        for symbol in SYMBOLS:
            q = quotes.get(symbol)
            previous = self.last.get(symbol)
            if previous and (not q or q.received_at-previous.received_at>QUOTE_TTL_MS):
                for arm in self.arms.values():
                    self.cancel(arm,symbol)
                self.last.pop(symbol,None)
            if q and (not previous or q.sequence>previous.sequence):
                changed.add(symbol)
                self.last[symbol] = q
        for role,arm in self.arms.items():
            arm.quotes = quotes
            arm.sessions = {s:"OPEN" for s in quotes}
            arm.paper.expire(at)
            if not changed:
                continue
            for symbol in SYMBOLS:
                if symbol in changed and (arm.paper.position(symbol) or arm.paper.open_orders()):
                    arm.paper.on_quote(quotes[symbol],at)
            if full:
                equity = float(amount(arm.paper.account("USDT")["cash"])+arm.paper.value("USDT",at))
                high = float(amount(arm.paper.account("USDT")["high_water"]))
                dd = 100*(high-equity)/high
                if dd>self.worst.get(role,0):
                    self.worst[role] = dd
                    with self.db:
                        self.db.execute("INSERT OR REPLACE INTO league_drawdown VALUES (?,?)",(role,dd))
        if full:
            for symbol,q in quotes.items():
                if symbol not in changed:
                    continue
                passive = self.arms["H"].paper
                if (self.hold_attempt.get(symbol)!=at//HOUR and not passive.position(symbol) and not passive.db.execute(
                        "SELECT 1 FROM paper_orders WHERE symbol=? AND created_at>=?",(symbol,at//HOUR*HOUR)).fetchone()):
                    self.hold_attempt[symbol] = at//HOUR
                    self.submit("H",symbol,"BUY",at,f"hold:{symbol}:{at//HOUR}","Buy and hold")
                candle = self.source.league_hours.get(symbol)
                if (candle is not None and self.seen.get(symbol)!=candle and
                        self.started < candle+HOUR <= at < candle+HOUR+30_000 and
                        min(q.received_at,q.event_time-q.clock_offset_ms)>=candle+HOUR):
                    self.signal(symbol,candle,at,q)
        self.updated = at

    def report(self, at):
        fresh = len(self.quotes(at))==len(SYMBOLS) and 0<=at-self.updated<=QUOTE_TTL_MS
        versions = self.versions()
        rows = []
        for role,arm in self.arms.items():
            paper = arm.paper
            account = paper.account("USDT")
            last = paper.db.execute("SELECT MAX(id) FROM paper_fills").fetchone()[0]
            if self.cache.get(role,(-1,))[0]!=last:
                self.cache[role] = last,outcomes(paper.db)
            exposure = paper.value("USDT",at) if fresh else None
            equity = float(amount(account["cash"])+exposure) if exposure is not None else None
            net = (equity/self.settings.usdt_capital-1)*100 if equity is not None else None
            rows.append(dict(role=role,equity=equity,net=net,drawdown=self.worst.get(role,0),
                             enabled=role!="G" or all(versions.values()),blocked=bool(account["risk_halted"]),
                             held=[r["symbol"] for r in paper.positions()],pending=len(paper.open_orders()),
                             **self.cache[role][1]))
        def score(r):
            return (r["net"]-r["drawdown"],r["green"]/r["days"] if r["days"] else 0)
        ranked = sorted([r for r in rows if r["enabled"] and r["net"] is not None and
                         (r["held"] or r["closed"])],key=score,reverse=True)
        for i,r in enumerate(ranked):
            r["rank"] = ranked[i-1]["rank"] if i and score(r)==score(ranked[i-1]) else i+1
        decisions = [dict(symbol=r["symbol"],at=r["observed"],**json.loads(r["actions"]))
                     for r in self.db.execute("""SELECT * FROM league_signals WHERE (symbol,candle) IN
                        (SELECT symbol,MAX(candle) FROM league_signals GROUP BY symbol) ORDER BY symbol""")]
        return dict(started=self.started,updated=self.updated,fresh=fresh,halted=self.source.halted,
                    allocation=self.settings.allocation_pct,fee=self.settings.fee_bps,
                    slippage=self.settings.slippage_bps,latency=self.settings.latency_ms,
                    capital=self.settings.usdt_capital,rows=sorted(rows,key=lambda r:r.get("rank",99)),
                    decisions=decisions)

    async def run(self):
        while True:
            self.step(now_ms())
            await asyncio.sleep(.25)
