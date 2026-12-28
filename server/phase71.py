"""Frozen exploratory pattern study. No planner or execution integration."""
import json
import numpy as np
import pandas as pd

from . import archive61
from .meta_history import atomic
from .patterns71 import GRID, MOVES, SESSIONS, REGIMES, HOUR, samples
from .planner35 import DAY
from .runtime import execution_lock

ROOT = archive61.ROOT.parent/"phase71"
FILE = ROOT/"report.json"
DATES = ("2024-01-03", "2025-01-01", "2025-08-01")
START, SPLIT, END = (int(pd.Timestamp(v,tz="UTC").timestamp()*1000) for v in DATES)
PLAN = dict(version=1, dates=list(DATES), symbols=list(archive61.SYMBOLS), grid=GRID,
            rules="close above previous 24 highs; daily >1%, hourly <=-0.3% and above prior SMA24; below prior mean-2 population SD",
            filters="none; volume >=1.5 prior 24 median; same plus taker buy share >=55%",
            timing="hour close, skip one minute, open to open 60 minutes, UTC buckets, Thai sessions by entry",
            costs="0.10% fees and 0.05% slippage per side, 1.5x stress",
            events="future gross >=1% or <=-1%, descriptive only, regimes at +/-1% over 24h",
            pick="highest stressed mean per trade, >=50 on >=20 dates, grid order ties",
            checks="both periods: >=99% coverage, count/dates, halves positive, adjusted stressed lower bounds >0 vs cash and unconditional, 7d circular bootstrap 10000, .05/36")


def stats(x):
    if x.empty:
        return dict(n=0,days=0,wins=0,gross=None,normal=None,stress=None,up=None,down=None)
    return dict(n=len(x),days=len(np.unique(x.index//DAY)),wins=int((x.normal>0).sum()),
                gross=float(x.gross.mean()),normal=float(x.normal.mean()),stress=float(x.stress.mean()),
                up=float((x.move=="surge").mean()),down=float((x.move=="drop").mean()))


def choose(scores):
    eligible = [k for k in GRID if scores[k]["n"]>=50 and scores[k]["days"]>=20]
    return max(eligible,key=lambda k:scores[k]["stress"],default=None)


def evidence(x,start,end):
    days = (end-start)//DAY
    # All symbols and all rules share the same resampled calendar days.
    starts = np.random.default_rng(71).integers(days,size=(10000,(days+6)//7))
    widths = np.minimum(7,days-np.arange(starts.shape[1])*7)
    dates = (x.index.to_numpy()-start)//DAY
    def draw(mask):
        counts = np.bincount(dates,weights=mask,minlength=days)
        gains = np.bincount(dates,weights=x.stress.to_numpy()*mask,minlength=days)
        def total(v):
            sums = np.r_[0.,np.tile(v,2).cumsum()]
            return (sums[starts+widths]-sums[starts]).sum(axis=1)
        n = total(counts)
        return total(gains)/n if n.min()>0 else None
    base = draw(np.ones(len(x)))
    def lower(mask):
        sample = draw(mask)
        if sample is None or base is None:
            return None,None
        return float(np.quantile(sample,.05/36)),float(np.quantile(sample-base,.05/36))
    return lower


def panel(frames,start,end):
    x = pd.concat([samples(frame,s,start,end) for s,frame in frames.items()])
    if x.empty:
        raise ValueError("No complete hours")
    coverage = len(x)/(((end-start)//HOUR-1)*len(frames))
    lower = evidence(x,start,end)
    scores = {}
    for k in GRID:
        signal = x.loc[x[k]]
        row = stats(signal)
        cash,edge = lower(x[k].to_numpy())
        halves = [stats(v)["normal"] for v in (signal.loc[signal.index<(start+end)//2],
                                              signal.loc[signal.index>=(start+end)//2])]
        checks = dict(coverage=coverage>=.99,count=row["n"]>=50,days=row["days"]>=20,
                      halves=all(v is not None and v>0 for v in halves),
                      cash=cash is not None and cash>0,edge=edge is not None and edge>0)
        scores[k] = dict(**row,halves=halves,cash=cash,edge=edge,
                         failed=[name for name,ok in checks.items() if not ok])

    def groups(column, labels):
        out = {}
        for label in labels:
            sub = x.loc[x[column]==label]
            out[label] = {"all":stats(sub),**{k:stats(sub.loc[sub[k]]) for k in GRID}}
        return out

    before = {}
    for name in MOVES:
        sub = x.loc[x.move==name]
        before[name] = dict(n=len(sub),**{k:float(sub[k].median()) if len(sub) else None
                                         for k in ("change","daily","relative","buyShare")})
    return dict(start=start,end=end,coverage=coverage,base=stats(x),scores=scores,before=before,
                assets=groups("symbol",frames),sessions=groups("session",SESSIONS),
                regimes=groups("regime",REGIMES))


def run():
    archive61.verify_cutoff()
    ROOT.mkdir(exist_ok=True,parents=True)
    with execution_lock(ROOT/"study"):
        protocol = ROOT/"protocol.json"
        if not protocol.exists():
            atomic(protocol,PLAN)
        if json.loads(protocol.read_text(encoding="utf8"))!=PLAN:
            raise ValueError("Protocol changed")
        if not FILE.exists():
            frames = {s:archive61.load(s) for s in archive61.SYMBOLS}
            dev = panel(frames,START,SPLIT)
            pick = choose(dev["scores"])
            frozen = ROOT/"selection.json"
            if not frozen.exists():
                atomic(frozen,dict(dev=dev,pick=pick))
            if json.loads(frozen.read_text(encoding="utf8"))!=dict(dev=dev,pick=pick):
                raise ValueError("Development results changed")
            test = panel(frames,SPLIT,END)
            passed = [k for k in GRID if all(not v["scores"][k]["failed"] for v in (dev,test))]
            atomic(FILE,dict(plan=PLAN,pick=pick,passed=passed,dev=dev,test=test))
        data = json.loads(FILE.read_text(encoding="utf8"))
        if data["plan"]!=PLAN or choose(data["dev"]["scores"])!=data["pick"]:
            raise ValueError("Invalid selection")
        return data


if __name__=="__main__":
    data = run()
    public = ROOT.parents[1]/"web"/"public"
    public.mkdir(exist_ok=True,parents=True)
    atomic(public/"study71.json",data)
    print(data["pick"],data["passed"])
    for k in ("dev","test"):
        v = data[k]
        print(k,v["coverage"],v["base"])
        for name,row in v["scores"].items():
            print(name,row["n"],*[round(row[m]*100,4) if row[m]!=None else "-" for m in ("gross","normal","stress")],row["failed"])
