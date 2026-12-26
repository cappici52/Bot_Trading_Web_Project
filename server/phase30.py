"""Loopback, simulator-only research dashboard and unattended collector."""
import asyncio
from contextlib import asynccontextmanager,closing
from decimal import Decimal
import json
import logging
from logging.handlers import RotatingFileHandler
import sqlite3
from fastapi import FastAPI, HTTPException, Request, Response
from fastapi.staticfiles import StaticFiles
from starlette.middleware.trustedhost import TrustedHostMiddleware
import uvicorn
from websockets.asyncio.client import connect
from .market_data.binance import SOURCE,VENUE,WS,retry_delay
from .market_data.types import Quote
from .forward29 import active
from .history29 import fetch,now_ms
from .runtime import execution_lock
from .lab30 import (DB,ROOT,DAY,WEEK,WINDOW,SYMBOL,init,accounts,expire,pending,
                    mark,plan,settle,targets,valid)
from .stats30 import checkpoints,stats


def decode(message,t):
    x = json.loads(message)["data"]
    if x["e"]!="24hrTicker" or x["s"]!=SYMBOL:
        raise ValueError("Unexpected ticker")
    return Quote(SYMBOL,SOURCE,VENUE,"USDT",x["E"],t,x["L"],
                 *(Decimal(x[k]) for k in ("b","B","a","A")))


def schedule(db,t):
    expire(db,t)
    slot = pending(db,t)
    if db.execute("select count(*) from journal where slot=?",(slot,)).fetchone()[0]==12:
        slot += WEEK
    return slot,t//DAY,t>=slot,t>=slot+WINDOW


async def stream(state):
    delay = 2
    while True:
        try:
            async with connect(WS+"?streams=btcusdt@ticker",open_timeout=10,close_timeout=2) as ws:
                session = 0
                while True:
                    if now_ms()-session>=22000:
                        session = now_ms()
                        if not await asyncio.to_thread(active):
                            raise ValueError("Spot unavailable")
                    raw = await asyncio.wait_for(ws.recv(),8)
                    t = now_ms()
                    q = decode(raw,t)
                    if valid(q,t,session):
                        state.tick = (q,session)
                        delay = 2
                    else:
                        state.tick = (None,0)
        except Exception as e:
            state.tick = (None,0)
            logging.exception("Ticker unavailable")
            response = getattr(e,"response",None)
            if getattr(response,"status_code",0) in (401,403,418,429,451):
                delay = max(3600,retry_delay(response.headers.get("Retry-After","")))
            await asyncio.sleep(delay)
            delay = min(300,delay*2)


async def worker(state):
    cached = None
    minute = None
    retry = 0
    db = state.db
    while True:
        try:
            t = now_ms()
            key = schedule(db,t)
            slot = key[0]
            if key!=cached and t>=retry:
                state.signal = None
                try:
                    close = (await asyncio.to_thread(fetch,SYMBOL,slot-221*DAY,
                                                     min(slot-DAY,t//DAY*DAY-DAY))).close
                    if schedule(db,now_ms())!=key:
                        continue
                    signals = targets(close,slot,t,accounts(db))
                    state.signal = (key,signals,now_ms())
                    cached = key
                except Exception:
                    logging.exception("Closed bars unavailable")
                    retry = now_ms()+60000
            t = now_ms()
            q,session = state.tick
            if valid(q,t,session):
                if state.signal and key==cached and key[2]:
                    settle(db,t,q,session,state.signal[2],slot,state.signal[1])
                    if schedule(db,t)!=key:
                        state.signal = None
                        minute = None
                if t//60000!=minute:
                    mark(db,t,q,session)
                    minute = t//60000
            state.failed = False
        except Exception:
            state.failed = True
            logging.exception("Lab error")
            await asyncio.sleep(5)
        await asyncio.sleep(1)


def summary(t):
    with closing(sqlite3.connect(DB)) as db:
        return dict(reports=checkpoints(db,t),stats=stats(db,t+1))


async def monitor(state):
    while True:
        try:
            state.summary = await asyncio.to_thread(summary,now_ms())
        except Exception:
            logging.exception("Reporting error")
            state.summary = None
        await asyncio.sleep(30)


@asynccontextmanager
async def lifespan(app):
    ROOT.mkdir(exist_ok=True,parents=True)
    with execution_lock(ROOT/"service"),closing(sqlite3.connect(DB)) as db:
        init(db,now_ms())
        state = app.state
        state.db,state.tick,state.signal,state.summary,state.failed = db,(None,0),None,None,False
        tasks = [asyncio.create_task(f(state)) for f in (worker,stream,monitor)]
        try:
            yield
        finally:
            for task in tasks:
                task.cancel()
            await asyncio.gather(*tasks,return_exceptions=True)


app = FastAPI(lifespan=lifespan,docs_url=None,redoc_url=None,openapi_url=None)
app.add_middleware(TrustedHostMiddleware,allowed_hosts=["localhost","127.0.0.1"])


@app.post("/api/pause")
async def pause(request:Request,paused:bool):
    if request.headers.get("origin") not in ("http://127.0.0.1:8793","http://localhost:8793") or request.headers.get("x-lab")!="30":
        raise HTTPException(403)
    with app.state.db as db:
        db.execute("update config set paused=?",(paused,))
    expire(db,now_ms())
    return dict(paused=paused)


@app.get("/api/lab")
async def lab(response:Response,offset:int=0):
    response.headers["Cache-Control"] = "no-store"
    state = app.state
    t = now_ms()
    db = state.db
    start,paused = db.execute("select started,paused from config").fetchone()
    book = accounts(db)
    journal = [dict(slot=s,account=k,at=a,action=b,**json.loads(d)) for s,k,a,b,d in db.execute(
        "select * from journal order by slot desc,account limit 24 offset ?",(max(0,offset),))]
    q,session = state.tick
    live = valid(q,t,session)
    quote = dict(bid=float(q.bid),ask=float(q.ask),event=q.event_time) if live else None
    slot = pending(db,t)
    if db.execute("select count(*) from journal where slot=?",(slot,)).fetchone()[0]==12:
        slot += WEEK
    plans = {}
    if state.signal and state.signal[0]==(slot,t//DAY,t>=slot,t>=slot+WINDOW):
        for key,s in state.signal[1].items():
            if t>=slot+WINDOW and key.startswith("strict"):
                continue
            plans[key] = dict(**s,**(plan(book[key],s,q) if live and not paused else {}))
    return dict(at=t,started=start,paused=bool(paused),failed=state.failed,quote=quote,slot=slot,
                book=book,plans=plans,journal=journal,summary=state.summary)


dist = ROOT.parents[1]/"web"/"dist"
if dist.is_dir():
    app.mount("/",StaticFiles(directory=dist,html=True))


if __name__=="__main__":
    ROOT.mkdir(exist_ok=True,parents=True)
    logging.basicConfig(level=logging.INFO,format="%(asctime)s %(levelname)s %(message)s",
                        handlers=[RotatingFileHandler(ROOT/"service.log",maxBytes=500000,backupCount=2)])
    uvicorn.run(app,host="127.0.0.1",port=8793,access_log=False,log_config=None)
