"""Frozen price levels with independent simulated long exits on historical OHLC."""
import math
import numpy as np
import pandas as pd

from .archive88 import RULES
from .replay86 import DAY, MINUTE, DURATIONS, FEE, SLIP, profit
from .rules31 import exit_price

QUARTER = 15*MINUTE


def signals(frame,start,end):
    """Index by the first open after a fully completed quarter hour."""
    first = start-15*QUARTER
    data = frame.loc[first:end-1]
    if not data.index.equals(pd.RangeIndex(first,end,MINUTE)):
        raise ValueError("Incomplete exit evidence")
    grouped = data.groupby(data.index//QUARTER*QUARTER)
    bars = grouped.agg(dict(high="max",low="min",close="last"))
    close = bars.close
    prev = close.shift()
    tr = np.maximum(bars.high,prev)-np.minimum(bars.low,prev)
    atr = tr.rolling(14).mean()
    falling = close.rolling(5).mean()<=close.rolling(14).mean()
    return {int(t)+QUARTER:(float(a),bool(d)) for t,a,d in zip(bars.index,atr,falling)
            if start<=t+QUARTER<end}


def finish(p,buy,sales,reason,t):
    if not math.isclose(sum(w for w,_ in sales),1.):
        raise ValueError("Unbalanced sale")
    sell = sum(w*price for w,price in sales)
    return dict(net=profit(p,buy,sell,1.),stress=profit(p,buy,sell,1.5),
                gross=profit(p,buy,sell,0.),reason=reason,date=p["created"]//DAY,
                legs=len(sales))


def simulate(rule,p,at,prices,start,end,ind):
    if rule not in RULES:
        raise ValueError("Unknown exit")
    buy = float(prices[(at-start)//MINUTE,0])
    if not p["zone"][0]<=buy<=p["entry"]:
        raise ValueError("Entry outside frozen zone")
    deadline = at+DURATIONS[p["style"]]
    if p["style"]=="day":
        deadline = min(deadline,((at+7*60*MINUTE)//DAY+1)*DAY-7*60*MINUTE)
    one,two,three = p["targets"]
    stop = p["stop"]
    target = {"base":three,"fixed":two,"even":three,
              "resistance":p["resistance"] if p["resistance"]>buy else two}.get(rule,math.inf)
    peak = buy
    sales = []
    for t in range(at,min(deadline,end),MINUTE):
        o,h,l,c = map(float,prices[(t-start)//MINUTE])
        if rule=="trend" and t>at and t%QUARTER==0 and ind[t][1] and o>stop:
            return finish(p,buy,[(1.,o)],"trend",t-at)
        if rule=="split":
            # Opening gaps precede intrabar moves. Stop wins ambiguous intrabar touches.
            while len(sales)<3 and o>=p["targets"][len(sales)]:
                sales.append((1/3,o))
            if len(sales)==3:
                return finish(p,buy,sales,"target",t-at)
            if l<=stop:
                sales.append(((3-len(sales))/3,min(stop,o)))
                return finish(p,buy,sales,"stop",t-at)
            while len(sales)<3 and h>=p["targets"][len(sales)]:
                sales.append((1/3,p["targets"][len(sales)]))
            if len(sales)==3:
                return finish(p,buy,sales,"target",t-at)
            if t+MINUTE>=deadline:
                sales.append(((3-len(sales))/3,c))
                return finish(p,buy,sales,"timeout",t-at)
            continue
        sale = exit_price(dict(stop=stop,target=target),o,h,l,c,t+MINUTE,deadline)
        if sale:
            return finish(p,buy,[(1.,sale[0])],sale[1],t-at)
        peak = max(peak,h)
        # Updates become effective on the next minute, never on the triggering bar.
        if rule=="base" and h>=one:
            stop = max(stop,h-p["trail"])
        elif rule=="even" and peak>=one:
            stop = max(stop,buy*(1+FEE)*(1+SLIP)/((1-FEE)*(1-SLIP)))
        elif rule=="atr" and peak>=one:
            stop = max(stop,peak-2*ind[t//QUARTER*QUARTER][0])
    return None


def replay(panel,frame):
    start,end = panel["start"],panel["end"]
    ind = signals(frame,start,end)
    prices = frame.loc[start:end-1,["open","high","low","close"]].to_numpy()
    rows = []
    for e in panel["entries"]:
        p = e["plan"]
        outcomes = {k:simulate(k,p,e["at"],prices,start,end,ind) for k in RULES}
        base = outcomes["base"]
        if (base is None)!=(e["result"] is None) or (base and any(
                base[k]!=v for k,v in e["result"].items())):
            raise ValueError("Original sell mismatch")
        rows.append(dict(at=e["at"],style=p["style"],outcomes=outcomes))
    return rows
