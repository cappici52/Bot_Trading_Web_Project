"""Transfer tests for fixed Phase 41 rules. Local historical data only."""
import numpy as np
import pandas as pd
from .cost27 import rebalance
from .selection41 import ranks,signals
from .phase41 import targets
from .protocol42 import DESIGN, RULES, BTC, calendar
from .archive42 import inputs

CAP = DESIGN["initial"]


def replay(prices,plan,k,rate,buffer):
    names = prices.columns
    cash = CAP
    units = np.zeros(len(names))
    profit = np.zeros(len(names))
    fees = 0.
    curve = []
    for i,(t,p) in enumerate(zip(prices.index,prices.to_numpy(),strict=True)):
        values = units*p
        if i:
            profit += units*(p-last)
        last = p
        if t in plan or t==prices.index[-1]:
            chosen = plan[t][0] if t!=prices.index[-1] else ()
            w = names.isin(chosen).astype(float)/k
            same = np.array_equal(values>0,w>0)
            if not (buffer and same and np.max(abs(values/(cash+values.sum())-w))<.05):
                after,cash,_,fee = rebalance(values,cash,w,rate)
                profit -= rate*np.abs(after-values)
                fees += fee
                units = after/p
                values = after
        curve.append(cash+values.sum())
    if not np.isclose(profit.sum(),cash-CAP,atol=1e-6):
        raise ArithmeticError("Attribution mismatch")
    return np.array(curve),dict(zip(names,profit.tolist())),fees


def stats(curve):
    a = np.r_[CAP,curve]
    return dict(net=float(a[-1]/CAP-1),dd=float((1-a/np.maximum.accumulate(a)).max()))


def paths(n):
    width = DESIGN["block"]*7
    starts = np.random.default_rng(42).integers(n,size=(DESIGN["draws"],(n+width-1)//width))
    return starts


def bound(curve,reference,starts):
    # Include first-open costs in the first daily return.
    diff = np.log(curve/reference)
    changes = np.diff(np.r_[0.,diff[1:]])
    width = DESIGN["block"]*7
    cumulative = np.r_[0.,np.cumsum(np.tile(changes,2))]
    sizes = np.minimum(width,len(changes)-np.arange(starts.shape[1])*width)
    sums = (cumulative[starts+sizes]-cumulative[starts]).sum(axis=1)
    return float(np.expm1(np.quantile(sums,.05/DESIGN["comparisons"])))


def assess(row,refs):
    failures = []
    for name in ("net","stress"):
        if row[name]<=max(0.,*(r[name] for r in refs)):
            failures.append(name)
    if row["dd"]>DESIGN["maxDD"]:
        failures.append("dd")
    if row["without"] is None or row["without"]<=0:
        failures.append("without")
    if min(row["bounds"])<=0:
        failures.append("bounds")
    return failures


def evaluate(panel):
    dates,names = calendar(panel)
    opens,close,volume = inputs(panel)
    prices = opens.loc[dates]
    scores,gate = signals(close,volume)
    refs,curves,rows = [],[],[]
    draws = paths(len(dates)-1)
    for key,coins in (("btc",(BTC,)),("basket",names)):
        plan = {dates[0]:(coins,True)}
        a = replay(prices,plan,len(coins),DESIGN["cost"],False)[0]
        b = replay(prices,plan,len(coins),DESIGN["stress"],False)[0]
        refs.append(dict(key=key,**stats(a),stress=stats(b)["net"]))
        curves.append(a)
    utc = pd.to_datetime(dates[:-1],unit="ms",utc=True)
    for key,(period,k,mode) in RULES.items():
        review = dates[:-1][utc.weekday==0 if period=="weekly" else utc.day==1]
        order = ranks(scores,review)
        plan = targets(order,gate,k,mode)
        base,profit,fees = replay(prices,plan,k,DESIGN["cost"],mode=="buffer")
        stress = replay(prices,plan,k,DESIGN["stress"],mode=="buffer")[0]
        best = max(names[1:],key=profit.get)
        reduced = {t:[s for s in ranking if s!=best] for t,ranking in order.items()}
        without = replay(prices,targets(reduced,gate,k,mode),k,DESIGN["cost"],mode=="buffer")[0]
        for size in (1.,1-DESIGN["reserve"]):
            a = CAP+(base-CAP)*size
            row = dict(key=key,size=size,**stats(a),stress=stats(stress)["net"]*size,
                       best=best,contribution=profit[best]*size,costs=fees*size,
                       without=stats(without)["net"]*size,
                       bounds=[bound(a,ref,draws) for ref in curves])
            row["failures"] = assess(row,refs)
            rows.append(row)
    return dict(key=panel,start=int(dates[0]),end=int(dates[-1]),names=names,refs=refs,rows=rows)
