"""Independent research feed. No order ledger or access to the execution universe."""
import asyncio
from contextlib import closing
import json
import math
import sqlite3

from .archive101 import EXTRA, PLAN, ROOT
from .book import Book
from .engine import Engine
from .league import eligible
from .live100 import Monitor, forward_stats
from .market_data.binance import SOURCE, run_binance


class ExtraFeed:
    binance_symbols = tuple(EXTRA)
    minute_history_limit = 1000

    def __init__(self,base,storage,names=EXTRA):
        self.names=names
        self.binance_symbols=tuple(names)
        self.base,self.storage = base,storage
        self.book = self
        self.feeds,self.quotes,self.depth = {},{},{}
        self.sessions,self.instrument_rules,self.session_guards = {},{},{}
        self.live_candles,self.candles_closed,self.league_hours,self.minute_flow = {},{},{},{}

    @property
    def halted(self):
        return self.base.halted

    @property
    def production(self):
        return self.base.production

    def market_bars(self,source,symbol,*args,**kwargs):
        store = self.base.book if symbol=="BTCUSDT" else self.storage
        return store.market_bars(source,symbol,*args,**kwargs)

    def save_market_bars(self,source,venue,currency,symbol,*args):
        if symbol not in self.names:
            raise ValueError("Outside research feed")
        self.storage.save_market_bars(source,venue,currency,symbol,*args)

    def status(self,source,status):
        self.feeds[source]=status
        if status!="Connected":
            self.quotes.clear()
            self.depth.clear()
            self.minute_flow.clear()

    def on_quote(self,q):
        if q.symbol in self.names and q.source==SOURCE:
            self.quotes[q.symbol]=q

    def session(self,s,at):
        guard = self.session_guards.get(SOURCE)
        return guard(s,at) if guard else "UNKNOWN"

    def quote(self,s,at):
        q = self.quotes.get(s)
        if (self.production and self.feeds.get(SOURCE)=="Connected" and
                self.session(s,at)=="OPEN" and valid(q,s,at,self.names)):
            return q

    def limits(self,s):
        rules = self.instrument_rules[s]
        lot = rules["LOT_SIZE"]
        result = dict(tick=float(rules["PRICE_FILTER"]["tickSize"]),step=float(lot["stepSize"]),
                      minimum=float(lot["minQty"]),maximum=float(lot["maxQty"]),
                      notional=float((rules.get("NOTIONAL") or rules["MIN_NOTIONAL"])["minNotional"]))
        if not all(math.isfinite(v) and v>0 for v in result.values()):
            raise ValueError("Invalid symbol limits")
        return result

    def assets(self,at):
        rows=[]
        for s,label in self.names.items():
            q=self.quote(s,at)
            try:
                limits=self.limits(s) if q else None
            except (KeyError,TypeError,ValueError):
                limits=None
            rows.append(dict(symbol=s,label=label,category="Crypto",provider=SOURCE,currency="USDT",
                price=float(q.bid) if q else None,time=q.event_time if q else None,
                quote=dict(bid=float(q.bid),ask=float(q.ask),bid_size=float(q.bid_size),
                           ask_size=float(q.ask_size),received_at=q.received_at,venue=q.venue) if q else None,
                status="Live" if q else "Unavailable",feed_state="REALTIME" if q else "UNAVAILABLE",
                data_age_ms=at-q.received_at if q else None,last_candle=self.candles_closed.get((s,"1m")),
                market_session=self.session(s,at),limits=limits,signal=None,pending=None,trade_plan=None,
                liquidity=Engine.liquidity(self,q,at) if q else None,
                research_only=True,entitlement="PUBLIC"))
        return rows


def valid(q,s,at,names=EXTRA):
    return (s in names and q is not None and
            all(math.isfinite(x) for x in (q.bid,q.ask,q.bid_size,q.ask_size)) and
            eligible(q,s,at) and q.event_time-q.clock_offset_ms<=at)


class Observer(Monitor):
    symbols=tuple(EXTRA)
    eligible=staticmethod(valid)

    def tick_size(self,symbol):
        return self.engine.limits(symbol)["tick"]


def start(engine,stack,workers):
    ROOT.mkdir(exist_ok=True,parents=True)
    storage=Book(ROOT/"market.sqlite3")
    stack.enter_context(closing(storage.db))
    db=stack.enter_context(closing(sqlite3.connect(ROOT/"forward.sqlite3")))
    db.execute("PRAGMA journal_mode=WAL")
    engine.extra=ExtraFeed(engine,storage)
    observer=Observer(engine.extra,db)
    workers.append(asyncio.create_task(run_binance(engine.extra),name="binance101"))
    workers.append(asyncio.create_task(observer.run(),name="plans101"))
    return observer


def report():
    try:
        history=json.loads((ROOT/"report.json").read_text(encoding="utf8"))
        if history["plan"]!=PLAN:
            history=None
    except (OSError,ValueError,KeyError):
        history=None
    return dict(history=history,forward=forward_stats(ROOT/"forward.sqlite3"))
