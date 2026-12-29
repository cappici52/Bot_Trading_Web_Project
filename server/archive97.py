"""Rebuild historical Phase 89 candidates on complete, disjoint UTC quarters only."""
from concurrent.futures import ProcessPoolExecutor
import hashlib
import json

import pandas as pd

from . import archive61, archive73, archive88, phase96
from .edge_history import LIMIT, verify_cutoff
from .meta_history import atomic, execution_lock
from .planner35 import DAY, MINUTE

ROOT = phase96.ROOT.parent/"phase97"
STARTS = ("2022-04-01","2022-07-01","2022-10-01","2023-10-01","2024-01-01")
PLAN = dict(version=1,prior=phase96.PLAN,inputs=archive88.PLAN,starts=list(STARTS),
            period="Three full UTC months, 80 continuous prior days for warm-up, independent resets.",
            attribution="Daily returns grouped by prior 30 complete BTC days: >=10%, <=-10%, else sideways.",
            exclusions="Earlier quarters since Jan 2021 excluded for missing minutes or warm-up. "
                       "2024-04 onward excluded. No untouched holdout claim. No tuning or promotion.")


def bounds(key):
    if key not in STARTS:
        raise ValueError("Unregistered quarter")
    first = pd.Timestamp(key,tz="UTC")
    start,end = [int(x.timestamp()*1000) for x in (first,first+pd.DateOffset(months=3))]
    if end>min(LIMIT,int(pd.Timestamp("2024-04-01",tz="UTC").timestamp()*1000)):
        raise ValueError("Overlapping or protected quarter")
    return start,end


def files(symbol,key):
    start,end = bounds(key)
    if symbol not in archive61.SYMBOLS:
        raise ValueError("Unknown symbol")
    first = pd.Timestamp(start-80*DAY,unit="ms",tz="UTC").replace(day=1)
    for m in pd.date_range(first,pd.Timestamp(end,unit="ms",tz="UTC"),freq="MS",inclusive="left"):
        path = archive73.location(symbol,m) if m.year<2024 else archive61.location(f"{symbol}-1m-{m:%Y-%m}.zip")
        yield m,path


def history(symbol,key):
    start,end = bounds(key)
    frame = pd.concat([archive61.checked(p,m) for m,p in files(symbol,key)],verify_integrity=True)
    return archive88.window(frame,start,end)


def signature(symbol,key):
    digest = hashlib.sha256(json.dumps(PLAN,sort_keys=True).encode())
    for s in (symbol,phase96.prior.BTC):
        for _,path in files(s,key):
            digest.update(path.with_suffix(".sha256").read_bytes())
    return digest.hexdigest()


def location(symbol,key):
    return ROOT/f"{symbol}-{key}.json"


def read(symbol,key):
    item = json.loads(location(symbol,key).read_bytes())
    if item["symbol"]!=symbol or item["key"]!=key or item["signature"]!=signature(symbol,key):
        raise ValueError("Stale archived candidates")
    return item["panel"]


def prepare(job):
    symbol,key = job
    path = location(symbol,key)
    if path.exists():
        read(symbol,key)
        return
    print("Collect",symbol,key,flush=True)
    panel = archive88.collect(history(symbol,key),history(phase96.prior.BTC,key),*bounds(key))
    atomic(path,dict(symbol=symbol,key=key,signature=signature(symbol,key),panel=panel))
    print("Ready",symbol,key,len(panel["entries"]),flush=True)


def register():
    verify_cutoff()
    ROOT.mkdir(exist_ok=True,parents=True)
    path = ROOT/"protocol.json"
    if not path.exists():
        atomic(path,PLAN)
    if json.loads(path.read_bytes())!=PLAN:
        raise ValueError("Phase 97 protocol mismatch")


if __name__=="__main__":
    ROOT.mkdir(exist_ok=True,parents=True)
    with execution_lock(ROOT/"inputs"):
        register()
        # BTC is the relative-strength benchmark and can never be stronger than itself.
        jobs = [(s,k) for k in STARTS for s in archive61.SYMBOLS if s!=phase96.prior.BTC]
        with ProcessPoolExecutor(max_workers=2) as pool:
            list(pool.map(prepare,jobs))
