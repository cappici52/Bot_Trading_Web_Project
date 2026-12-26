"""Self-financing historical comparison of rotation rules. No live orders."""
import json
import time
import numpy as np
import pandas as pd

from .cost27 import rebalance
from .meta_history import atomic
from .runtime import execution_lock
from .selection41 import (ROOT,REPORT,DEV,BTC,DATES,FIRST,END,history,signals,
                          schedule,choose,ranks)

CAPITAL = 10000.
COST = .0015
MONTHS = np.flatnonzero(pd.to_datetime(DATES,unit="ms",utc=True).day==1)
MODES = ("relative","trend","buffer")
PERIODS = ("weekly","monthly")


def targets(order,gate,k,mode):
    held = []
    result = {}
    for t,ranking in order.items():
        can_buy = mode=="relative" or gate.at[t]
        held = choose(ranking,held,k,mode=="buffer") if can_buy else []
        result[t] = (tuple(held),bool(can_buy))
    return result


def replay(prices, names, plan, k, rate, buffer=False, audit=False):
    units = np.zeros(len(names))
    cash, cost, turnover = CAPITAL,0.,0.
    curve, idle, journal = [],[],[]
    for i,(t,p) in enumerate(zip(DATES,prices,strict=True)):
        values = units*p
        if t in plan or t==END:
            selected, allowed = plan[t] if t!=END else ((),False)
            weights = np.array([1./k if s in selected else 0. for s in names])
            equity = cash+values.sum()
            # Always sell a disqualified asset. Skip small drift only for unchanged membership.
            same = np.array_equal(values>0,weights>0)
            traded = 0.
            if not (buffer and same and np.max(abs(values/equity-weights))<.05):
                values,cash,traded,fee = rebalance(values,cash,weights,rate)
                units = values/p
                cost += fee
                turnover += traded
            if audit and t!=END:
                journal.append(dict(at=int(t),coins=selected,allowed=allowed,
                                    cash=cash/(cash+values.sum()),traded=traded))
        curve.append(cash+values.sum())
        if t!=END:
            idle.append(cash/curve[-1])
    equity = np.r_[CAPITAL,curve]
    # From initial capital before the first transaction to each subsequent month boundary.
    months = np.r_[CAPITAL,np.asarray(curve)[MONTHS[1:]]]
    return dict(net=cash/CAPITAL-1,dd=float((1-equity/np.maximum.accumulate(equity)).max()),
                cash=float(np.mean(idle)),cost=cost,turnover=turnover/CAPITAL,
                months=months.tolist(),journal=journal)


def simulate(prices, plan, k, buffer=False, audit=False):
    base = replay(prices,DEV,plan,k,COST,buffer,audit)
    stress = replay(prices,DEV,plan,k,1.5*COST,buffer)
    base["stress"] = stress["net"]
    return base


def guard(rows, references):
    # Same three-month circular blocks across rules and benchmarks, 10 x 2 comparisons.
    n = len(MONTHS)-1
    starts = np.random.default_rng(41).integers(n,size=(10000,(n+2)//3))
    ix = (starts[:,:,None]+np.arange(3)).reshape(len(starts),-1)[:,:n]%n
    def returns(row):
        return np.diff(np.log(row["months"]))
    for row in rows:
        bounds = []
        for ref in references:
            excess = returns(row)-returns(ref)
            bounds.append(float(np.expm1(np.quantile(excess[ix].sum(axis=1),.05/(len(rows)*len(references))))))
        row["lower"] = bounds
        row["passes"] = bool(min(bounds)>0 and all(row[key]>max(0.,*(r[key] for r in references))
                                                   for key in ("net","stress")))


def evaluate():
    opens,close,volume = history()
    prices = opens.loc[DATES].to_numpy()
    scores,gate = signals(close,volume)
    refs = [dict(key=key,**simulate(prices,{FIRST:(names,True)},len(names)))
            for key,names in (("btc",(BTC,)),("basket",DEV))]
    rows = []
    for period in PERIODS:
        order = ranks(scores,schedule(period))
        for k in range(1,6):
            results = {}
            for mode in MODES:
                plan = targets(order,gate,k,mode)
                results[mode] = simulate(prices,plan,k,mode=="buffer",mode=="buffer")
            main = results.pop("buffer")
            controls = {key:{m:r[m] for m in ("net","cost","turnover","dd","cash")}
                        for key,r in results.items()}
            rows.append(dict(period=period,k=k,controls=controls,**main))
    guard(rows,refs)
    return dict(version=1,start=FIRST,end=END,universe=DEV,refs=refs,rows=rows,
                at=time.time_ns()//1000000)


def build():
    ROOT.mkdir(parents=True,exist_ok=True)
    with execution_lock(ROOT/"rotation"):
        if REPORT.exists():
            return json.loads(REPORT.read_text(encoding="utf8"))
        result = evaluate()
        atomic(REPORT,result)
        return result


if __name__=="__main__":
    data = build()
    for r in data["refs"]+data["rows"]:
        print(r.get("key",r.get("period")),r.get("k"),*(round(r[a],4) for a in
              ("net","dd","cash","stress","cost","turnover")),r.get("passes"))
