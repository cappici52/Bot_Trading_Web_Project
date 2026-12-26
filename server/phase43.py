"""Fixed Phase 43 replay, separated from the paper accounts and historical holdouts."""
import time
import numpy as np
from .meta_history import atomic
from .confirm19 import read
from .runtime import execution_lock
from .edge_history import verify_cutoff
from .cost27 import rebalance
from .protocol42 import WINDOWS
from .transfer42 import stats,paths
from .regime43 import BTC, STATES, ROOT, REPORT, source, plan, allocation

CAPITAL = 10000.
POLICIES = ("router","trend","btc","basket","cash")


def replay(prices,weekly,policy,rate):
    if policy not in POLICIES or not weekly or weekly[0]["at"]!=prices.index[0]:
        raise ValueError("Missing starting decision")
    names = list(prices)
    scheduled = {s["at"]:s for s in weekly}
    cash,units = CAPITAL,np.zeros(len(names))
    curve,history = [],[]
    costs,turnover = 0.,0.
    previous = None
    for t,p in zip(prices.index,prices.to_numpy(),strict=True):
        value = units*p
        final = t==prices.index[-1]
        if final or t in scheduled:
            before = cash+value.sum()
            if final:
                weights = {}
            elif policy in ("router","trend"):
                weights = allocation(scheduled[t],policy)
            elif policy=="cash":
                weights = {}
            elif previous is not None:
                weights = previous
            elif policy=="btc":
                weights = {BTC:1.}
            else:
                weights = {s:1/len(names) for s in names}
            if not set(weights).issubset(names):
                raise ValueError("Asset outside tradable panel")
            # Do not churn a drifting basket when the target is unchanged.
            if final or weights!=previous:
                target = np.array([weights.get(s,0.) for s in names])
                value,cash,traded,fee = rebalance(value,cash,target,rate)
                units = value/p
                costs += fee
                turnover += traded
            previous = weights
            if history:
                history[-1]["pnl"] = float((cash if final else before)-history[-1]["start"])
            if not final:
                history.append(dict(**scheduled[t],weights=weights,start=float(before)))
        curve.append(cash+value.sum())
    if not np.isclose(sum(s["pnl"] for s in history),cash-CAPITAL,atol=1e-6):
        raise ArithmeticError("Unreconciled intervals")
    return np.array(curve),dict(**stats(curve),key=policy,cost=costs,turnover=turnover/CAPITAL),history


def lower(curve,ref,draws):
    # First observation is before initial costs. Include them in the first day's return.
    daily = np.diff(np.r_[0.,np.log(curve[1:]/ref[1:])])
    sums = np.r_[0.,np.cumsum(np.tile(daily,2))]
    sizes = np.minimum(28,len(daily)-np.arange(draws.shape[1])*28)
    paths_log = (sums[draws+sizes]-sums[draws]).sum(axis=1)
    return float(np.expm1(np.quantile(paths_log,.05/6)))


def evaluate(panel):
    prices,close,volume,eth = source(panel)
    weekly = plan(prices.index,close,volume,eth)
    rows,curves = {},{}
    for key in POLICIES:
        curves[key],row,events = replay(prices,weekly,key,.0015)
        row["stress"] = replay(prices,weekly,key,.00225)[1]["net"]
        rows[key] = row
        if key=="router":
            log = events
    groups = []
    for state in STATES:
        matches = [s for s in log if s["state"]==state]
        groups.append(dict(key=state,n=len(matches),pnl=sum(s["pnl"] for s in matches) if matches else None))
    draws = paths(len(prices)-1)
    refs = ("btc","basket")
    bounds = [lower(curves["router"],curves[k],draws) for k in refs]
    passed = (min(bounds)>0 and rows["router"]["dd"]<=.30 and
              all(rows["router"][k]>max(0.,rows["btc"][k],rows["basket"][k]) for k in ("net","stress")))
    return dict(key=panel,start=int(prices.index[0]),end=int(prices.index[-1]),names=list(prices),
                rows=list(rows.values()),regimes=groups,history=log,bounds=bounds,passed=passed)


def report():
    data = read(REPORT)
    if (not data or data["version"]!=1 or [p["key"] for p in data["panels"]]!=list(WINDOWS)
            or any(tuple(r["key"] for r in p["rows"])!=POLICIES for p in data["panels"])):
        raise ValueError("No complete regime report")
    return data


def build():
    with execution_lock(ROOT/"study"):
        if not REPORT.exists():
            verify_cutoff()
            panels = [evaluate(k) for k in WINDOWS]
            atomic(REPORT,dict(version=1,at=time.time_ns()//1000000,panels=panels,dominance=None))
        return report()


if __name__=="__main__":
    for p in build()["panels"]:
        print(p["key"],p["passed"],p["bounds"])
        for r in p["rows"]:
            print(r["key"],*[round(r[k]*100,2) for k in ("net","dd","stress")])
        print([(r["key"],r["n"],round(r["pnl"] or 0,2)) for r in p["regimes"]])
