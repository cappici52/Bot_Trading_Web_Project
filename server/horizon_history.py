"""Binance closed candles for indicators and offline research only."""
import math
import sqlite3
import time
from contextlib import closing

import httpx
import pandas as pd

from .engine import now_ms
from .horizons import ROOT, STYLES, SYMBOLS
from .market_data.binance import REST, retry_delay

COUNT = 6000


def widths(style):
    # Include the purged tail and retain at least 19 disjoint time samples.
    target = 20*(style.bars+1)
    return max(800,target), max(1000,target)


def sample_count(style):
    return 4200+sum(widths(style))


def archive(root):
    root.mkdir(parents=True, exist_ok=True)
    db = sqlite3.connect(root/"history.sqlite3",timeout=10)
    db.execute("PRAGMA journal_mode=WAL")
    db.executescript("""
        CREATE TABLE IF NOT EXISTS bars(symbol TEXT,interval TEXT,t INTEGER,o REAL,h REAL,l REAL,c REAL,v REAL,
            PRIMARY KEY(symbol,interval,t));
        CREATE TABLE IF NOT EXISTS limits(id INTEGER PRIMARY KEY,until_ms INTEGER);
    """)
    return db


def validate(rows, start, end, step):
    if len(rows)!=(end-start)//step:
        raise ValueError("Incomplete history")
    values = []
    for t,row in zip(range(start,end,step),rows):
        if len(row)<7 or row[0]!=t or row[6]!=t+step-1:
            raise ValueError("Invalid interval")
        o,h,l,c,v = map(float,row[1:6])
        if not (all(map(math.isfinite,(o,h,l,c,v))) and 0<l<=min(o,c)<=max(o,c)<=h and v>=0):
            raise ValueError("Invalid candle")
        values.append((t,o,h,l,c,v))
    return values


def request(db, client, path, **params):
    if db.execute("SELECT 1 FROM limits WHERE until_ms>?",(now_ms(),)).fetchone():
        raise ValueError("Provider cooldown")
    time.sleep(.4)
    response = client.get(f"{REST}/{path}",params=params)
    if response.is_error:
        delay = max(60,retry_delay(response.headers.get("Retry-After","")))
        if response.status_code in (403,451,418):
            delay = max(delay,86400)
        with db:
            db.execute("INSERT OR REPLACE INTO limits VALUES(1,?)",(now_ms()+1000*delay,))
    response.raise_for_status()
    return response.json()


def sync(db, client, style, end, count=COUNT):
    step = style.step
    if end % step or end>now_ms():
        raise ValueError("Unclosed interval")
    for symbol in SYMBOLS:
        start = end-count*step
        have = {t for t, in db.execute("SELECT t FROM bars WHERE symbol=? AND interval=? AND t>=? AND t<?",
                                       (symbol,style.interval,start,end))}
        for t in range(start,end,step):
            if t in have:
                continue
            until = min(end,t+1000*step)
            rows = request(db,client,"klines",symbol=symbol,interval=style.interval,
                           startTime=t,endTime=until-1,limit=(until-t)//step)
            values = validate(rows,t,until,step)
            with db:
                db.executemany("INSERT OR IGNORE INTO bars VALUES(?,?,?,?,?,?,?,?)",
                               [(symbol,style.interval,*v) for v in values])
            have.update(range(t,until,step))


def frame(db, symbol, style, end, count=COUNT):
    rows = db.execute("SELECT t,o,h,l,c,v FROM bars WHERE symbol=? AND interval=? AND t>=? AND t<? ORDER BY t",
                      (symbol,style.interval,end-count*style.step,end)).fetchall()
    if [r[0] for r in rows]!=list(range(end-count*style.step,end,style.step)):
        raise ValueError("Missing history")
    return pd.DataFrame(rows,columns=["t","open","high","low","close","volume"]).set_index("t")


def download(root=ROOT):
    with closing(archive(root)) as db, httpx.Client(timeout=15) as client:
        at = min(now_ms(),int(request(db,client,"time")["serverTime"]))
        for role,style in STYLES.items():
            if role!="F":
                sync(db,client,style,at//style.step*style.step,sample_count(style))
                print(role,style.interval,sample_count(style),"per asset",flush=True)


if __name__=="__main__":
    download()
