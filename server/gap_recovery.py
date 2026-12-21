"""Read-only Phase 15 diagnostics. History never enters the execution database."""
import asyncio
import json
import logging
import os
import sqlite3
import time
from contextlib import closing
from pathlib import Path

import httpx
import pandas as pd

from .allocation_forward import DAY, HOUR, MINUTE, PROTOCOL, WEIGHTS, daily_trend
from .engine import now_ms
from .market_data.binance import REST, SYMBOLS, RecoveryRequired, candle, retry_delay
from .strategy_forward import open_readonly


def snapshot(path, now):
    study = path.parent / (path.name + ".phase15") / "study.sqlite3"
    with closing(open_readonly(study)) as db:
        db.execute("BEGIN")
        raw, start, completed = db.execute("SELECT config,started,completed FROM protocol").fetchone()
        if not start or json.loads(raw) != PROTOCOL:
            return None
        end = (completed // MINUTE + 1 if completed else now // MINUTE)
        first = start // MINUTE
        marks = [r[0] for r in db.execute(
            "SELECT minute FROM marks WHERE minute>=? AND minute<? ORDER BY minute",(first,end))]
        decisions = {d:(at,json.loads(data)["active"]) for d,at,data in db.execute(
            "SELECT day,at,evidence FROM decisions ORDER BY day")}
    # Only finished minutes. A trailing interruption stays pending until quotes resume.
    gaps = [(a+1,b) for a,b in zip([first-1]+marks,marks) if b>a+1]
    missing = max(0,end-first-len(marks))
    summary = dict(started=start, at=now, total=max(0,end-first), missing=missing,
                   pending=missing-sum(b-a for a,b in gaps), recovered=0, gaps=[], signals=[])
    return summary, gaps, decisions


class Archive:
    def __init__(self, db, client, now):
        self.db, self.client, self.now = db, client, now
        db.executescript("""
            CREATE TABLE IF NOT EXISTS bars(symbol TEXT, step INTEGER, t INTEGER,
                o REAL,h REAL,l REAL,c REAL,v REAL, PRIMARY KEY(symbol,step,t));
            CREATE TABLE IF NOT EXISTS cooldown(id INTEGER PRIMARY KEY, until_ms INTEGER);
        """)
        self.remaining = 12
        self.venue = None
        if db.execute("SELECT 1 FROM cooldown WHERE until_ms>?",(now,)).fetchone():
            self.remaining = 0

    def request(self, route, **params):
        response = self.client.get(f"{REST}/{route}",params=params)
        response.raise_for_status()
        return response.json()

    def fetch(self, symbol, step, start, end):
        try:
            if self.venue is None:
                self.venue = int(self.request("time")["serverTime"])
            if end > min(self.venue,self.now):
                raise ValueError("Unclosed interval")
            time.sleep(.3)
            self.remaining -= 1
            interval = "1m" if step == MINUTE else "1d"
            rows = self.request("klines",symbol=symbol,interval=interval,startTime=start,
                                endTime=end-1,limit=(end-start)//step)
            if len(rows) != (end-start)//step:
                raise ValueError("Incomplete page")
            bars = []
            for t,row in zip(range(start,end,step),rows):
                if row[0] != t or row[6] != t+step-1:
                    raise ValueError("Unexpected interval")
                bar = candle(t,row[1:6],interval)
                bars.append((symbol,step,t,bar.open,bar.high,bar.low,bar.close,bar.volume))
            with self.db:
                self.db.executemany("INSERT OR IGNORE INTO bars VALUES(?,?,?,?,?,?,?,?)",bars)
        except (httpx.HTTPError,RecoveryRequired,ValueError,TypeError,KeyError,IndexError,OverflowError) as exc:
            delay = 120
            if isinstance(exc,httpx.HTTPStatusError):
                delay = max(delay,retry_delay(exc.response.headers.get("Retry-After","")))
                if exc.response.status_code in (403,418,451):
                    delay = max(delay,86400)
            with self.db:
                self.db.execute("INSERT OR REPLACE INTO cooldown VALUES(1,?)",(now_ms()+delay*1000,))
            self.remaining = 0
            logging.warning("Gap history unavailable (%s)",type(exc).__name__)

    def read(self, symbol, step, start, end):
        def cached():
            return self.db.execute("SELECT t,o,h,l,c FROM bars WHERE symbol=? AND step=? "
                                   "AND t>=? AND t<? ORDER BY t",(symbol,step,start,end)).fetchall()
        rows = cached()
        if len(rows) < (end-start)//step and self.remaining:
            have = {r[0] for r in rows}
            for t in range(start,end,step):
                if not self.remaining:
                    break
                if t not in have:
                    until = min(t+1000*step,end)
                    self.fetch(symbol,step,t,until)
                    have.update(range(t,until,step))
            rows = cached()
        return rows


def analyze(report, gaps, decisions, archive):
    for a,b in gaps:
        moves = {}
        times = None
        for symbol in SYMBOLS:
            rows = archive.read(symbol,MINUTE,a*MINUTE,b*MINUTE)
            available = {r[0] for r in rows}
            times = available if times is None else times & available
            if len(rows)==b-a:
                opening = rows[0][1]
                moves[symbol] = [100*(v/opening-1) for v in
                                 (min(r[3] for r in rows),max(r[2] for r in rows),rows[-1][4])]
        report["recovered"] += len(times)
        report["gaps"].append(dict(start=a*MINUTE,end=b*MINUTE,moves=moves))
        # 01:00 UTC inside a gap. A late real decision is distinct from a skipped day.
        slot = ((a*MINUTE-HOUR+DAY-1)//DAY)*DAY+HOUR
        while slot < b*MINUTE:
            day = slot-HOUR
            prior = max((d for d in decisions if d<day),default=None)
            previous = decisions[prior][1] if prior is not None else None
            rows = archive.read("BTCUSDT",DAY,day-120*DAY,day)
            target = None
            if len(rows)==120:
                states = daily_trend(pd.Series([r[4] for r in rows]))[2]
                target = WEIGHTS[states[-1]]
            report["signals"].append(dict(at=slot,previous=previous,target=target,
                                          actual=decisions.get(day,(None,))[0]))
            slot += DAY
    return report


def refresh(path, mirror=None):
    state = snapshot(path,now_ms())
    if not state:
        return
    with closing(sqlite3.connect(path.with_suffix(".recovery.sqlite3"))) as db, httpx.Client(timeout=10) as client:
        report = analyze(*state,Archive(db,client,state[0]["at"]))
    for output in (path.with_suffix(".recovery.json"),mirror):
        if output:
            output.parent.mkdir(exist_ok=True)
            temp = output.with_name(output.name+f".{os.getpid()}.tmp")
            temp.write_text(json.dumps(report,allow_nan=False),encoding="utf8")
            temp.replace(output)


async def monitor(path, mirror=None):
    while True:
        if mirror:
            # Bridge only until the running pre-upgrade server exits.
            async with httpx.AsyncClient(trust_env=False) as client:
                status = (await client.get("http://127.0.0.1:8778/api/health")).json()
                if not status.get("paper_only") or "gap-recovery" in status["workers"]:
                    return
        try:
            await asyncio.to_thread(refresh,path,mirror)
        except (OSError,sqlite3.Error,ValueError,TypeError,KeyError,ArithmeticError):
            logging.exception("Gap review unavailable")
        await asyncio.sleep(60)


if __name__=="__main__":
    root = Path(__file__).resolve().parents[1]
    asyncio.run(monitor(root/"data"/"phase15.sqlite3",root/"web"/"dist"/"api"/"gap-recovery"))
