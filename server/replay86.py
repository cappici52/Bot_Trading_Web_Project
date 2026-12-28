"""Historical candle diagnostic of Phase 35. Never emits live actions."""
from collections import Counter

import pandas as pd

from .archive61 import load
from .planner35 import Bar, DAY, MINUTE, HOUR, SLIP, FEE, WEIGHTS, describe, indicators, price_plan
from .phase69 import DURATIONS
from .rules31 import exit_price

STEP = 5*MINUTE
WINDOWS = {str(year):[f"{year}-04-01",f"{year}-08-01"] for year in (2024,2025)}
STYLES = tuple(DURATIONS)


def aggregate(frame,step):
    grouped = frame.groupby(frame.index//step*step)
    x = grouped.agg(dict(open="first",high="max",low="min",close="last",volume="sum"))
    return [Bar(*row) for row in x.loc[grouped.size()==step//MINUTE].itertuples(name=None)]


def window(frame,start,end):
    a = start-80*DAY
    rows = frame.loc[a:end-1]
    if not rows.index.equals(pd.RangeIndex(a,end,MINUTE)):
        raise ValueError("Incomplete archive including warm-up")
    return rows


def contexts(frame,btc,start,end):
    steps = {"5m":STEP,"15m":15*MINUTE,"1h":HOUR,"4h":4*HOUR,"1d":DAY}
    frames = {k:aggregate(frame,v) for k,v in steps.items()}
    major = aggregate(btc,HOUR)
    previous = None
    for t in range(start,end,STEP):
        parts = {}
        for k,step in steps.items():
            i = (t-frames[k][0].time)//step
            parts[k] = frames[k][i-{"5m":44,"15m":15}.get(k,80):i]
        if previous!=t//HOUR:
            previous = t//HOUR
            h = indicators(parts["1h"]).iloc[-1]
            j = (t-major[0].time)//HOUR
            ref = major[j-49:j]
        yield t,describe(parts,ref,h)


def candidate(c,t):
    p = price_plan(c,c["close"],t)
    # Necessary condition only. Never assert that unavailable gates passed.
    known = sum(WEIGHTS[k] for k,v in p["flags"].items() if v)
    possible = known+sum(WEIGHTS[k] for k in ("news","flow","cost"))
    return dict(**p,style=c["style"],aligned=c["tf"]["5m"] and c["tf"]["15m"],
                possible=possible>=70 and not p["blocks"] and p["rr"]>=1.25)


def profit(p,buy,sell,scale):
    f,s = FEE*scale,SLIP*scale
    return p["units"]*(sell*(1-s)*(1-f)-buy*(1+s)*(1+f))


def follow(p,scans,prices,start,end,*,entry_test=None):
    t = p["created"]+MINUTE
    deadline = p["expires"]
    buy = None
    stop = p["stop"]
    one,two,three = p["targets"]
    while t<end and t<deadline:
        o,h,l,c = prices[(t-start)//MINUTE]
        if buy is None:
            scan = scans[t//STEP*STEP]
            if (scan["blocks"] or scan["style"]!=p["style"] or o<=stop or o>=two):
                return t,"cancel",None
            if (scan["possible"] and scan["aligned"] and
                    (p["zone"][0]<=o<=p["entry"] if entry_test is None else entry_test(t,o,scan))):
                buy = float(o)
                deadline = t+DURATIONS[p["style"]]
                if p["style"]=="day":
                    deadline = min(deadline,((t+7*HOUR)//DAY+1)*DAY-7*HOUR)
            elif l<=stop or h>=two:
                return t+MINUTE,"cancel",None
        if buy is not None:
            sale = exit_price(dict(stop=stop,target=three),o,h,l,c,t+MINUTE,deadline)
            if sale:
                price = float(sale[0])
                return t+MINUTE,"closed",dict(net=profit(p,buy,price,1.),
                    stress=profit(p,buy,price,1.5),gross=profit(p,buy,price,0.),
                    reason=sale[1],date=p["created"]//DAY)
            if h>=one:
                stop = max(stop,float(h)-p["trail"])
        t += MINUTE
    return t,("pending" if buy is not None or deadline>end else "expired"),None


def summarize(log):
    net = [r["net"] for r in log]
    wins = sum(x>0 for x in net)
    return dict(n=len(net),wins=wins,dates=len({r["date"] for r in log}),
                net=sum(net),gross=sum(r["gross"] for r in log),
                stress=sum(r["stress"] for r in log),exits=dict(Counter(r["reason"] for r in log)))


def panel(frame,btc,start,end):
    frame = window(frame,start,end)
    prices = frame.loc[start:end-1,["open","high","low","close"]].to_numpy()
    scans = {t:candidate(c,t) for t,c in contexts(frame,window(btc,start,end),start,end)}
    counts,log = Counter(),[]
    free = start
    for t,p in scans.items():
        if t<free:
            counts["busy"] += 1
        elif not p["possible"]:
            counts["blocked"] += 1
        else:
            free,status,row = follow(p,scans,prices,start,end)
            # No new slot on the same decision tick as cancellation.
            free = max(free+MINUTE if status in ("cancel","expired") else free,t+STEP)
            counts[status] += 1
            if row:
                log.append(dict(**row,style=p["style"]))
    return dict(start=start,end=end,scans=len(scans),counts=dict(counts),
                lowRR=sum(p["rr"]<1.25 for p in scans.values()),
                results={k:summarize([r for r in log if k=="all" or r["style"]==k])
                         for k in ("all",*STYLES)})


def run_symbol(symbol):
    frame = load(symbol)
    btc = frame if symbol=="BTCUSDT" else load("BTCUSDT")
    result = {}
    for key,dates in WINDOWS.items():
        print(symbol,key,flush=True)
        result[key] = panel(frame,btc,*(int(pd.Timestamp(d,tz="UTC").timestamp()*1000) for d in dates))
    return result
