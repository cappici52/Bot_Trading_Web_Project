"""Paired historical portfolios. No execution or worker dependencies."""
import numpy as np
import pandas as pd

from .exits73 import CAPITAL, DAY, MINUTE, HOUR, TERM, FEE, SLIP, exit_fill
from .holds72 import disjoint
from .patterns71 import features
from .phase73 import lower_bound

LABELS = ("selected","basket","trend","hold","cash")
MINIMUM = 5.


def slots(frame,start,end):
    # Do not use samples() here: its labels require future observations.
    data = frame.reindex(pd.RangeIndex(start-25*HOUR,end,MINUTE))
    grouped = data.groupby(data.index//HOUR*HOUR)
    bars = grouped.agg({"high":"max","close":"last","volume":"sum","buy":"sum"})
    complete = grouped.count().eq(60).all(axis=1)
    bars.loc[~complete] = np.nan
    x = features(bars)
    ok = complete.rolling(25).sum().eq(25).to_numpy()
    times = x.index[ok & x["pullback-volume"] & (x.index>=start) &
                    (x.index+MINUTE+TERM<end)].to_numpy()
    return times[disjoint(times,["asset"]*len(times),168)]+MINUTE


def ledger(days):
    return dict(delta=np.zeros(days),cost=0.,orders=0,stops=0,spent=0.)


def fill(book,bars,at,budget,rule,scale):
    """Record delta at UTC closes, releasing stopped legs independently."""
    if budget<MINIMUM or not np.isfinite(budget):
        raise ValueError("Below research minimum")
    path = bars[at:] if rule=="passive" else bars[at:at+TERM//MINUTE+1]
    if rule!="passive" and len(path)!=TERM//MINUTE+1:
        raise ValueError("Incomplete exit path")
    if rule=="passive":
        i,sale,why = len(path)-1,path[-1,0],"time"
    else:
        i,sale,why = exit_fill(path,rule,0.)
    fee,slip = FEE*scale,SLIP*scale
    qty = budget/(path[0,0]*(1+fee)*(1+slip))
    proceeds = qty*sale*(1-fee)*(1-slip)
    first,last = at//1440,(at+i)//1440
    marks = bars[(first+1)*1440-1:last*1440:1440,3]*qty
    book["delta"][first:last+1] += np.diff(np.r_[budget,marks,proceeds])
    book["cost"] += budget-qty*path[0,0]+qty*sale-proceeds
    book["orders"] += 1
    book["stops"] += int(why=="stop")
    book["spent"] += budget
    return float(proceeds-budget)


def replay(matrix,events,start,days,scale,warmup):
    books = {k:ledger(days) for k in LABELS}
    n = len(matrix)
    if not n or any(b.shape!=(days*1440,4) or not np.isfinite(b).all() or
                    (b<=0).any() for b in matrix.values()):
        raise ValueError("Missing or invalid peer path")
    for bars in matrix.values():
        fill(books["hold"],bars,1,CAPITAL*.05/n,"passive",scale)
    closes = {s:np.r_[warmup[s],v[:,3]] for s,v in matrix.items()}
    if any(len(warmup[s])!=1442 or not np.isfinite(warmup[s]).all() for s in matrix):
        raise ValueError("Incomplete trend history")
    busy,paired = {},[]
    cash = np.full(3,CAPITAL)
    pending = []
    for t,s,weight,rule in events:
        if (not 0<weight<=.25 or t<busy.get(s,start) or t%HOUR!=MINUTE
                or rule not in ("hold","stop5")):
            raise ValueError("Invalid paired slot")
        busy[s] = t+TERM
        at = (t-start)//MINUTE
        budget = CAPITAL*weight/n
        trend = [matrix[k] for k,c in closes.items() if c[at+1440]>c[at]]
        # Park early sale proceeds until the original slot expires.
        while pending and pending[0][0]<=t:
            cash += pending.pop(0)[1]
        debit = np.array([budget,budget,budget if trend else 0.])
        cash -= debit
        if cash.min() < -1e-7:
            raise ValueError("Insufficient cash")
        a = fill(books["selected"],matrix[s],at,budget,rule,scale)
        b = sum(fill(books["basket"],v,at,budget/n,rule,scale) for v in matrix.values())
        c = sum(fill(books["trend"],v,at,budget/len(trend),rule,scale) for v in trend)
        pending.append((t+TERM,debit+[a,b,c]))
        paired.append(a-b)
    scores = {}
    for k,book in books.items():
        curve = CAPITAL+np.r_[0.,book.pop("delta").cumsum()]
        if curve.min()<=0:
            raise ValueError("Nonpositive equity")
        mid = curve[len(curve)//2]
        scores[k] = dict(**book,curve=curve.tolist(),net=float(curve[-1]/CAPITAL-1),
                         dd=float((1-curve/np.maximum.accumulate(curve)).max()),
                         halves=[float(mid/CAPITAL-1),float(curve[-1]/mid-1)])
    diff = scores["selected"]["net"]-scores["basket"]["net"]
    if not np.isclose(diff*CAPITAL,sum(paired),atol=1e-7):
        raise ArithmeticError("Unbalanced paired outcomes")
    return scores,paired


def compare(matrix,events,start,days,warmup):
    scores,pairs = replay(matrix,events,start,days,1.,warmup)
    stress,_ = replay(matrix,events,start,days,1.5,warmup)
    lower = lower_bound(days)
    bounds = {}
    for k,v in scores.items():
        v["stress"] = stress[k]["net"]
        if k!="selected":
            bounds[k] = lower(stress["selected"]["curve"],stress[k]["curve"])
    a = scores["selected"]
    dates = len({t//DAY for t,*_ in events})
    checks = dict(count=len(events)>=50,dates=dates>=20,drawdown=a["dd"]<=.30,
                  halves=min(a["halves"])>0,stress=a["stress"]>0)
    for k,bound in bounds.items():
        checks[k] = a["net"]>scores[k]["net"] and bound>0
    return dict(scores=scores,bounds=bounds,n=len(events),dates=dates,
                better=sum(d>1e-8 for d in pairs),difference=sum(pairs),
                failed=[k for k,v in checks.items() if not v])
