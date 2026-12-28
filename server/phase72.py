"""Frozen exit horizon study. No interaction with open positions or planner."""
import json
import numpy as np
import pandas as pd

from . import phase71 as prior
from .holds72 import GRID, HOLDS, HOUR, outcomes, disjoint, stats
from .phase71 import START, SPLIT, END, DAY, archive61, atomic, execution_lock

ROOT = prior.ROOT.parent/"phase72"
FILE = ROOT/"report.json"
PLAN = dict(version=1, parent=prior.PLAN, holds=list(HOLDS),
            sample="complete common 168h paths inside each period, prior signals and costs",
            mode="first entry per rule, asset and horizon until exit; all matches descriptive",
            excursions="gross minute extremes including entry and exit open, exclude exit range",
            pick="highest stressed trade mean among longer holds with >=50 entries on >=20 days",
            checks="both periods >=99% coverage, >=50 on >=20 dates, positive halves, "
                   "positive stressed bounds vs cash, same entries 1h, all hourly starts same hold; "
                   "paired circular 14d blocks 20000 draws .05/270")


def bootstrap(start,end):
    days = (end-start)//DAY
    starts = np.random.default_rng(72).integers(days,size=(20000,(days+13)//14))
    widths = np.minimum(14, days-14*np.arange(starts.shape[1]))
    def totals(values):
        prefix = np.r_[0.,np.tile(values,2).cumsum()]
        return (prefix[starts+widths]-prefix[starts]).sum(axis=1)

    def draw(x,h):
        dates = (x.index.to_numpy()-start)//DAY
        counts = totals(np.bincount(dates,minlength=days))
        if counts.min()<1:
            return None
        def average(v):
            return totals(np.bincount(dates,weights=v,minlength=days))/counts
        return average(x[f"stress{h}"]), average(x[f"stress{h}"]-x.stress1)
    return draw


def bounds(draw, base, trades, h):
    values = draw(trades,h)
    if values is None or base is None:
        return dict(cash=None,edge=None,market=None)
    def lower(a):
        return float(np.quantile(a,.05/270))
    return dict(cash=lower(values[0]),edge=lower(values[1]),market=lower(values[0]-base[0]))


def panel(frames,start,end):
    x = pd.concat([outcomes(frame,s,start,end) for s,frame in frames.items()]).sort_index()
    if x.empty:
        raise ValueError("No complete paths")
    coverage = len(x)/(((end-start)//HOUR-max(HOLDS))*len(frames))
    draw = bootstrap(start,end)
    bases = {h:draw(x,h) for h in HOLDS}
    scores = {}
    for rule in GRID:
        signal = x.loc[x[rule]]
        scores[rule] = {}
        for h in HOLDS:
            trades = signal.loc[disjoint(signal.index,signal.symbol,h)]
            v = stats(trades,h)
            dates = len(np.unique(trades.index//DAY))
            mid = (start+end)//2
            halves = [float(z.mean()) if len(z) else None for z in
                      (trades.loc[trades.index<mid,f"net{h}"],trades.loc[trades.index>=mid,f"net{h}"])]
            limits = bounds(draw,bases[h],trades,h)
            checks = dict(coverage=coverage>=.99,count=len(trades)>=50,days=dates>=20,
                          halves=all(a is not None and a>0 for a in halves),
                          **{k:a is not None and a>0 for k,a in limits.items()})
            scores[rule][str(h)] = dict(**v,days=dates,halves=halves,**limits,
                failed=[k for k,ok in checks.items() if not ok and (h!=1 or k!="edge")],
                matched=stats(signal,h),assets={s:stats(trades.loc[trades.symbol==s],h) for s in frames})
    return dict(start=start,end=end,coverage=coverage,slots=len(x),scores=scores,
                market={str(h):stats(x,h) for h in HOLDS})


def candidates(p):
    for rule in GRID:
        for h in HOLDS[1:]:
            yield rule,str(h),p["scores"][rule][str(h)]


def select(p):
    eligible = [(rule,h) for rule,h,v in candidates(p) if v["n"]>=50 and v["days"]>=20]
    best = max(eligible,key=lambda a:p["scores"][a[0]][a[1]]["stress"],default=None)
    return list(best) if best else None


def passed(dev,test):
    return [[rule,h] for rule,h,v in candidates(dev)
            if not v["failed"] and not test["scores"][rule][h]["failed"]]


def run():
    archive61.verify_cutoff()
    ROOT.mkdir(exist_ok=True,parents=True)
    with execution_lock(ROOT/"study"):
        protocol = ROOT/"protocol.json"
        if not protocol.exists():
            atomic(protocol,PLAN)
        if json.loads(protocol.read_text(encoding="utf8"))!=PLAN:
            raise ValueError("Protocol mismatch")
        if not FILE.exists():
            frames = {s:archive61.load(s) for s in archive61.SYMBOLS}
            dev = panel(frames,START,SPLIT)
            pick = select(dev)
            frozen = ROOT/"selection.json"
            if not frozen.exists():
                atomic(frozen,dict(dev=dev,pick=pick))
            if json.loads(frozen.read_text(encoding="utf8"))!=dict(dev=dev,pick=pick):
                raise ValueError("Development results changed")
            test = panel(frames,SPLIT,END)
            atomic(FILE,dict(plan=PLAN,pick=pick,dev=dev,test=test,passed=passed(dev,test)))
        data = json.loads(FILE.read_text(encoding="utf8"))
        if (data["plan"]!=PLAN or data["pick"]!=select(data["dev"])
                or data["passed"]!=passed(data["dev"],data["test"])):
            raise ValueError("Invalid cached report")
        return data


if __name__=="__main__":
    data = run()
    public = ROOT.parents[1]/"web"/"public"
    public.mkdir(exist_ok=True,parents=True)
    atomic(public/"study72.json",data)
    print("Selected",data["pick"],"Passed",data["passed"])
    for key in ("dev","test"):
        p = data[key]
        print(key,p["coverage"],p["slots"])
        if data["pick"]:
            for h,v in p["scores"][data["pick"][0]].items():
                print(h,v["n"],*[round(v[k]*100,3) for k in ("normal","stress","hour","mfe","mae")],v["failed"])
