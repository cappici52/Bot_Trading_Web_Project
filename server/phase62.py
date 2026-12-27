"""Independent candle reader, live Binance quote stream and local research journal."""
import asyncio
from contextlib import closing
from decimal import Decimal
import json
import logging
import sqlite3

import httpx
from websockets.asyncio.client import connect
from .catalog24 import WS, get
from .engine import now_ms
from .market_data.binance import SOURCE, VENUE
from .market_data.types import Quote
from .phase60 import backoff
from .research62 import ROOT, SYMBOLS, MINUTE, FRAMES, report
from .signals62 import scan
from .ledger62 import DB, STOP, WINDOW, init, valid, advance, expire, record, report_live

STREAM = WS+"?streams="+"/".join(s.lower()+"@ticker" for s in SYMBOLS)


def catalog():
    with httpx.Client(timeout=6) as client:
        info = get(client,"exchangeInfo",symbols=json.dumps(SYMBOLS,separators=(",",":")))
    return {r["symbol"] for r in info["symbols"] if r["symbol"] in SYMBOLS
            and r["status"]=="TRADING" and r["isSpotTradingAllowed"] and r["quoteAsset"]=="USDT"}


def decode(raw,at):
    packet = json.loads(raw)
    x = packet["data"]
    if (x["s"] not in SYMBOLS or x["e"]!="24hrTicker"
            or packet["stream"]!=x["s"].lower()+"@ticker"):
        raise ValueError("Unexpected quote")
    return Quote(x["s"],SOURCE,VENUE,"USDT",int(x["E"]),at,int(x["L"]),
                 *(Decimal(x[k]) for k in ("b","B","a","A")))


class Study:
    def __init__(self,db):
        self.db = db
        self.start = init(db,now_ms())
        self.last = {}
        self.active = set()
        self.session = 0
        self.candles = {}
        try:
            self.history = report()
        except (OSError,ValueError,KeyError):
            self.history = None

    def fresh(self,at):
        return {s for s,t in self.last.items() if s in self.active and 0<=at-t<=5000
                and 0<=at-self.session<30000}

    def snapshot(self):
        at = now_ms()
        return dict(at=at,start=self.start,fresh=sorted(self.fresh(at)),paused=STOP.exists(),
                    candles=self.candles,history=self.history,**report_live(self.db))

    async def monitor(self):
        done = 0
        while True:
            at = now_ms()
            end = at//MINUTE*MINUTE
            try:
                paused = STOP.exists()
                expire(self.db,at,set() if paused else self.fresh(at))
                if not paused and done!=end and 1000<=at-end<WINDOW:
                    _,data = await asyncio.to_thread(scan,at)
                    if not STOP.exists():
                        record(self.db,self.start,end,data,now_ms())
                        self.candles = {s:dict(end=end,frames=list(rows)) for s,rows in data.items()}
                        if sum(map(len,data.values()))==len(SYMBOLS)*len(FRAMES):
                            done = end
            except Exception:
                logging.exception("Phase 62 candles unavailable")
                await asyncio.sleep(4)
            await asyncio.sleep(1)

    async def stream(self):
        delay = 5
        while True:
            try:
                async with connect(STREAM,open_timeout=10,close_timeout=2) as ws:
                    while True:
                        if not 0<=now_ms()-self.session<22000:
                            started = now_ms()
                            self.active = await asyncio.to_thread(catalog)
                            self.session = started
                        raw = await asyncio.wait_for(ws.recv(),8)
                        q = decode(raw,now_ms())
                        lead = q.event_time-q.received_at
                        if 0<lead<=1000:
                            await asyncio.sleep((lead+2)/1000)
                        at = now_ms()
                        if not valid(q,at,self.session,self.active):
                            continue
                        stamp = min(q.event_time,q.received_at)
                        if stamp<=self.last.get(q.symbol,0):
                            continue
                        if at-self.last.get(q.symbol,at)>5000:
                            expire(self.db,at,self.fresh(at))
                        self.last[q.symbol] = stamp
                        delay = 5
                        if not STOP.exists():
                            advance(self.db,q,now_ms(),self.session,self.active)
            except Exception as exc:
                logging.exception("Phase 62 quote feed unavailable")
                self.last.clear()
                self.active.clear()
                self.session = 0
                await asyncio.sleep(backoff(exc,delay))
                delay = min(delay*2,300)


async def monitor62(state):
    ROOT.mkdir(parents=True,exist_ok=True)
    with closing(sqlite3.connect(DB)) as db:
        study = Study(db)
        state.phase62 = study
        task = asyncio.create_task(study.monitor())
        try:
            await study.stream()
        finally:
            state.phase62 = None
            task.cancel()
            await asyncio.gather(task,return_exceptions=True)
