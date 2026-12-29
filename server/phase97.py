"""Historical replication only. The Phase 96 rules stay frozen."""
from time import time

import numpy as np
import pandas as pd

from . import archive97, phase96 as frozen
from .archive97 import ROOT, PLAN, STARTS, bounds
from .phase95 import BTC, CAPITAL, DAY, MINUTE, archive61, multipliers, result
from .meta_history import atomic, execution_lock

METHODS = (frozen.BASE,frozen.MODEL)
REGIMES = ("bear","sideways","bull")


def regimes(close,start,end):
    # Today's classification can only see yesterday and earlier daily closes.
    prices = close.reindex(pd.RangeIndex(start-31*DAY,end,DAY))
    if not np.isfinite(prices).all() or (prices<=0).any():
        raise ValueError("Missing BTC history")
    past = prices.shift(1).loc[start:].to_numpy()
    earlier = prices.shift(31).loc[start:].to_numpy()
    return np.select([past/earlier<=.90,past/earlier>=1.10],["bear","bull"],default="sideways")


def by_market(labels,curves):
    out = {}
    for label in REGIMES:
        include = labels==label
        amounts = {}
        for name,path in curves.items():
            if len(path)!=len(labels)+1:
                raise ValueError("Unmatched days")
            amounts[name] = float(np.diff(path)[include].sum())
        out[label] = dict(days=int(include.sum()),pnl=amounts)
    return out


def hold(first,marks,scale):
    buy,sell = multipliers(scale)
    qty = CAPITAL/(first*buy)
    curve = np.r_[CAPITAL,qty*np.asarray(marks)]
    curve[-1] *= sell
    costs = qty*(first*(buy-1)+marks[-1]*(1-sell))
    return result(curve,costs,1),curve


def evaluate(rows,start,end,first,marks,labels,scale):
    scores,curves = {},{}
    for method in METHODS:
        stats,curves[method] = frozen.book(rows,start,end,scale,method)
        scores[method] = {k:stats[k] for k in ("net","buys","cost","dd","final")}
    scores["btc"],curves["btc"] = hold(first,marks,scale)
    return dict(scores=scores,markets=by_market(labels,curves)),(curves[frozen.MODEL],curves[frozen.BASE])


def quarter(key):
    start,end = bounds(key)
    frames = {s:archive97.history(s,key) for s in archive61.SYMBOLS}
    # BTC cannot pass the frozen stronger-than-BTC gate.
    panels = {s:archive97.read(s,key) for s in frames if s!=BTC}
    panels[BTC] = dict(start=start,end=end,entries=[])
    btc = frames[BTC]
    close = btc.close.groupby(btc.index//DAY*DAY).last()
    labels = regimes(close,start,end)
    rows = frozen.signals(frames,close,key,start,end,panels=panels)
    first = float(btc.at[start,"open"])
    marks = close.loc[start:end-1].to_numpy()
    out = dict(start=start,end=end,minutes=(end-start)//MINUTE,btcChange=float(marks[-1]/first-1))
    pairs = {}
    for mode,scale in (("normal",1),("stress",frozen.prior.PLAN["stress"])):
        out[mode],pairs[mode] = evaluate(rows,start,end,first,marks,labels,scale)
    return out,pairs


def run():
    archive97.register()
    panels,curves = {},[]
    for key in STARTS:
        print("Review",key,flush=True)
        panels[key],pairs = quarter(key)
        curves.append(pairs)
    ci = {k:frozen.interval([p[k] for p in curves]) for k in ("normal","stress")}
    return dict(plan=PLAN,at=int(time()*1000),panels=panels,ci=ci)


if __name__=="__main__":
    ROOT.mkdir(exist_ok=True,parents=True)
    with execution_lock(ROOT/"review"):
        report = run()
        atomic(ROOT/"report.json",report)
        for folder in ("public","dist"):
            path = ROOT.parents[1]/"web"/folder
            if path.is_dir():
                atomic(path/"study97.json",report)
        for key,p in report["panels"].items():
            print(key,[(k,round(v["net"]*100,2)) for k,v in p["normal"]["scores"].items()])
        print(report["ci"])
