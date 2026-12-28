"""One development selection followed by one fixed chronological comparison."""
import json
import numpy as np
import pandas as pd

from . import archive61
from .entries70 import BASE, GRID, CAPITAL, DAY, opportunities, plan, score
from .runtime import execution_lock
from .meta_history import atomic

ROOT = archive61.ROOT.parent/"phase70"
FILE = ROOT/"results.json"
DATES = ("2024-01-02","2025-01-01","2025-08-01")
START, SPLIT, END = (int(pd.Timestamp(d,tz="UTC").timestamp()*1000) for d in DATES)
PLAN = dict(version=1, dates=list(DATES), symbols=list(archive61.SYMBOLS), grid=list(GRID),
            capital=CAPITAL, baseline="Phase35 range anchor, TP2 gate and TP3 trailing, price only",
            entries="min(close, support+.5ATR) or close-.5ATR above support, down .15ATR zone",
            exits="1.5ATR or support-.25ATR stop, net R or resistance, net RR >=1.25",
            slots="01 UTC every 4h, 225m warmup, wait minutes 1..59, hold 180m, no overlap",
            stress="1.5x fee and slippage, frozen sizing, triggers and fills",
            selection="highest stressed USDT/slot among >=50 fills across >=20 dates, grid order ties",
            gates="both: coverage >=99%, 50 fills, 20 dates, both halves positive, positive adjusted "
                  "stressed lower bounds vs cash and legacy, paired 7d blocks 10000 draws .05/32")


def collect(frames, start, end, keys):
    rows, missing = [], 0
    for symbol, frame in frames.items():
        for t, context, path in opportunities(frame,start,end):
            if path is None:
                missing += 1
                continue
            results = {k:score(plan(t,context,k),path) if context else None for k in keys}
            rows.append((t,symbol,results))
    if not rows:
        raise ValueError("No complete price windows")
    return rows, missing


def stats(rows, key):
    trades = [(t,values[key]) for t,_,values in rows if values[key] is not None]
    n = len(trades)
    total = sum(v[0] for _,v in trades)
    return dict(n=n, dates=len({t//DAY for t,_ in trades}), wins=sum(1 for _,v in trades if v[0]>0),
                mean=total/n if n else None, normal=total/len(rows) if rows else None,
                stress=sum(v[1] for _,v in trades)/len(rows) if rows else None)


def select(scores):
    eligible = [k for k in GRID if scores[k]["n"]>=50 and scores[k]["dates"]>=20]
    return max(eligible,key=lambda k:scores[k]["stress"],default=None)


def evaluate(rows, missing, start, end, scores, pick):
    coverage = len(rows)/(len(rows)+missing)
    report = dict(start=start,end=end,slots=len(rows),missing=missing,coverage=coverage,scores=scores)
    if not pick:
        return dict(**report,failed=["count"])
    days = (end-start)//DAY
    daily = np.zeros((days,4))
    for t,_,values in rows:
        net, stress = values[pick] or (0.,0.)
        legacy = (values[BASE] or (0.,0.))[1]
        daily[(t-start)//DAY] += [1,net,stress,stress-legacy]
    starts = np.random.default_rng(70).integers(days,size=(10000,(days+6)//7))
    widths = np.minimum(7,days-np.arange(starts.shape[1])*7)
    sums = np.vstack([np.zeros(4),np.tile(daily,(2,1)).cumsum(axis=0)])
    draws = (sums[starts+widths]-sums[starts]).sum(axis=1)
    if (draws[:,0]<=0).any():
        raise ValueError("Insufficient complete days")
    cash, edge = np.quantile(draws[:,2:]/draws[:,0:1],.05/32,axis=0).tolist()
    halves = [float(part[:,1].sum()/part[:,0].sum()) if part[:,0].sum() else None
              for part in np.array_split(daily,2)]
    checks = dict(coverage=coverage>=.99,count=scores[pick]["n"]>=50,dates=scores[pick]["dates"]>=20,
                  halves=all(v is not None and v>0 for v in halves),cash=cash>0,edge=edge>0)
    assets = {s:{k:stats([r for r in rows if r[1]==s],k) for k in (BASE,pick)}
              for s in archive61.SYMBOLS}
    return dict(**report,assets=assets,halves=halves,cash=cash,edge=edge,
                failed=[k for k,ok in checks.items() if not ok])


def run():
    archive61.verify_cutoff()
    ROOT.mkdir(exist_ok=True,parents=True)
    with execution_lock(ROOT/"study"):
        protocol = ROOT/"protocol.json"
        if not protocol.exists():
            atomic(protocol,PLAN)
        if json.loads(protocol.read_text(encoding="utf8")) != PLAN:
            raise ValueError("Protocol mismatch")
        if not FILE.exists():
            frames = {s:archive61.load(s) for s in archive61.SYMBOLS}
            rows, missing = collect(frames,START,SPLIT,[BASE,*GRID])
            scores = {k:stats(rows,k) for k in (BASE,*GRID)}
            pick = select(scores)
            dev = evaluate(rows,missing,START,SPLIT,scores,pick)
            frozen = ROOT/"selection.json"
            if not frozen.exists():
                atomic(frozen,dict(pick=pick,dev=dev))
            if json.loads(frozen.read_text(encoding="utf8")) != dict(pick=pick,dev=dev):
                raise ValueError("Development results changed")
            test = None
            if pick:
                rows, missing = collect(frames,SPLIT,END,[BASE,pick])
                scores = {k:stats(rows,k) for k in (BASE,pick)}
                test = evaluate(rows,missing,SPLIT,END,scores,pick)
            atomic(FILE,dict(plan=PLAN,pick=pick,dev=dev,test=test,
                             passed=bool(test and not dev["failed"] and not test["failed"])))
        result = json.loads(FILE.read_text(encoding="utf8"))
        if result["plan"]!=PLAN or result["pick"]!=select(result["dev"]["scores"]):
            raise ValueError("Invalid report")
        return result


if __name__=="__main__":
    data = run()
    public = ROOT.parents[1]/"web"/"public"
    public.mkdir(exist_ok=True,parents=True)
    atomic(public/"study70.json",data)
    print(data["pick"],data["passed"])
    for name in ("dev","test"):
        panel = data[name]
        if panel:
            print(name,panel["slots"],panel["missing"],panel["failed"])
            for k in (BASE,data["pick"]):
                if k:
                    print(k,panel["scores"][k])
