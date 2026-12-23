"""Virtual positions in a dedicated SQLite journal. No exchange order client."""
import asyncio
import json
import logging
import sqlite3
from contextlib import closing
from decimal import Decimal
import httpx
import pandas as pd
from websockets.asyncio.client import connect
from .catalog24 import get, WS, retry_delay
from .archive24 import parse
from .meta_history import now_ms
from .market_data.types import Quote
from .market_data.binance import SOURCE, VENUE
from .league import eligible
from .lab26 import ROOT, promoted, DEV, NEW, training, fit, panel, CUTS, DAY, P
from .ensemble26 import predict
from .barrier26 import features, FEATURES

DB = ROOT/"paper.sqlite"
UNIVERSE = set(DEV+NEW)


def journal(db):
    db.execute("""CREATE TABLE IF NOT EXISTS trades(
        method TEXT,s TEXT,slot INTEGER,entry INTEGER,ask REAL,amount REAL,qty REAL,
        stop REAL,target REAL,unit REAL,exit INTEGER,bid REAL,pnl REAL,
        PRIMARY KEY(method,s,slot))""")


def observe(db,allowed,q,at,session,active,signals):
    if (q.symbol not in active or q.symbol not in UNIVERSE or not eligible(q,q.symbol,at)
            or not 0<=at-session<30000 or not session<=q.event_time<=at or q.clock_offset_ms):
        return
    day = at//DAY*DAY
    bid,ask = float(q.bid),float(q.ask)
    info = signals.get(q.symbol)
    with db:
        for m in allowed:
            prev = db.execute("""SELECT slot,qty,amount,stop,target,unit FROM trades
                WHERE exit IS NULL AND method=? AND s=? ORDER BY slot DESC LIMIT 1""",(m,q.symbol)).fetchone()
            if prev:
                slot,qty,amount,stop,target,unit = prev
                if info and info["day"]==day and slot<day and q.event_time>=day:
                    stop = max(stop,info["high"]-P["trail"]*unit)
                    db.execute("UPDATE trades SET stop=? WHERE method=? AND s=? AND slot=?",
                               (stop,m,q.symbol,slot))
                if (bid<=stop or bid>=target or q.event_time>=slot+P["hold"]*DAY) and qty<=float(q.bid_size):
                    db.execute("UPDATE trades SET exit=?,bid=?,pnl=? WHERE method=? AND s=? AND slot=?",
                               (q.event_time,bid,bid*qty*.9985-amount,m,q.symbol,slot))
                continue
            if (not info or info["day"]!=day or m not in info["yes"] or day%(P["hold"]*DAY)
                    or at-day>180000 or q.event_time<info["ready"]):
                continue
            cash = 1000+db.execute("SELECT coalesce(sum(pnl),0) FROM trades WHERE method=? AND s=?",
                                  (m,q.symbol)).fetchone()[0]
            amount = cash*info["size"]
            qty = amount/(ask*1.0015)
            unit = ask*info["atr"]
            if 0<qty<=float(q.ask_size) and 0<amount<=cash and 0<P["stop"]*unit<ask:
                db.execute("INSERT OR IGNORE INTO trades VALUES(?,?,?,?,?,?,?,?,?,?,NULL,NULL,NULL)",
                           (m,q.symbol,day,q.event_time,ask,amount,qty,ask-P["stop"]*unit,ask+P["target"]*unit,unit))


def refresh(cache,trained):
    day = now_ms()//DAY*DAY
    with httpx.Client(timeout=10) as c:
        session = now_ms()
        if cache.get("catalog_day")!=day:
            info = get(c,"exchangeInfo")
            cache["symbols"] = sorted({r["symbol"] for r in info["symbols"]} & UNIVERSE)
            cache["catalog_day"] = day
        elif cache["symbols"]:
            info = get(c,"exchangeInfo",symbols=json.dumps(cache["symbols"],separators=(",",":")))
        else:
            return session,set()
        active = {x["symbol"] for x in info["symbols"] if x["symbol"] in UNIVERSE and
                  x["status"]=="TRADING" and x["isSpotTradingAllowed"] and x["quoteAsset"]=="USDT"}
        for s in sorted(active):
            if now_ms()-session>8000 or now_ms()//DAY*DAY!=day:
                break
            if cache.get(s,{}).get("day")==day:
                continue
            raw = get(c,"klines",symbol=s,interval="1d",endTime=day-1,limit=64)
            cache[s] = dict(day=day,yes=[],high=0)
            if len(raw)!=64:
                continue
            bars = [parse(r,day-64*DAY,day) for r in raw]
            if [r[0] for r in bars]!=list(range(day-64*DAY,day,DAY)):
                continue
            x = pd.DataFrame(bars,columns="t open high low close volume buy".split()).set_index("t")
            y = features(x).tail(1)
            cache[s]["high"] = bars[-1][2]
            if y[FEATURES].isna().any().any() or not y.liquid.iloc[0]:
                continue
            row = predict(y,trained).iloc[0]
            cache[s].update(yes=[m for m in P["methods"] if row[m]],atr=row.atr,
                            size=row["size"],ready=now_ms())
    return session,active


async def watch(state,result):
    allowed = promoted(result)
    if not allowed:
        return
    train,_ = await asyncio.to_thread(panel,DEV)
    trained = await asyncio.to_thread(fit,training(train,CUTS[-2]),result["device"]["selected"])
    cache = {}
    delay = 5
    streams = "/".join(s.lower()+"@ticker" for s in sorted(UNIVERSE))
    with closing(sqlite3.connect(DB)) as db:
        journal(db)
        while True:
            try:
                async with connect(WS+"?streams="+streams,max_queue=128) as ws:
                    while True:
                        session,active = await asyncio.to_thread(refresh,cache,trained)
                        while 0<=now_ms()-session<22000:
                            x = json.loads(await asyncio.wait_for(ws.recv(),10))["data"]
                            at = now_ms()
                            if x["s"] not in active or x["e"]!="24hrTicker" or x["E"]<session:
                                continue
                            sizes = [Decimal(x[k]) for k in ("b","B","a","A")]
                            if not all(p.is_finite() for p in sizes):
                                continue
                            q = Quote(x["s"],SOURCE,VENUE,"USDT",x["E"],at,x["L"],*sizes)
                            if eligible(q,q.symbol,at) and q.event_time<=at:
                                state.live,delay = at,5
                                observe(db,allowed,q,at,session,active,cache)
            except Exception as e:
                state.live = None
                logging.exception("Forward feed unavailable")
                r = getattr(e,"response",None)
                if getattr(r,"status_code",0) in (401,403,418,429,451):
                    delay = max(3600,retry_delay(r.headers.get("Retry-After","")))
                await asyncio.sleep(delay)
                delay = min(delay*2,300)
