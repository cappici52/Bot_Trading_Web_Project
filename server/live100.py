"""Independent forward journal for Phase 99. No order APIs or synthetic fills."""
import asyncio
from collections import Counter, defaultdict
import json
import logging
import sqlite3

import numpy as np

from .backtest100 import ROOT, PROTOCOL
from .engine import now_ms
from .journal35 import fresh
from .market_data.binance import SOURCE, SYMBOLS
from .observations import aggregate
from .plans100 import M, FRAMES, levels, metrics, confirms, advance, outcome, stats
from .signals98 import state


def candles(book,symbol,frame,end,n):
    width = FRAMES[frame]
    if width<60:
        a = aggregate(book.market_bars(SOURCE,symbol,"1m",n*width,end),width,end)
    else:
        a = book.market_bars(SOURCE,symbol,frame,n,end)
    if len(a)!=n or any(b.time!=end-(n-i)*width*M for i,b in enumerate(a)):
        raise ValueError("Missing closed bars")
    return a


def create(book,symbol,frame,cut,tick):
    a = candles(book,symbol,frame,cut,60)
    btc = candles(book,"BTCUSDT","1h",cut//(60*M)*(60*M),25)
    market = state(btc)
    data = np.array([(b.high,b.low,b.close) for b in a])
    for kind,side,level,risk in levels(frame,tick,*metrics(*data.T)):
        yield dict(key="/".join([symbol,frame,kind]),symbol=symbol,frame=frame,cut=cut,
                   expires=cut+FRAMES[frame]*M,side=side,level=level,risk=risk,
                   market=market,stop=round(level-side*risk,8),hit=0,touched=False,stage="waiting")


def signal(p,book,now):
    step = 1 if p["frame"]=="5m" else 5
    end = now//(step*M)*(step*M)
    if "activation" in p and end-2*step*M<p["activation"]:
        return False
    if end<=max(p["cut"]+step*M,p.get("checked",0)) or now-end>=M:
        return False
    try:
        bars = candles(book,p["symbol"],"5m",end,2) if step==5 else book.market_bars(
            SOURCE,p["symbol"],"1m",2,end)
    except ValueError:
        return False
    if len(bars)!=2 or [b.time for b in bars]!=[end-2*step*M,end-step*M]:
        return False
    p["checked"]=end
    return confirms(p["side"],p["level"],p["risk"],*((b.open,b.high,b.low,b.close) for b in bars))


def arm(p,q,at,stage):
    p.update(stage=stage,armed=at,seq=q.sequence)


def transition(p,book,q,at):
    side = p["side"]
    bid,ask = float(q.bid),float(q.ask)
    mid,spread = (ask+bid)/2,ask-bid
    price = ask if side==1 else bid
    if p["stage"] in ("waiting","ready"):
        if at>=p["expires"]:
            p["stage"]="expired"
            return
        if abs(price-p["level"])<=p["risk"]*.25:
            p["touched"]=True
        if p["stage"]=="waiting":
            if signal(p,book,at) and abs(price-p["level"])<=p["risk"]*.5:
                arm(p,q,at,"ready")
            return
        if at-p["armed"]>5000:
            p["stage"]="gap"
        elif at>=p["armed"]+250 and q.sequence>p["seq"] and q.received_at>=p["armed"]+250:
            if abs(price-p["level"])>p["risk"]*.5:
                p["stage"]="waiting"
            elif float(q.ask_size if side==1 else q.bid_size)*mid>=100:
                p.update(stage="open",entered=at,fill=mid,spread=spread,until=at+3*FRAMES[p["frame"]]*M)
        return
    if p["stage"]=="open":
        exit_price = bid if side==1 else ask
        why = advance(p,exit_price,exit_price,exit_price,at>=p["until"])
        if why:
            p["reason"]=why
            arm(p,q,at,"closing")
    elif p["stage"]=="closing":
        if at-p["armed"]>5000:
            p["stage"]="gap"
        elif (at>=p["armed"]+250 and q.sequence>p["seq"] and q.received_at>=p["armed"]+250 and
              float(q.bid_size if side==1 else q.ask_size)*p["fill"]>=100):
            p.update(stage="closed",result=outcome(p,mid,spread,at,p["reason"]))


class Monitor:
    step = staticmethod(transition)
    symbols = SYMBOLS
    eligible = staticmethod(fresh)

    def tick_size(self,symbol):
        return float(self.engine.paper.rules(symbol,"LIMIT")[3])

    def __init__(self,engine,db):
        self.engine,self.db = engine,db
        db.execute("CREATE TABLE IF NOT EXISTS samples(k TEXT,cut INTEGER,stage TEXT,data TEXT,PRIMARY KEY(k,cut))")
        db.execute("UPDATE samples SET stage='gap' WHERE stage IN ('waiting','ready','open','closing')")
        db.commit()
        self.active,self.seen,self.last = {},{},{}
        self.at,self.failed = 0,False

    def save(self,p):
        self.db.execute("INSERT OR REPLACE INTO samples VALUES(?,?,?,?)",
                        (p["key"],p["cut"],p["stage"],json.dumps(p,allow_nan=False)))

    def schedule(self,at):
        for frame,minutes in FRAMES.items():
            yield frame,at//(minutes*M)*(minutes*M)

    def generate(self,s,frame,cut,at):
        return list(create(self.engine.book,s,frame,cut,self.tick_size(s)))

    def annotate(self,p,at):
        p.update(created=at,late=at-p["cut"]>=M)
        if p["frame"]=="1d" and p["key"]==p["symbol"]+"/1d/BREAKOUT" and hasattr(self.engine,"daily_buy"):
            from .live103 import stamp
            stamp(self,p)

    def tick(self,at):
        engine = self.engine
        with self.db:
            for s in self.symbols:
                q = engine.quote(s,at)
                good = (not engine.halted and engine.production and engine.feeds.get(SOURCE)=="Connected"
                        and self.eligible(q,s,at))
                gap = at-self.last.get(s,at)>5000
                if good:
                    self.last[s]=at
                for key,p in list(self.active.items()):
                    if p["symbol"]!=s:
                        continue
                    old = p.copy()
                    if gap or engine.halted:
                        p["stage"]="gap"
                    elif good:
                        self.step(p,engine.book,q,at)
                    if old!=p:
                        self.save(p)
                    if p["stage"] in ("closed","expired","gap"):
                        del self.active[key]
                if not good:
                    continue
                for frame,cut in self.schedule(at):
                    if self.seen.get((s,frame))==cut:
                        continue
                    if self.db.execute("SELECT 1 FROM samples WHERE k LIKE ? AND cut=? LIMIT 1",
                                       (s+"/"+frame+"/%",cut)).fetchone():
                        self.seen[s,frame]=cut
                        continue
                    try:
                        plans = self.generate(s,frame,cut,at)
                    except (ValueError,KeyError):
                        continue
                    for p in plans:
                        self.annotate(p,at)
                        if p["key"] in self.active:
                            p["stage"]="overlap"
                        else:
                            self.active[p["key"]]=p
                        self.save(p)
                    self.seen[s,frame]=cut
        self.at,self.failed=at,False

    async def run(self):
        while True:
            try:
                self.tick(now_ms())
                await asyncio.sleep(.5)
            except Exception:
                logging.exception("Phase 100 observation interrupted")
                self.failed=True
                self.last.clear()
                self.last.update({s:0 for s in self.symbols})
                await asyncio.sleep(5)


def forward_stats(path,**options):
    rows,counts = defaultdict(list),defaultdict(Counter)
    db = sqlite3.connect(path.as_uri()+"?mode=ro",uri=True)
    try:
        for k,stage,data in db.execute("SELECT k,stage,data FROM samples"):
            p = json.loads(data)
            n = counts[k]
            n["plans"]+=1
            n[stage]+=1
            n["touched"]+=int(p["touched"])
            n["confirmed"]+=int("entered" in p)
            if p["late"]:
                n["late"]+=1
            elif stage=="closed":
                rows[k].append(p["result"])
    finally:
        db.close()
    return {k:stats(rows[k],v,50,**options) for k,v in counts.items()}


def summary(path):
    forward = forward_stats(path)
    try:
        history = json.loads((ROOT/"history.json").read_text())
        if history["protocol"]!=PROTOCOL:
            history=None
    except (OSError,KeyError,ValueError):
        history=None
    return dict(history=history,forward=forward)
