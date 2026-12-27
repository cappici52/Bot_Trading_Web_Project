"""Phase 35 autonomous observer. Never connects a paper ledger or a broker."""
import asyncio
from contextlib import closing
import logging
import sqlite3
from fastapi import APIRouter, HTTPException, Request,Response
from .book import Book
from .engine import Engine,now_ms
from .market_data.binance import SOURCE,run_binance
from .planner35 import context,propose,WEIGHTS,MINUTE,HOUR
from .journal35 import (SYMBOLS,active,advance,compact_page,create,fresh,init,stats,transition,unpack)
from .replay35 import ROOT,REPORT,read,run as replay
from .news34 import DB as NEWS,FEEDS
from .edge_history import open_readonly
from .swing31 import ROOT as SWING
from .day32 import REPORT as DAY_REPORT

router = APIRouter()


def headlines(at):
    try:
        with closing(open_readonly(NEWS)) as db:
            good = {s for s, in db.execute("SELECT source FROM feeds WHERE state='ok' AND due>=? AND ok<=?",
                                            (at-2*MINUTE,at))}
            recent = db.execute("""SELECT source,title,url,seen FROM events
                WHERE kind='new' AND seen BETWEEN ? AND ? ORDER BY seen DESC LIMIT 1""",(at-HOUR,at)).fetchone()
            if recent:
                return "recent",dict(recent)
            return ("quiet" if good==set(FEEDS) else "missing"),None
    except (sqlite3.Error,OSError):
        return "missing",None


def historical():
    try:
        swing = read(SWING/"study.json")
        day = read(DAY_REPORT)
        return dict(swing=swing["passed"] if swing else None,day=day["candidates"] if day else None,
                    technical=read(REPORT))
    except (KeyError,ValueError,OSError):
        return {}


def confirmation(p,scan,ask):
    if (scan["state"] in ("down","volatile") or scan["news"]=="recent"
            or "btc" in scan["blocks"] or scan["style"]!=p["style"]):
        return "cancel"
    if (not scan["blocks"] and scan["tf"]["5m"] and scan["tf"]["15m"]
            and p["zone"][0]<=ask<=p["entry"]):
        return "yes"
    return "wait"


class Observer:
    def __init__(self,book):
        self.book = book
        self.engine = Engine(book)
        self.db = book.db
        init(self.db)
        self.paused = bool(self.db.execute("SELECT paused FROM control35").fetchone()[0])
        self.cache,self.scans,self.last,self.open,self.recorded = {},{},{},{},{}
        self.news,self.headline,self.checked = "missing",None,0
        for row in active(self.db):
            transition(self.db,row,"INTERRUPTED",now_ms(),cause="restart")

    def interrupt(self,s,t,cause):
        if s in self.open:
            transition(self.db,self.open[s],"INTERRUPTED",t,cause=cause)
            del self.open[s]

    def pause(self,value):
        with self.db:
            self.db.execute("UPDATE control35 SET paused=?",(value,))
        self.paused = value
        if value:
            for s in SYMBOLS:
                self.interrupt(s,now_ms(),"pause")

    def candles(self,s,venue):
        key = venue//(5*MINUTE)
        if self.cache.get(s,(None,))[0]!=key:
            def bars(symbol,k):
                return self.book.market_bars(SOURCE,symbol,k,250 if k=="1m" else 82,before=venue)
            data = {k:bars(s,k) for k in ("1m","1h","4h","1d")}
            self.cache[s] = key,context(data,bars("BTCUSDT","1h"),venue)
        return self.cache[s][1]

    def tick(self,s,t):
        if t-self.last.get(s,t)>5000:
            self.interrupt(s,t,"gap")
        q = self.engine.quote(s,t)
        if not fresh(q,s,t):
            self.scans.pop(s,None)
            return
        self.last[s] = t
        existing = self.open.get(s)
        # Keep evaluating exits on eligible bid even if news, flow or candles are missing.
        if existing and existing["state"]!="WAIT_CONFIRM":
            advance(self.db,existing,q,t,"wait")
            if existing["state"]=="CLOSED":
                del self.open[s]
        depth = self.engine.liquidity(q,t)
        if not depth:
            self.scans.pop(s,None)
            return
        try:
            c = self.candles(s,t+q.clock_offset_ms)
        except ValueError:
            self.scans.pop(s,None)
            return
        f = depth["flow"]
        pressure = f["delta"]/(f["buy"]+f["sell"]) if f and f["buy"]+f["sell"] else None
        plan = propose(c,float(q.ask),depth["spread_bps"],depth["imbalance"],pressure,self.news,t)
        self.scans[s] = dict(plan=plan,at=t,event=q.event_time,bid=float(q.bid),ask=float(q.ask),
                             valid=depth["valid_until"],bars=c["bars"])
        if self.paused:
            return
        if existing and existing["state"]=="WAIT_CONFIRM":
            advance(self.db,existing,q,t,confirmation(existing["plan"],plan,float(q.ask)))
            if existing["state"] in ("CANCELLED","EXPIRED"):
                del self.open[s]
        if not existing and self.recorded.get(s)!=c["bar"]:
            row = create(self.db,s,plan)
            self.recorded[s] = c["bar"]
            if row and row["state"]=="WAIT_CONFIRM":
                self.open[s] = row

    async def process(self):
        while True:
            now = now_ms()
            if now-self.checked>=10000:
                self.news,self.headline = await asyncio.to_thread(headlines,now)
                self.checked = now
            for s in SYMBOLS:
                try:
                    self.tick(s,now_ms())
                except Exception:
                    self.scans.pop(s,None)
                    logging.exception("Planner unavailable %s",s)
                    await asyncio.sleep(3)
            await asyncio.sleep(.5)

    def snapshot(self,offset):
        at = now_ms()
        scans = {s:r for s,r in self.scans.items() if 0<=at-r["at"]<=5000 and at<=r["valid"]
                 and fresh(self.engine.quote(s,at),s,at)}
        return dict(at=at,feed=self.engine.feeds[SOURCE],symbols=SYMBOLS,scans=scans,
                    queue=list(self.open.values()),paused=self.paused,weights=WEIGHTS,stats=stats(self.db),
                    history=historical(),news=self.news,headline=self.headline,
                    journal=[unpack(x) for x in self.db.execute(
                        "SELECT * FROM plans35 ORDER BY id DESC LIMIT 30 OFFSET ?",(max(0,offset),))])


async def monitor(app):
    while True:
        try:
            book = Book(ROOT/"research.sqlite")
            with closing(book.db):
                observer = Observer(book)
                app.state.planner = observer
                tasks = [asyncio.create_task(run_binance(observer.engine)),asyncio.create_task(observer.process())]
                try:
                    try:
                        await asyncio.to_thread(replay)
                    except Exception:
                        logging.exception("Historical planner evaluation unavailable")
                    await asyncio.gather(*tasks)
                finally:
                    app.state.planner = None
                    for task in tasks:
                        task.cancel()
                    await asyncio.gather(*tasks,return_exceptions=True)
        except Exception:
            logging.exception("Planner unavailable")
            await asyncio.sleep(60)


def worker(request):
    obj = getattr(request.app.state,"planner",None)
    if obj is None:
        raise HTTPException(503,"Research worker unavailable")
    return obj


@router.get("/api/planner")
async def planner(request:Request,response:Response,offset:int=0,compact:bool=False):
    response.headers["Cache-Control"]="no-store"
    if compact:
        return compact_page(worker(request).db,offset)
    return worker(request).snapshot(offset)


@router.post("/api/planner/pause")
async def pause(request:Request,paused:bool):
    if request.headers.get("origin") not in ("http://127.0.0.1:8798","http://localhost:8798") or request.headers.get("x-lab")!="35":
        raise HTTPException(403)
    worker(request).pause(paused)
    return dict(paused=paused)
