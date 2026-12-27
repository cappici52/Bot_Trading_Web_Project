"""Read-only diagnosis of Phase 35 plans. Historical candles never enter execution."""
import argparse
import asyncio
import logging
import json
import math
import sqlite3
from collections import Counter
from contextlib import closing

import httpx

from .engine import now_ms
from .gap_recovery import Archive
from .market_data.binance import SOURCE, VENUE, SYMBOLS
from .planner35 import DAY, HOUR, MINUTE, FEE, SLIP
from .replay35 import ROOT as LIVE, open_readonly, atomic, execution_lock
from .rules31 import exit_price

ROOT = LIVE.parent/"phase69"
FILE = ROOT/"report.json"
CACHE = ROOT/"history.sqlite"
DURATIONS = {"day": 3*HOUR, "swing": 7*DAY, "position": 30*DAY}


def snapshot():
    with closing(open_readonly(LIVE/"research.sqlite")) as db:
        db.execute("BEGIN")
        at = now_ms()
        rows = [dict(id=i, symbol=s, state=k, plan=json.loads(p), progress=json.loads(x))
                for i,s,k,p,x in db.execute("SELECT id,symbol,state,plan,progress FROM plans35 ORDER BY id")]
        if not rows:
            return at, rows, {}
        start = min(r["plan"]["created"] for r in rows)
        bars = {s:{} for s in SYMBOLS}
        for s,t,o,h,l,c in db.execute("""SELECT symbol,time,open,high,low,close FROM market_candles
                WHERE source=? AND venue=? AND currency='USDT' AND timeframe='1m' AND closed=1
                AND time>=? AND time+?<=?""", (SOURCE, VENUE, start, MINUTE, at)):
            if s in bars:
                bars[s][t] = (o,h,l,c)
    for path in (LIVE.parent/"phase15.recovery.sqlite3", CACHE):
        if path.is_file():
            with closing(open_readonly(path)) as db:
                for s,t,o,h,l,c in db.execute("""SELECT symbol,t,o,h,l,c FROM bars
                        WHERE step=? AND t>=? AND t+?<=?""", (MINUTE,start,MINUTE,at)):
                    if s in bars:
                        bars[s].setdefault(t,(o,h,l,c))
    return at, rows, bars


def recover(at, rows, bars):
    if not rows:
        return
    start = (min(r["plan"]["created"] for r in rows)//MINUTE+1)*MINUTE
    with closing(sqlite3.connect(CACHE)) as db, httpx.Client(timeout=10) as client:
        archive = Archive(db,client,at)
        for s,path in bars.items():
            if not path:
                continue
            end = min(at//MINUTE*MINUTE,max(path)+MINUTE)
            t = start
            while t<end and archive.remaining:
                if t in path:
                    t += MINUTE
                    continue
                first = t
                while t<min(end,first+1000*MINUTE) and t not in path:
                    t += MINUTE
                for stamp,o,h,l,c in archive.read(s,MINUTE,first,t):
                    path[stamp] = (o,h,l,c)


def replay(plan, bars, at):
    """Zone-open proxy without live confirmation. Stop first, trail from next minute."""
    t = (plan["created"]//MINUTE+1)*MINUTE
    stop, targets = plan["stop"], plan["targets"]
    end = plan["expires"]
    entry = {}
    while t < end:
        if t+MINUTE > at:
            return dict(**entry, outcome="pending")
        bar = bars.get(t)
        if not bar or not all(math.isfinite(v) for v in bar):
            return dict(**entry, outcome="gap")
        o,h,l,c = bar
        if not 0 < l <= min(o,c) <= max(o,c) <= h:
            return dict(**entry, outcome="gap")
        if not entry:
            if plan["zone"][0] <= o <= plan["entry"]:
                entry = dict(entered=t, buy=o*(1+SLIP))
                end = t+DURATIONS[plan["style"]]
                if plan["style"]=="day":
                    end = min(end,((t+7*HOUR)//DAY+1)*DAY-7*HOUR)
            elif l<=stop or h>=targets[1]:
                return dict(outcome="cancel")
        if entry:
            sale = exit_price(dict(stop=stop,target=targets[2]),o,h,l,c,t+MINUTE,end)
            if sale:
                sell = sale[0]*(1-SLIP)
                pnl = plan["units"]*(sell*(1-FEE)-entry["buy"]*(1+FEE))
                return dict(**entry, outcome="closed", exited=t+MINUTE, sell=sell, pnl=pnl,
                            reason=sale[1])
            if h>=targets[0]:
                stop = max(stop,h-plan["trail"])
        t += MINUTE
    return dict(outcome="expired" if at>=end else "pending")


def distinct(items):
    """First simulated entry per symbol wins. Never infer an exit through missing data."""
    busy = {}
    for x in sorted((x for x in items if "entered" in x),key=lambda x:(x["entered"],x["id"])):
        if x["entered"] >= busy.get(x["symbol"],0):
            busy[x["symbol"]] = x.get("exited",math.inf)
            yield x


def metrics(items):
    closed = [x["pnl"] for x in items if x["outcome"]=="closed"]
    return dict(total=len(items), entered=sum("entered" in x for x in items),
                closed=len(closed), wins=sum(v>0 for v in closed), losses=sum(v<0 for v in closed),
                mean=sum(closed)/len(closed) if closed else None,
                positive=sum(v for v in closed if v>0), negative=sum(v for v in closed if v<0),
                gaps=sum(x["outcome"]=="gap" for x in items),
                pending=sum(x["outcome"]=="pending" for x in items))


def summary(items):
    return dict(**metrics(items),distinct=metrics(list(distinct(items))))


def analyze(at, rows, bars):
    states, causes = Counter(), Counter()
    results = []
    entered = 0
    for r in rows:
        p, x = r["plan"], r["progress"]
        states[r["state"]] += 1
        entered += int("entry" in x)
        if r["state"]=="INTERRUPTED":
            causes[x.get("cause","unknown")] += 1
        result = replay(p,bars.get(r["symbol"],{}),at)
        results.append(dict(id=r["id"],symbol=r["symbol"],created=p["created"],state=r["state"],
                            blocks=p["blocks"],rr=p["rr"],spread=p["spread"],**result))
    held = [x for x in results if x["state"]=="HOLD"]
    kept = {x["id"] for x in distinct(held)}
    for item in held:
        item["kept"] = item["id"] in kept
    groups = {}
    for name in sorted({k for x in held for k in x["blocks"]}):
        subset = [x for x in held if name in x["blocks"]]
        groups[name] = dict(all=summary(subset),only=summary([x for x in subset if len(x["blocks"])==1]))
    return dict(at=at,total=len(rows),states=dict(states),causes=dict(causes),entered=entered,
                lowRR=sum(x["rr"]<1.25 for x in held),wide=sum(x["spread"]>5 for x in held),
                held=summary(held),groups=groups,results=results)


def run(fill=False):
    ROOT.mkdir(exist_ok=True,parents=True)
    with execution_lock(ROOT/"audit"):
        at, rows, bars = snapshot()
        if fill:
            recover(at,rows,bars)
        report = analyze(at,rows,bars)
        atomic(FILE,report)
        return report


async def monitor():
    while True:
        try:
            await asyncio.to_thread(run)
        except Exception:
            logging.exception("Phase 69 audit unavailable")
        await asyncio.sleep(900)


if __name__=="__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--recover",action="store_true")
    report = run(parser.parse_args().recover)
    public = ROOT.parents[1]/"web"/"public"
    public.mkdir(exist_ok=True,parents=True)
    atomic(public/"audit69.json",report)
    print({k:v for k,v in report.items() if k!="results"})
