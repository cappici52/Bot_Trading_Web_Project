"""Matched BTC and cash benchmarks, with paired daily growth resampling."""
import json
import numpy as np

from .rotation65 import (ROOT, BTC, CAPITAL, PLAN, RAW, ID, GRID, LOOKBACKS, inputs, register,
                         momentum, targets, simulate)
from .meta_history import atomic
from .runtime import execution_lock

FILE = ROOT/"results.json"


def bounds(n):
    # Combine initial opening costs with the first holding day.
    width = 30
    starts = np.random.default_rng(65).integers(n,size=(10000,(n+width-1)//width))
    sizes = np.minimum(width,n-np.arange(starts.shape[1])*width)
    def lower(curve,reference):
        relative = np.log(curve/reference)
        changes = np.diff(np.r_[0.,relative[1:]])
        cumulative = np.r_[0.,np.cumsum(np.tile(changes,2))]
        growth = (cumulative[starts+sizes]-cumulative[starts]).sum(axis=1)
        return float(np.expm1(np.quantile(growth,.05/36)))
    return lower


def assess(prices, plans):
    curve, log = simulate(prices,plans,PLAN["fee"])
    stress, _ = simulate(prices,plans,PLAN["stress"])
    equity = np.r_[CAPITAL,curve]
    middle = curve[len(curve)//2]
    return dict(**log, net=float(curve[-1]/CAPITAL-1),stress=float(stress[-1]/CAPITAL-1),
                drawdown=float(max(1-equity/np.maximum.accumulate(equity))),
                first=float(middle/CAPITAL-1),second=float(curve[-1]/middle-1),
                curve=curve.tolist()),stress


def panel(key):
    prices, close, volume = inputs(key)
    dates = prices.index
    lower = bounds(len(dates)-1)
    btc, btc_stress = assess(prices,{dates[0]:{BTC:1.}})
    cash, flat = assess(prices,{dates[0]:{}})
    scores = {n:momentum(close,volume,n) for n in LOOKBACKS}
    rows = {}
    for name,(lookback,hold) in GRID.items():
        plans = targets(scores[lookback],dates,hold)
        row, stressed = assess(prices,plans)
        money, edge = lower(stressed,flat),lower(stressed,btc_stress)
        checks = dict(halves=min(row["first"],row["second"])>0,stress=row["stress"]>0,
                      benchmark=row["net"]>btc["net"] and row["stress"]>btc["stress"],
                      drawdown=row["drawdown"]<=.30,cash=money>0,edge=edge>0)
        row.update(cashBound=money,edge=edge,empty=sum(not v for v in plans.values()),
                   failed=[k for k,v in checks.items() if not v])
        rows[name] = row
    return dict(assets=list(prices.columns.drop(BTC)),start=int(dates[0]),end=int(dates[-1]),
                btc=btc,cash=cash,rows=rows)


def select(dev):
    return max(GRID,key=lambda k:dev["rows"][k]["stress"])


def passed(dev,test):
    return [k for k in GRID if not dev["rows"][k]["failed"] and not test["rows"][k]["failed"]]


def report():
    data = json.loads(FILE.read_text(encoding="utf8"))
    if (ROOT/"protocol.json").read_text(encoding="utf8")!=RAW or data["id"]!=ID:
        raise ValueError("Protocol mismatch")
    if data["selected"]!=select(data["dev"]) or data["passed"]!=passed(data["dev"],data["test"]):
        raise ValueError("Inconsistent selection")
    return data


def run():
    register()
    with execution_lock(ROOT/"study"):
        if not FILE.exists():
            dev = panel("dev")
            selected = select(dev)
            test = panel("test")
            atomic(FILE,dict(id=ID,capital=CAPITAL,selected=selected,passed=passed(dev,test),
                             dev=dev,test=test))
        return report()


if __name__=="__main__":
    data = run()
    public = ROOT.parents[1]/"web"/"public"
    public.mkdir(exist_ok=True)
    atomic(public/"rotation65.json",data)
    print("Selected",data["selected"],"passed",data["passed"])
    for name in ("dev","test"):
        p = data[name]
        print(name,len(p["assets"]))
        for k,r in dict(btc=p["btc"],**p["rows"]).items():
            print(k,*(round(r[a]*100,2) for a in ("net","stress","drawdown")),
                  round(r["fees"],2),r.get("failed"))
