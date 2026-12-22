"""Paired passive and immediate buy observations. No orders or simulated balances."""
from decimal import Decimal

from .depth20 import SIZES, impact, levels, walk
from .engine import Engine, now_ms
from .league import SOURCE, SYMBOLS
from .horizons import DAY
from .spread20 import summary

WINDOW = 30000
LATENCY = 250


class Probe:
    def __init__(self,q,at):
        self.at = self.last = at
        self.sequence = q.sequence
        self.limit = q.bid
        self.ask = q.ask
        self.qty = {n:Decimal(n)/q.ask for n in SIZES}
        self.market = {}
        self.crossed = set()

    def update(self,q,at,pair):
        if q.sequence<=self.sequence or at-self.last>5000 or at<self.last:
            return "gap"
        self.last,self.sequence = at,q.sequence
        event = q.event_time-q.clock_offset_ms
        if min(q.received_at,event)<self.at+LATENCY:
            return "wait"
        if max(q.received_at,event)>self.at+WINDOW:
            return "complete" if self.market else "gap"
        if not self.market:
            for n,qty in self.qty.items():
                costs = impact(pair,qty)
                if costs:
                    costs["arrival"] = float((walk(pair[0],qty)/self.ask-1)*10000)
                self.market[n] = costs
        # A touch is not evidence of execution. Require visible size strictly through bid.
        if q.ask<self.limit:
            available = sum(v for price,v in pair[0] if price<self.limit)
            self.crossed.update(n for n,qty in self.qty.items() if qty<=available)
        return "wait"


class Observer(Engine):
    def __init__(self,book):
        super().__init__(book)
        self.pending = {}
        self.db = book.db
        self.db.execute("""CREATE TABLE IF NOT EXISTS probes(
            symbol,at,size,buy,sell,spread,roundTrip,arrival,crossed,PRIMARY KEY(symbol,size,at))""")

    def status(self,provider,status):
        super().status(provider,status)
        if provider==SOURCE and status!="Connected":
            self.pending.clear()

    def observe_book(self,book,q):
        at = now_ms()
        s = q.symbol
        pair = levels(self,book,q,at)
        if not pair:
            self.pending.pop(s,None)
            return
        probe = self.pending.get(s)
        if probe:
            state = probe.update(q,at,pair)
            if state=="wait":
                return
            if state=="complete":
                with self.db:
                    for n,row in probe.market.items():
                        values = [row[k] if row else None for k in ("buy","sell","spread","roundTrip","arrival")]
                        self.db.execute("INSERT OR IGNORE INTO probes VALUES(?,?,?,?,?,?,?,?,?)",
                                        (s,probe.at,n,*values,int(n in probe.crossed)))
                    self.db.execute("DELETE FROM probes WHERE symbol=? AND size IN (100,1000,10000) AND at<?",
                                    (s,at-7*DAY))
        self.pending[s] = Probe(q,at)


def report(db,at):
    result = []
    for s in SYMBOLS:
        for n in SIZES:
            rows = db.execute("SELECT * FROM probes WHERE symbol=? AND size=? AND at BETWEEN ? AND ? ORDER BY at",
                              (s,n,at-DAY,at)).fetchall()
            complete = [r for r in rows if r["buy"] is not None]
            result.append(dict(symbol=s,size=n,n=len(rows),last=rows[-1]["at"] if rows else None,
                               market=len(complete),crossed=sum(r["crossed"] for r in rows),
                               **{k:summary([r[k] for r in complete]) for k in ("buy","sell","arrival","roundTrip")}))
    return result
