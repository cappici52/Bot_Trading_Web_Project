"""Phase 46 historical replay and independent prospective observation ledger."""
import asyncio
from contextlib import closing
import hashlib
import io
import json
import logging
import math
from pathlib import Path
import sqlite3
import zipfile

import pandas as pd

from . import rules46
from .contract38 import END, TEST, load
from .edge_history import ROOT as HISTORY, PRIOR, verify_cutoff, open_readonly
from .impact34 import MARKET
from .meta_history import atomic, now_ms
from .rules46 import DAY, HOUR, DAYS, PROTOCOL, trial, summary, supported

ROOT = HISTORY.parent/"phase46"
DB = ROOT/"observations.sqlite"
FILE = ROOT/"replay.json"
MINUTE = 60000
RULES = dict(PROTOCOL, code=hashlib.sha256(Path(rules46.__file__).read_text(encoding="utf8").encode()).hexdigest())


def historical_flow(symbol="BTCUSDT"):
    # Match live pressure in quote currency (USDT), not base asset volume.
    files = json.loads((HISTORY/"archive.json").read_text())["files"]
    result = {}
    for name, digest, *_ in files:
        if not name.startswith(symbol+"-"):
            continue
        _, interval, year, month = name[:-4].split("-")
        step = {"1m":1,"5m":5,"15m":15,"1h":60}[interval]*MINUTE
        path = HISTORY/"archive"/name
        raw = (path if path.exists() else PRIOR/"archive"/name).read_bytes()
        if hashlib.sha256(raw).hexdigest() != digest:
            raise ValueError("Invalid checksum")
        with zipfile.ZipFile(io.BytesIO(raw)) as z, z.open(name[:-4]+".csv") as f:
            frame = pd.read_csv(f,header=None,usecols=[0,7,10])
        scale = 1000 if int(year)>=2025 else 1
        stamp = frame[0]//scale
        frame = frame.loc[stamp%DAY//HOUR==10]
        for h, group in frame.groupby(stamp.loc[frame.index]//HOUR*HOUR):
            if (h in result or list(group[0]) != list(range(h*scale,(h+HOUR)*scale,step*scale))
                    or not group[10].between(0,group[7]).all() or not 0 < group[7].sum() < math.inf):
                continue
            result[int(h)] = float((2*group[10]-group[7]).sum())
    return result


def replay():
    verify_cutoff()
    bars = {int(t):(float(o),float(c)) for t,o,c in load("BTCUSDT")[["open","close"]].itertuples(name=None)}
    flow = historical_flow()
    split = int(pd.Timestamp("2024-07-01",tz="UTC").timestamp()*1000)
    result = dict(rules=RULES)
    for key,a,b in [("early",TEST,split),("late",split,END)]:
        times = range(a+12*HOUR,b-DAY,DAY)
        result[key] = summary([trial(bars,flow,t) for t in times])
    ROOT.mkdir(exist_ok=True,parents=True)
    atomic(FILE,result)
    return result


def observed(source, first, stop, at):
    params = (first-170*HOUR,stop+DAY)
    bars = {t:(o,c) for t,o,c in source.execute("""
        SELECT time,open,close FROM market_candles WHERE symbol='BTCUSDT'
        AND timeframe='1h' AND source='Binance' AND venue='Binance Spot' AND currency='USDT'
        AND closed=1 AND time BETWEEN ? AND ? AND received_at<=?""",(*params,at))}
    flow = {}
    for h,count,delta in source.execute("""
        SELECT p.minute- p.minute%3600000, count(*),sum(p.buy-p.sell)
        FROM pressure p JOIN market_candles c ON c.time=p.minute AND c.symbol=p.symbol
        WHERE p.symbol='BTCUSDT' AND c.timeframe='1m' AND c.closed=1 AND c.source='Binance'
        AND c.currency='USDT' AND c.venue='Binance Spot' AND c.received_at<=?
        AND c.received_at-p.minute BETWEEN 57000 AND 65000
        AND p.minute BETWEEN ? AND ? AND p.minute%60000=0
        AND p.buy>=0 AND p.sell>=0 AND p.buy+p.sell>0 GROUP BY 1""",(at,*params)):
        if count==60 and math.isfinite(delta):
            flow[h] = delta
    return bars, flow


def update(at, path=DB, market=MARKET):
    path.parent.mkdir(exist_ok=True,parents=True)
    with closing(sqlite3.connect(path)) as db, db:
        db.executescript("""
            CREATE TABLE IF NOT EXISTS protocol(id INTEGER PRIMARY KEY,start INTEGER,rules TEXT,final TEXT);
            CREATE TABLE IF NOT EXISTS observations(t INTEGER PRIMARY KEY,body TEXT);
        """)
        first = (at//DAY+1)*DAY+12*HOUR
        db.execute("INSERT OR IGNORE INTO protocol VALUES(1,?,?,NULL)",(first,json.dumps(RULES)))
        start,raw,final = db.execute("SELECT start,rules,final FROM protocol WHERE id=1").fetchone()
        if json.loads(raw) != RULES:
            raise ValueError("Phase 46 rules changed")
        # Exit hour must itself have closed. Allow one more day to collect late receipts.
        end = start+DAYS*DAY+HOUR+DAY
        times = range(start,start+DAYS*DAY,DAY)
        mature = [t for t in times if t+DAY+HOUR<=at]
        seen = dict(db.execute("SELECT t,body FROM observations"))
        missing = [t for t in mature if t not in seen]
        available = True
        if not final:
            try:
                with closing(open_readonly(market)) as source:
                    source.execute("SELECT minute FROM pressure LIMIT 1")
                    source.execute("SELECT time FROM market_candles LIMIT 1")
                    if missing:
                        bars, flow = observed(source,missing[0],missing[-1],at)
            except sqlite3.Error:
                available = False
            if available:
                for t in missing:
                    row = trial(bars,flow,t)
                    if row is not None:
                        seen[t] = json.dumps(row,allow_nan=False)
                        db.execute("INSERT INTO observations VALUES(?,?)",(t,seen[t]))
            if at>=end and available:
                result = summary([json.loads(seen[t]) if t in seen else None for t in times])
                result["supported"] = supported(result)
                final = json.dumps(result,allow_nan=False)
                db.execute("UPDATE protocol SET final=? WHERE id=1",(final,))
        return dict(at=at,start=start,end=end,available=available,n=len(seen),due=len(mature),
                    days=DAYS,final=json.loads(final) if final else None)


def report(current):
    try:
        history = json.loads(FILE.read_text())
        if history["rules"] != RULES:
            history = None
    except (OSError,ValueError,KeyError,TypeError):
        history = None
    return dict(history=history,forward=current)


async def monitor46(state):
    while True:
        try:
            state.phase46 = await asyncio.to_thread(update,now_ms())
        except Exception:
            logging.exception("Phase 46 unavailable")
            state.phase46 = None
        await asyncio.sleep(900)


if __name__=="__main__":
    for key,r in replay().items():
        if key!="rules":
            print(key,json.dumps(r))
