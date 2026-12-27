"""Research-only prospective portfolios hosted by the local Phase 28 service."""
import asyncio
from contextlib import closing
from decimal import Decimal
import json
import logging
import sqlite3

import httpx
import numpy as np
import pandas as pd
from websockets.asyncio.client import connect

from .archive24 import parse
from .catalog24 import WS, get, retry_delay
from .engine import now_ms
from .ledger60 import (ROOT, DB, BTC, HELD, DAY, SYMBOLS, upcoming, init, save, load,
                       execute, snapshot, current)
from .learning59 import examples, fit, FEATURES
from .market_data.binance import SOURCE, VENUE
from .market_data.types import Quote
from .samples58 import features
from .signals56 import signals

STOP = ROOT/"PAUSE"
STREAM = WS+"?streams="+"/".join(s.lower()+"@ticker" for s in SYMBOLS)


def train():
    # No Phase 59 holdout data or labels are loaded.
    models = fit(examples("train")[0],examples("validation")[0])
    if (models["logistic"][1], models["boost"][1]) != (.4,.45):
        raise ValueError("Training inputs differ from Phase 59")
    return models


def catalog(symbols):
    with httpx.Client(timeout=10) as client:
        params = dict(symbols=json.dumps(sorted(symbols),separators=(",",":"))) if symbols else {}
        info = get(client,"exchangeInfo",**params)
    return {r["symbol"] for r in info["symbols"] if r["symbol"] in SYMBOLS
            and r["status"]=="TRADING" and r["isSpotTradingAllowed"] and r["quoteAsset"]=="USDT"}


def history(client,symbol,slot):
    first, end = slot-71*DAY, slot-DAY
    raw = get(client,"klines",symbol=symbol,interval="1d",startTime=first,endTime=end-1,limit=70)
    rows = [parse(r,first,end) for r in raw]
    if [r[0] for r in rows] != list(range(first,end,DAY)):
        raise ValueError("Missing closed day")
    return pd.DataFrame(rows,columns="t open high low close volume buy".split()).set_index("t")


def plan(slot, models, active):
    if slot-DAY > now_ms() or BTC not in active:
        raise ValueError("Reference unavailable")
    targets = dict(A=[], B=[], C=[], D=[], E=[BTC])
    scores, missing = {}, []
    with httpx.Client(timeout=10) as client:
        btc = history(client,BTC,slot)
        for s in HELD:
            if s not in active:
                missing.append(s)
                continue
            try:
                frame = history(client,s,slot)
            except ValueError:
                missing.append(s)
                continue
            if not signals(frame,btc,np.array([slot]))["revert"][0]:
                continue
            targets["A"].append(s)
            targets["D"].append(s)
            x = pd.DataFrame([features(frame,btc,slot)],columns=FEATURES)
            scores[s] = {}
            for book, name in (("B","logistic"),("C","boost")):
                model, threshold = models[name]
                p = float(model.predict_proba(x)[0,1])
                scores[s][book] = p
                if p >= threshold:
                    targets[book].append(s)
    return dict(targets=targets,scores=scores,missing=missing)


def decode(message, at):
    event = json.loads(message)
    x = event["data"]
    if (x["e"]!="24hrTicker" or x["s"] not in SYMBOLS
            or event["stream"]!=x["s"].lower()+"@ticker"):
        raise ValueError("Unexpected stream")
    return Quote(x["s"],SOURCE,VENUE,"USDT",int(x["E"]),at,int(x["L"]),
                 *(Decimal(x[k]) for k in ("b","B","a","A")))


def backoff(exc, delay):
    response = getattr(exc,"response",None)
    if getattr(response,"status_code",0) in (401,403,418,429,451):
        return max(3600,retry_delay(response.headers.get("Retry-After","")))
    return delay


async def prepare(worker):
    delay = 30
    while True:
        try:
            if worker.models is None:
                worker.models = await asyncio.to_thread(train)
            at = now_ms()
            slot = upcoming(at)
            if (at >= slot-DAY+60000 and load(worker.db,slot)[1] is None
                    and BTC in worker.active and not STOP.exists()):
                result = await asyncio.to_thread(plan,slot,worker.models,worker.active.copy())
                save(worker.db,slot,now_ms(),result)
            worker.error = False
            delay = 30
            await asyncio.sleep(15)
        except Exception as exc:
            logging.exception("Phase 60 preparation unavailable")
            worker.error = True
            await asyncio.sleep(backoff(exc,delay))
            delay = min(delay*2,600)


class Worker:
    def __init__(self,db):
        self.db = db
        self.start = init(db,now_ms())
        self.active = set()
        self.quotes = {}
        self.session = 0
        self.models = None
        self.error = False

    def report(self):
        result = snapshot(self.db,self.quotes,now_ms(),self.session,self.active)
        result.update(start=self.start, paused=STOP.exists(), trained=self.models is not None,
                      error=self.error, eligible=sorted(self.active))
        return result

    async def stream(self):
        delay = 5
        refresh = 0
        while True:
            try:
                async with connect(STREAM,open_timeout=10,close_timeout=2) as ws:
                    while True:
                        if not 0 <= now_ms()-self.session < 23000:
                            started = now_ms()
                            full = started >= refresh
                            self.active = await asyncio.to_thread(catalog, None if full else self.active)
                            if full:
                                refresh = started+3600000
                            self.session = started
                        raw = await asyncio.wait_for(ws.recv(),10)
                        at = now_ms()
                        q = decode(raw,at)
                        # Preserve the original receipt time. Never fill ahead of local time.
                        lead = q.event_time-at
                        if 0 < lead <= 1000:
                            await asyncio.sleep((lead+2)/1000)
                            at = now_ms()
                        if not current(q,at,self.session,self.active):
                            continue
                        prev = self.quotes.get(q.symbol)
                        if prev and q.event_time <= prev.event_time:
                            continue
                        self.quotes[q.symbol] = q
                        delay = 5
                        if not STOP.exists():
                            execute(self.db,q,now_ms(),self.session,self.active)
            except Exception as exc:
                self.quotes.clear()
                self.active.clear()
                self.session = 0
                logging.exception("Phase 60 ticker unavailable")
                await asyncio.sleep(backoff(exc,delay))
                delay = min(delay*2,300)


async def monitor60(state):
    ROOT.mkdir(parents=True,exist_ok=True)
    with closing(sqlite3.connect(DB)) as db:
        worker = Worker(db)
        state.phase60 = worker
        task = asyncio.create_task(prepare(worker))
        try:
            await worker.stream()
        finally:
            state.phase60 = None
            task.cancel()
            await asyncio.gather(task,return_exceptions=True)
