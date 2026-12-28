"""Offline market filters. No interaction with the live journal or trading engine."""
from concurrent.futures import ProcessPoolExecutor
import json

import pandas as pd

from . import archive61, archive73, archive88
from .archive61 import SYMBOLS, verify_cutoff
from .meta_history import atomic, execution_lock
from .regime89 import FACTORS, factors, score, select, passed

ROOT = archive88.ROOT.parent/"phase89"
CHECK = ["2023-10-01","2024-04-01"]
PLAN = dict(version=1,prior=archive88.PLAN,check=CHECK,factors=FACTORS,
            entries="Phase87 cost and original Phase86 exits, no replacement slots.",
            timing="At creation. Hourly 24-return sample SD >=1%, volume >=1.5x previous "
                   "24h median, 24h return vs BTC, levels within 1 ATR support / >=1 ATR room.",
            selection="Single filter with greatest worst stressed improvement vs all across "
                      "three Phase88 windows. Minimum 10 closes and one skip each. "
                      "BTC reference diagnostic only. Ties in declared order.",
            gates="Earlier replication only, >=100 retained, normal and stress positive each half, "
                  "paired stressed bounds above cash and original, 20000 circular UTC entry "
                  "day blocks of 30 days, .05/(2 x candidate count). No promotion.")


def timestamp(d):
    return int(pd.Timestamp(d,tz="UTC").timestamp()*1000)


def history(symbol):
    months = pd.date_range("2023-07-01",CHECK[1],freq="MS",inclusive="left",tz="UTC")
    parts = []
    for m in months:
        path = (archive73.location(symbol,m) if m.year==2023 else
                archive61.location(f"{symbol}-1m-{m:%Y-%m}.zip"))
        parts.append(archive61.checked(path,m))
    return pd.concat(parts,verify_integrity=True)


def replicate(symbol):
    print("Replication",symbol,flush=True)
    frame = history(symbol)
    btc = frame if symbol=="BTCUSDT" else history("BTCUSDT")
    return archive88.collect(frame,btc,*map(timestamp,CHECK))


def evaluate(panels,frames,choice=None):
    rows = []
    pending = 0
    start,end = panels["BTCUSDT"]["start"],panels["BTCUSDT"]["end"]
    for s in SYMBOLS:
        panel = panels[s]
        if (panel["start"],panel["end"])!=(start,end):
            raise ValueError("Inconsistent dates")
        for e in panel["entries"]:
            if e["status"]=="pending":
                pending += 1
                continue
            if e["status"]!="closed" or not start<=e["plan"]["created"]<e["at"]<end:
                raise ValueError("Invalid archived entry")
            labels = factors(frames[s],frames["BTCUSDT"],s,e["plan"])
            tags = [f"{k}/{v}" for k,v in labels.items()]
            rows.append(dict(**e["result"],symbol=s,at=e["at"],tags=tags))
    keys = [choice] if choice else [f"{k}/{v}" for k,vs in FACTORS.items() for v in vs]
    scores = {k:score(rows,k,start,end,choice is not None and k==choice) for k in ["all",*keys]}
    assets = {s:{k:score([r for r in rows if r["symbol"]==s],k,start,end)
                 for k in scores} for s in SYMBOLS}
    return dict(start=start,end=end,pending=pending,scores=scores,assets=assets)


def develop():
    frames = {s:archive61.load(s) for s in SYMBOLS}
    periods = {k:evaluate({s:archive88.read(s,k) for s in SYMBOLS},frames) for k in archive88.DATES}
    return dict(plan=PLAN,periods=periods,choice=select(periods))


def run():
    verify_cutoff()
    ROOT.mkdir(exist_ok=True,parents=True)
    with execution_lock(ROOT/"study"):
        protocol = ROOT/"protocol.json"
        if not protocol.exists():
            atomic(protocol,PLAN)
        if json.loads(protocol.read_text(encoding="utf8"))!=PLAN:
            raise ValueError("Protocol changed")
        lock = ROOT/"selection.json"
        if not lock.exists():
            atomic(lock,develop())
        dev = json.loads(lock.read_text(encoding="utf8"))
        if dev["plan"]!=PLAN or dev["choice"]!=select(dev["periods"]):
            raise ValueError("Selection mismatch")
        path = ROOT/"report.json"
        if not path.exists():
            print("Locked",dev["choice"],flush=True)
            with ProcessPoolExecutor(max_workers=3) as pool:
                panels = dict(zip(SYMBOLS,pool.map(replicate,SYMBOLS),strict=True))
            frames = {s:history(s) for s in SYMBOLS}
            check = evaluate(panels,frames,dev["choice"])
            atomic(path,dict(**dev,check=check,passed=passed(check["scores"][dev["choice"]])))
        data = json.loads(path.read_text(encoding="utf8"))
        if any(data[k]!=v for k,v in dev.items()) or data["passed"]!=passed(data["check"]["scores"][dev["choice"]]):
            raise ValueError("Invalid report")
        public = ROOT.parents[1]/"web"/"public"
        public.mkdir(exist_ok=True,parents=True)
        atomic(public/"study89.json",data)
        return data


if __name__=="__main__":
    data = run()
    print(data["choice"],data["passed"])
    for k,p in dict(**data["periods"],check=data["check"]).items():
        print(k,p["pending"],[(r,p["scores"][r]["n"],p["scores"][r]["net"],
                                p["scores"][r]["stress"]) for r in ("all",data["choice"])])
