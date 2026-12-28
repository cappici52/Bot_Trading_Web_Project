"""Frozen historical diagnostics plus a separate read-only forward journal snapshot."""
import json
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from contextlib import closing

from .archive61 import SYMBOLS, verify_cutoff
from .meta_history import atomic, now_ms
from .replay35 import ROOT as LIVE, open_readonly, execution_lock
from .replay86 import run_symbol, WINDOWS

ROOT = LIVE.parent/"phase86"
PLAN = dict(version=1,windows=WINDOWS,symbols=list(SYMBOLS),capital=10000,
            method="Closed 5m anchor, price-only necessary gates, minute open zone after one minute, "
                   "one active plan per asset, stop first, trail next minute, time at last close. "
                   "No live depth, spread, news or quote confirmation. Never promote.")


def journal(db):
    counts,blocks,causes = Counter(),Counter(),Counter()
    entered = wins = 0
    net = 0.
    for state,plan,progress in db.execute("SELECT state,plan,progress FROM plans35"):
        p,x = json.loads(plan),json.loads(progress)
        counts[state] += 1
        entered += int("entry" in x)
        if state=="HOLD":
            blocks.update(p["blocks"])
        if state=="INTERRUPTED":
            causes[x.get("cause","unknown")] += 1
        if state=="CLOSED":
            net += x["pnl"]
            wins += int(x["pnl"]>0)
    return dict(counts=dict(counts),blocks=dict(blocks),causes=dict(causes),
                entered=entered,wins=wins,net=net,total=sum(counts.values()))


def run():
    verify_cutoff()
    ROOT.mkdir(exist_ok=True,parents=True)
    with execution_lock(ROOT/"study"):
        path = ROOT/"historical.json"
        if not path.exists():
            atomic(ROOT/"protocol.json",PLAN)
            with ProcessPoolExecutor(max_workers=3) as pool:
                panels = dict(zip(SYMBOLS,pool.map(run_symbol,SYMBOLS),strict=True))
            atomic(path,dict(plan=PLAN,panels=panels))
        data = json.loads(path.read_text(encoding="utf8"))
        if data["plan"]!=PLAN or set(data["panels"])!=set(SYMBOLS):
            raise ValueError("Phase 86 report mismatch")
        data.update(at=now_ms(),journal=None)
        if (LIVE/"research.sqlite").is_file():
            with closing(open_readonly(LIVE/"research.sqlite")) as db:
                data["journal"] = journal(db)
        public = ROOT.parents[1]/"web"/"public"
        public.mkdir(exist_ok=True,parents=True)
        atomic(public/"study86.json",data)
        return data


if __name__=="__main__":
    data = run()
    print(data["journal"])
    for s,periods in data["panels"].items():
        for k,p in periods.items():
            print(s,k,p["counts"],p["results"]["all"])
