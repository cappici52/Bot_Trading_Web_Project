"""Same assets, capital and dates as Phase 81. No trading integrations."""
import json
import math

import numpy as np
import pandas as pd

from . import archive61, archive81, archive83, phase79, phase81
from .bench83 import BENCH, benchmark, daily, holdings, targets
from .exits73 import simulate, CAPITAL, DAY
from .meta_history import atomic
from .runtime import execution_lock
from .phase73 import lower_bound

ROOT = archive83.ROOT
METHODS = (*BENCH,*phase81.METHODS)
PLAN = dict(version=1,prior=archive81.PLAN,methods=list(METHODS),
            rules="Cash zero yield. Buy once. DCA equal upfront portions every seven days. "
                  "Prior daily close above SMA200 or SMA20 above SMA50, else cash. "
                  "Missing warm-up stays cash. Daily orders UTC 00:01, liquidate at last minute open. "
                  "Same Phase81 sleeves, fees and slippage. Daily DD and mean end-of-day exposure.",
            checks="Each active method must beat all five controls after costs and have positive "
                   "stressed lower bounds in both periods. 20000 paired 14d draws at .05/30. "
                   "Reused dates and assets. Diagnostic only.")


def asset(symbol,frame,btc,start,end,source):
    data = daily(frame,start,end)
    history = pd.concat([archive83.warmup(symbol,start),data.mark],verify_integrity=True)
    results = {}
    for k in BENCH:
        signal = targets(history,data.index,k) if k in ("sma","trend") else None
        result = benchmark(data,k,signal)
        result["stress"] = benchmark(data,k,signal,1.5)["curve"]
        results[k] = result
    trades,picks,rows,base,_ = phase81.opportunities(symbol,frame,btc,start,end,source)
    for k in phase81.METHODS:
        _,chosen = phase81.choices(rows,picks,k)
        normal = base if k=="original" else simulate(trades,k,start,end,decisions=chosen)
        stress = simulate(trades,k,start,end,1.5,decisions=chosen)
        results[k] = dict(n=len(normal["history"]),cost=normal["costs"],curve=normal["curve"],
                          exposure=holdings(normal["history"],data),stress=stress["curve"],missing=0)
    return results


def combine(parts):
    curve = np.mean([v["curve"] for v in parts],axis=0)
    high = np.mean([v["stress"] for v in parts],axis=0)
    exposure = np.mean([v["exposure"] for v in parts],axis=0)
    return dict(curve=curve.tolist(),net=float(curve[-1]/CAPITAL-1),stress=float(high[-1]/CAPITAL-1),
                dd=float((1-curve/np.maximum.accumulate(curve)).max()),
                exposure=float(np.mean(exposure[1:]/curve[1:])),
                cost=sum(v["cost"] for v in parts)/len(parts),n=sum(v["n"] for v in parts),
                positive=sum(v["curve"][-1]>CAPITAL for v in parts),
                missing=sum(v["missing"] for v in parts)),high


def panel(key,group,prior,btc,source):
    start,end = prior["start"],prior["end"]
    parts = {s:asset(s,archive81.load(key,s),btc,start,end,source) for s,_ in group}
    scores,curves = {},{}
    for k in METHODS:
        scores[k],curves[k] = combine([p[k] for p in parts.values()])
        if k in phase81.METHODS:
            for field in ("n","net","stress","dd","cost","positive"):
                if not math.isclose(prior["scores"][k][field],scores[k][field],abs_tol=1e-8):
                    raise ValueError("Phase 81 replay changed")
    lower = lower_bound((end-start)//DAY,comparisons=30)
    bounds = {k:{b:lower(curves[k],curves[b]) for b in BENCH} for k in phase81.METHODS}
    assets = {s:{k:dict(net=v["curve"][-1]/CAPITAL-1,missing=v["missing"])
                 for k,v in results.items()} for s,results in parts.items()}
    return dict(start=start,end=end,scores=scores,bounds=bounds,assets=assets)


def verdict(panels):
    return {k:all(p["scores"][k]["net"]>p["scores"][b]["net"] and p["bounds"][k][b]>0
                  for p in panels.values() for b in BENCH) for k in phase81.METHODS}


def run():
    groups = archive81.register()
    ROOT.mkdir(exist_ok=True,parents=True)
    with execution_lock(ROOT/"study"):
        protocol = ROOT/"protocol.json"
        if not protocol.exists():
            atomic(protocol,PLAN)
        if json.loads(protocol.read_text(encoding="utf8"))!=PLAN:
            raise ValueError("Protocol mismatch")
        path = ROOT/"report30.json"
        if not path.exists():
            prior = json.loads((archive81.ROOT/"report.json").read_text(encoding="utf8"))
            if prior["groups"]!=groups or prior["plan"]!=archive81.PLAN:
                raise ValueError("Phase 81 membership changed")
            source = phase81.source_models(json.loads((phase79.ROOT/"report.json").read_text(encoding="utf8")))
            btc = archive61.load("BTCUSDT")
            panels = {k:panel(k,g,prior["panels"][k],btc,source) for k,g in groups.items()}
            atomic(path,dict(plan=PLAN,groups=groups,panels=panels,passed=verdict(panels)))
        data = json.loads(path.read_text(encoding="utf8"))
        if (data["plan"]!=PLAN or data["groups"]!=groups or set(data["panels"])!=set(groups)
                or data["passed"]!=verdict(data["panels"])):
            raise ValueError("Invalid benchmark report")
        public = ROOT.parents[1]/"web"/"public"
        public.mkdir(exist_ok=True,parents=True)
        atomic(public/"study83.json",data)
        return data


if __name__=="__main__":
    data = run()
    print(data["passed"])
    for k,p in data["panels"].items():
        for m,v in p["scores"].items():
            print(k,m,*(round(v[a]*100,2) for a in ("net","dd","stress","exposure")),v["missing"])
