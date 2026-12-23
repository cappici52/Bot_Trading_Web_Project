"""Prospective paper sleeves only. No broker adapter."""
import asyncio
import json
import sqlite3
import logging
from decimal import Decimal
from contextlib import closing
import httpx
import pandas as pd
from websockets.asyncio.client import connect

from .catalog24 import WS, get, retry_delay
from .history25 import ROOT, SYMBOLS, load, aggregate, STEP, now_ms
from .signals25 import HOLD, FIELDS, RULES, examples, signals
from .models25 import fit, MODELS, CUTS, split
from .lab25 import FRAMES
from .league import eligible
from .market_data.types import Quote
from .market_data.binance import SOURCE, VENUE, candle, contiguous

CHECKS = {"count","profit","factor","drawdown","stress","interval","multiple","assets","periods"}


def approved(row):
    return (row["passed"] and row["frame"] in FRAMES and row["method"] in RULES+MODELS
            and set(row["checks"])==CHECKS and all(row["checks"].values()))


def journal(db):
    db.execute("""CREATE TABLE IF NOT EXISTS trades(
      strategy TEXT,s TEXT,slot INTEGER,entry INTEGER,ask REAL,capital REAL,qty REAL,
      due INTEGER,exit INTEGER,bid REAL,proceeds REAL,PRIMARY KEY(strategy,s,slot))""")


def observe(db,row,q,at,session_at,signal):
    if not approved(row) or not 0<=at-session_at<30000 or q.symbol not in SYMBOLS:
        return
    if not eligible(q,q.symbol,at) or q.event_time>at or q.clock_offset_ms!=0:
        return
    key = row["method"]+"-"+row["frame"]
    period = HOLD*STEP*FRAMES[row["frame"]]
    slot = at//period*period
    a,b = float(q.ask),float(q.bid)
    with db:
        prev = db.execute("SELECT slot,qty,due,proceeds FROM trades WHERE strategy=? AND s=? ORDER BY slot DESC LIMIT 1",
                          (key,q.symbol)).fetchone()
        if prev and prev[3] is None:
            if q.event_time>=prev[2] and float(q.bid_size)>=prev[1]:
                db.execute("UPDATE trades SET exit=?,bid=?,proceeds=? WHERE strategy=? AND s=? AND slot=?",
                           (q.event_time,b,b*prev[1]*.9985,key,q.symbol,prev[0]))
            return
        if signal!=slot or at-slot>60000 or q.event_time<slot or (prev and prev[0]>=slot):
            return
        cash = prev[3] if prev else 1000.
        qty = cash/(a*1.0015)
        if qty<=float(q.ask_size):
            db.execute("INSERT INTO trades VALUES(?,?,?,?,?,?,?,?,NULL,NULL,NULL)",
                       (key,q.symbol,slot,q.event_time,a,cash,qty,slot+period))


def models(rows):
    result = {}
    for frame,n in FRAMES.items():
        if any(r["frame"]==frame and r["method"] in MODELS for r in rows):
            data = pd.concat([examples(aggregate(load(s),n),n,s) for s in SYMBOLS[:4]])
            train,_ = split(data,CUTS[-2],CUTS[-1])
            result[frame] = fit(train)
    return result


def prepare(rows,trained,slots):
    with httpx.Client(timeout=10) as c:
        for frame in sorted({r["frame"] for r in rows}):
            step = STEP*FRAMES[frame]
            period = HOLD*step
            slot = now_ms()//period*period
            if not 1000<=now_ms()-slot<60000:
                continue
            for s in SYMBOLS:
                if slots.get((frame,s))==slot:
                    continue
                raw = get(c,"klines",symbol=s,interval=frame,endTime=slot-1,limit=40)
                if len(raw)!=40 or not contiguous([r[0] for r in raw],step,slot-step):
                    continue
                bars = []
                for r in raw:
                    candle(r[0],r[1:6],frame)
                    if r[6]!=r[0]+step-1 or not 0<=float(r[9])<=float(r[5]):
                        raise ValueError("Invalid bar")
                    bars.append([float(r[i]) for i in (1,2,3,4,5,9)])
                x = signals(pd.DataFrame(bars,columns=["open","high","low","close","volume","buy"])).tail(1)
                if x[FIELDS].isna().any().any():
                    continue
                for row in rows:
                    if row["frame"]==frame:
                        k = row["method"]
                        yes = x[k].iloc[0] if k in RULES else trained[frame][k].predict_proba(x[FIELDS])[0,1]>=.55
                        if yes:
                            slots[frame,s,k] = slot
                slots[frame,s] = slot
        info = get(c,"exchangeInfo",symbols=json.dumps(SYMBOLS,separators=(",",":")))
        return {r["symbol"] for r in info["symbols"] if r["status"]=="TRADING"
                and r["isSpotTradingAllowed"] and r["quoteAsset"]=="USDT"}


async def watch(state,rows):
    rows = [r for r in rows if approved(r)]
    if not rows:
        return
    trained = await asyncio.to_thread(models,rows)
    slots = {}
    streams = "/".join(s.lower()+"@ticker" for s in SYMBOLS)
    with closing(sqlite3.connect(ROOT/"paper.sqlite")) as db:
        journal(db)
        delay = 5
        while True:
            try:
                async with connect(WS+"?streams="+streams) as ws:
                    while True:
                        session = now_ms()
                        active = await asyncio.to_thread(prepare,rows,trained,slots)
                        state.live = None
                        while 0<=now_ms()-session<20000:
                            x = json.loads(await asyncio.wait_for(ws.recv(),10))["data"]
                            at = now_ms()
                            if x["s"] not in active or x["e"]!="24hrTicker" or x["E"]<session:
                                continue
                            sizes = [Decimal(x[k]) for k in ("b","B","a","A")]
                            if not all(p.is_finite() for p in sizes):
                                continue
                            q = Quote(x["s"],SOURCE,VENUE,"USDT",x["E"],at,x["L"],*sizes)
                            if eligible(q,q.symbol,at) and q.event_time<=at:
                                state.live = at
                                delay = 5
                                for row in rows:
                                    observe(db,row,q,at,session,slots.get((row["frame"],q.symbol,row["method"])))
            except Exception as e:
                state.live = None
                logging.exception("Forward feed unavailable")
                r = getattr(e,"response",None)
                if getattr(r,"status_code",0) in (401,403,418,429,451):
                    delay = max(3600,retry_delay(r.headers.get("Retry-After","")))
                await asyncio.sleep(delay)
                delay = min(delay*2,300)
