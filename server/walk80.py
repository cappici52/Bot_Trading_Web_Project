"""Expanding monthly fits and descriptive diagnostics on Phase 79 signals."""
import numpy as np
import pandas as pd

from .features79 import TERM, MINUTE, auc, fit, score
from .exits73 import DAY

STATES = ("up","flat","down","missing")


def market(closes, entry):
    # Daily index denotes UTC open. The current UTC day cannot enter either endpoint.
    stop = (entry-MINUTE)//DAY*DAY
    values = closes.reindex(pd.RangeIndex(stop-8*DAY,stop,DAY)).to_numpy()
    if not np.isfinite(values).all() or (values<=0).any():
        return "missing"
    if values[-1]>=values[0]*1.03:
        return "up"
    return "down" if values[-1]<=values[0]*.97 else "flat"


def train_at(history,boundary):
    # Never allow even an early exit to shorten the full seven-day embargo.
    eligible = [r for r in history if r["t"]+TERM<boundary and r["x"] is not None]
    return fit(eligible,boundary),len(eligible)


def drift(rows,fixed):
    x = [r["x"] for r in rows if r["x"] is not None]
    if not x:
        return None
    return ((np.mean(x,axis=0)-fixed["mean"])/fixed["sd"]).tolist()


def metrics(rows,key,rate):
    valid = [r for r in rows if r[key] is not None]
    kept = [r for r in valid if r[key+"Keep"]]
    delta = []
    for r in valid:
        actual = float(r["net"]>.10)
        probability = 1/(1+np.exp(-np.clip(r[key],-35,35)))
        delta.append((probability-actual)**2-(rate-actual)**2)
    return dict(auc=auc([dict(score=r[key],net=r["net"]) for r in valid]),
                error=float(np.mean(delta)) if delta else None,
                kept=len(kept),hits=sum(r["net"]>.10 for r in kept),
                avg=float(np.mean([r["net"] for r in kept])) if kept else None)


def describe(rows,fixed,rate):
    return dict(n=len(rows),big=sum(r["net"]>.10 for r in rows),shift=drift(rows,fixed),
                fixed=metrics(rows,"fixed",rate),walk=metrics(rows,"walk",rate))


def monthly(rows,history,start,end,fixed,rate):
    first = pd.Timestamp(start,unit="ms",tz="UTC").replace(day=1)
    last = pd.Timestamp(end,unit="ms",tz="UTC")
    months = []
    for date in pd.date_range(first,last,freq="MS",inclusive="left"):
        left = int(date.timestamp()*1000)
        right = int((date+pd.DateOffset(months=1)).timestamp()*1000)
        model,n = train_at(history,left)
        subset = [r for r in rows if max(start,left)<=r["t"]<min(end,right)]
        for r in subset:
            for key,m in (("fixed",fixed),("walk",model)):
                r[key] = score(m,r["x"])
                r[key+"Keep"] = r[key] is not None and r[key]>=m["cut"]
        months.append(dict(month=date.strftime("%Y-%m"),train=n,cut=model["cut"],
                           **describe(subset,fixed,rate)))
    if sum(m["n"] for m in months)!=len(rows):
        raise ValueError("Entries outside evaluation")
    return months


def association(months,key):
    pairs = [(np.mean(np.abs(m["shift"])),m[key]["error"]) for m in months
             if m["shift"] is not None and m[key]["error"] is not None]
    if len(pairs)<3:
        return None
    x,y = np.array(pairs).T
    if min(np.std(x),np.std(y))<1e-12:
        return None
    return float(np.corrcoef(x,y)[0,1])
