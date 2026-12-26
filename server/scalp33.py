"""Cost feasibility only. Historical samples are not live orders or fill evidence."""
from collections import defaultdict
from decimal import Decimal
import logging
import sqlite3
from statistics import fmean,median
import numpy as np

from .micro33 import DATA,SYMBOLS,DAY,inputs,latency
from .depth20 import SIZES,walk
from .engine import now_ms

HORIZONS = (1,3,5)
FEE = .001
MODES = ("all","book","flow","both")


def passes(row,mode):
    book = row["book"]>=.20
    flow = row["flow"] is not None and row["flow"]>=.20
    return dict(all=True,book=book,flow=flow,both=book and flow)[mode]


def measure(entry,exit,size):
    # Quantity derived from observed ask. Never extrapolate beyond displayed levels.
    qty = Decimal(size)/entry["sides"][0][0][0]
    buy = walk(entry["sides"][0],qty)
    sell = walk(exit["sides"][1],qty)
    if buy is None or sell is None:
        return None
    ratio = float(sell/buy)
    mid = float(exit["mid"]/entry["mid"])
    def net(fee):
        return (ratio*(1-fee)/(1+fee)-1)*10000
    return dict(gross=(mid-1)*10000,book=(ratio-1)*10000,net=net(FEE),stress=net(1.5*FEE))


def summarize(rows,rejected):
    if not rows:
        return dict(n=0,rejected=rejected)
    daily = defaultdict(list)
    for t,x in rows:
        daily[(t+7*3600000)//DAY].append(x["net"])
    values = [x["net"] for _,x in rows]
    means = [fmean(x) for x in daily.values()]
    result = {k:fmean(x[k] for _,x in rows) for k in ("gross","book","net","stress")}
    # Equal day weights avoid treating correlated events as independent trials.
    ci = None
    if len(means)>=5:
        draw = np.random.default_rng(33).choice(means,size=(5000,len(means))).mean(axis=1)
        ci = [float(v) for v in np.quantile(draw,[.025,.975])]
    return dict(result,n=len(rows),rejected=rejected,wins=sum(v>0 for v in values),
                median=median(values),days=len(means),positive=sum(v>0 for v in means),
                dayMean=fmean(means),ci=ci)


def compare(samples,size,h):
    selected = {k:[] for k in MODES}
    free = dict.fromkeys(MODES,0)
    rejected = dict.fromkeys(MODES,0)
    for i in range(len(samples)-h-1):
        signal,entry,exit = samples[i],samples[i+1],samples[i+h+1]
        if signal["segment"]!=exit["segment"]:
            continue
        modes = [k for k in MODES if i>=free[k] and passes(signal,k)]
        if not modes:
            continue
        metrics = measure(entry,exit,size)
        for k in modes:
            free[k] = i+h+1
            if metrics is None:
                rejected[k] += 1
            else:
                selected[k].append((entry["at"],metrics))
    return {k:summarize(selected[k],rejected[k]) for k in MODES}


def audit(base,s,at):
    samples,bad,gaps = inputs(base,s,at)
    if not samples:
        return None
    latest = samples[-1]["at"]
    count = len(samples)
    paired = sum(x["flow"] is not None for x in samples)
    sizes = {}
    for size in SIZES:
        try:
            probes = latency(base,s,at,size)
        except (sqlite3.Error,OSError):
            probes = None
        sizes[str(size)] = dict(probes=probes,windows={str(h):compare(samples,size,h) for h in HORIZONS})
    primary = sizes["1000"]["windows"]["1"]["both"]
    tests = dict(current=at-latest<=180000,paired=paired>=.95*count,observations=primary["n"]>=300,
                 days=primary.get("days",0)>=5,depth=not primary["rejected"],
                 costs=primary.get("net",0)>0,stress=primary.get("stress",0)>0,
                 lower=bool(primary.get("ci") and primary["ci"][0]>0),
                 probes=bool(sizes["1000"]["probes"]))
    return dict(n=count,first=samples[0]["at"],last=latest,paired=paired,invalid=bad,gaps=gaps,
                spread=median(x["spread"] for x in samples),sizes=sizes,
                failed=[k for k,v in tests.items() if not v])


def report(base=DATA):
    at = now_ms()
    rows = {}
    for s in SYMBOLS:
        try:
            rows[s] = audit(base,s,at)
        except (OSError,sqlite3.Error,ValueError):
            logging.exception("Phase 33 history unavailable for %s",s)
            rows[s] = None
    return dict(at=at,rows=rows,review=all(x and not x["failed"] for x in rows.values()))


if __name__=="__main__":
    data = report()
    for s,x in data["rows"].items():
        if x:
            print(s,x["n"],x["paired"],x["failed"])
            for h,r in x["sizes"]["1000"]["windows"].items():
                print(h,r["both"])
        else:
            print(s,"unavailable")
