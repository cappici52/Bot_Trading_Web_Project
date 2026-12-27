"""Stability diagnostics on completed exposure episodes and daily liquidation marks."""
import math
import numpy as np

from .archive52 import DESIGN
from .rules46 import PROTOCOL
from .rules49 import CAPITAL
from .rules50 import TARGETS, simulate
from .score51 import lower


def volatility(bars,t,hour):
    # At noon UTC use 169 consecutive closes ending at 11:00 UTC.
    closes = [bars[t-i*hour][1] for i in range(DESIGN["lookback"]+2,1,-1)]
    if not all(0<x<math.inf for x in closes):
        raise ValueError("Invalid close")
    return float(np.std(np.diff(np.log(closes)),ddof=1)*math.sqrt(365*24))


def limit(row):
    vol = row["vol"]
    if not 0<=vol<math.inf:
        raise ValueError("Invalid volatility")
    return min(1.,DESIGN["annualTarget"]/vol) if vol else 1.


def episodes(series):
    # Partial rebalances belong to the same position. Exit fees are already reserved.
    positions = []
    factor = None
    for s in [*series,None]:
        if s is None or s["weight"]==0:
            if factor is not None:
                positions.append(factor-1)
                factor = None
            continue
        factor = (1. if factor is None else factor)*(1+s["daily"])
    positive = sorted([x for x in positions if x>0],reverse=True)
    best = positive[:DESIGN["top"]]
    total = math.prod(1+x for x in positions)
    return dict(count=len(positions),wins=len(positive),
                share=sum(best)/sum(positive) if best else None,
                without=total/math.prod(1+x for x in best)-1,net=total-1)


def drawdown(series):
    points = [(0,float(CAPITAL))]+[(i+1,s["nav"]) for i,s in enumerate(series) if s]
    peak = points[0]
    worst = dict(dd=0.,peak=None,trough=None,recovered=None)
    for i,value in points:
        if value>=peak[1]:
            peak = i,value
        gap = value/peak[1]-1
        if gap<worst["dd"]:
            worst = dict(dd=gap,peak=peak[0],trough=i,recovered=None)
        elif worst["trough"] is not None and worst["recovered"] is None and gap==0:
            worst["recovered"] = i
    return worst


def analyze(rows,coin,scaled):
    option = limit if scaled else None
    series,stats = simulate(rows,PROTOCOL["cost"],target_limit=option)
    stats["stress"] = simulate(rows,PROTOCOL["stress"],target_limit=option)[1]["net"]
    stats.update(drawdown(series))
    pos = episodes(series)
    if not math.isclose(pos.pop("net"),stats["net"],abs_tol=1e-9):
        raise ValueError("Position returns do not reconcile")
    daily = np.array([s["daily"] if s else np.nan for s in series])
    if not np.array_equal(np.isnan(daily),np.isnan(coin)):
        raise ValueError("Mismatched dates")
    states = {}
    for key in TARGETS:
        mask = np.array([bool(s and s["state"]==key) for s in series])
        states[key] = dict(n=int(mask.sum()),mean=float(daily[mask].mean()) if mask.any() else None,
                           hold=float(coin[mask].mean()) if mask.any() else None,
                           excess=float((np.log1p(daily[mask])-np.log1p(coin[mask])).sum()))
    halves = [float(np.nanprod(1+part)-1) if np.isfinite(part).any() else None
              for part in np.array_split(daily,2)]
    return dict(**stats,**pos,halves=halves,states=states,
                exposure=float(np.mean([s["weight"] for s in series if s]))),daily


def assess(base,scaled,hold,coverage,bounds):
    errors = []
    if coverage<DESIGN["coverage"]:
        errors.append("coverage")
    if scaled["dd"]<-.30 or scaled["dd"]<=base["dd"]:
        errors.append("dd")
    if scaled["without"]<=0:
        errors.append("top")
    for key in ("net","stress"):
        if scaled[key]<=max(base[key],hold[key]):
            errors.append(key)
    for key in ("base","hold"):
        if bounds[key] is None or not bounds[key]>0:
            errors.append(key)
    return errors


def evaluate(rows,hold,coin,validation):
    base,original = analyze(rows,coin,False)
    scaled,adjusted = analyze(rows,coin,True)
    n = int(np.isfinite(coin).sum())
    bounds = dict(base=lower(adjusted-original),hold=lower(adjusted-coin)) if validation else {}
    return dict(n=n,total=len(rows),hold=hold,base=base,scaled=scaled,bounds=bounds,
                failures=assess(base,scaled,hold,n/len(rows),bounds) if validation else [])
