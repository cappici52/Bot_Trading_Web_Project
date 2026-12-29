"""Offline, fixed-rule replay of checksum-verified Binance minute history."""
from collections import Counter, defaultdict
import json
from pathlib import Path
import time

import numpy as np
import pandas as pd

from . import archive61
from .meta_history import atomic, execution_lock
from .phase74 import classify
from .plans100 import M, FRAMES, TICK, levels, metrics, advance, outcome, stats

ROOT = Path(__file__).resolve().parents[1]/"data"/"phase100"
START = 1711929600000  # Apr 2024, after three months of warm-up.
END = 1754006400000    # Aug 2025 exclusive
PROTOCOL = dict(version=1,start=START,end=END,ticks=TICK,fee=.001,slip=.0005,spread=.0002,
                latency="next minute open, slippage proxy",history="previously researched")


def candles(a,w):
    x = a[:len(a)//w*w].reshape(-1,w,4)
    return np.column_stack((x[:,0,0],x[:,:,1].max(1),x[:,:,2].min(1),x[:,-1,3]))


def run_frame(a,market,first,frame,tick,*,start=START,kinds=None,raw=False):
    width = FRAMES[frame]
    step = 1 if width==5 else 5
    bars = candles(a,width)
    confirm = candles(a,step)
    features = metrics(*(np.lib.stride_tricks.sliding_window_view(bars[:,i],60) for i in (1,2,3)))
    o,h,l,c = confirm.T
    engulf = (c[1:]-o[1:])*(c[:-1]-o[:-1])<0
    engulf &= (c[1:]-o[:-1])*np.sign(c[1:]-o[1:])>=0
    engulf &= (o[1:]-c[:-1])*np.sign(c[1:]-o[1:])<=0
    triggers = defaultdict(list)
    for j in np.flatnonzero(engulf)+1:
        i = int(j)*step//width*width
        if i+step<=j*step and (j+1)*step<i+width:
            triggers[i,1 if c[j]>o[j] else -1].append(int(j))
    counts,rows,busy = defaultdict(Counter),defaultdict(list),{}
    for i in range(max(first,width*60),len(a)-width+1,width):
        k = i//width-60
        for kind,s,e,r in levels(frame,tick,*(x[k] for x in features)):
            if kinds is not None and kind not in kinds:
                continue
            total = counts[kind]
            total["plans"]+=1
            if i<busy.get(kind,0):
                total["overlap"]+=1
                continue
            touched = (bars[k+60,2]<=e<=bars[k+60,1])
            if touched:
                total["touched"]+=1
            for j in triggers[i,s]:
                if l[j]>e+r*.25 or h[j]<e-r*.25 or s*(c[j]-e)<0:
                    continue
                entry = (j+1)*step
                price = float(a[entry,0])
                if abs(price*(1+s*.0001)-e)<=r*.5:
                    break
            else:
                total["expired"]+=1
                continue
            total["confirmed"]+=1
            p = dict(side=s,level=e,risk=r,stop=e-s*r,hit=0,entered=int(start+(entry-first)*M),
                     fill=price,spread=price*.0002,market=market[i//60])
            end = entry+3*width
            for z in range(entry,min(end,len(a))):
                opening,high,low,close = a[z]
                why = advance(p,high,low,close,z+1==end)
                if why:
                    if why in ("sl","trail"):
                        price = s*min(s*opening,s*p["stop"])
                    elif why=="tp3":
                        price = e+s*3*r
                    else:
                        price = close
                    busy[kind]=z+1
                    rows[kind].append(outcome(p,float(price),float(price)*.0002,
                                              start+(z+1-first)*M,why))
                    break
            else:
                total["incomplete"]+=1
                busy[kind]=len(a)
    if raw:
        return counts,rows
    return {kind:stats(rows[kind],n,100) for kind,n in counts.items()}


def run():
    ROOT.mkdir(parents=True,exist_ok=True)
    with execution_lock(ROOT/"replay"):
        path = ROOT/"protocol.json"
        if path.exists() and json.loads(path.read_text())!=PROTOCOL:
            raise ValueError("Protocol changed")
        atomic(path,PROTOCOL)
        output = {}
        for symbol,tick in TICK.items():
            d = archive61.load(symbol)
            index = pd.RangeIndex(1704067200000,END,M)
            if not d.index.equals(index):
                raise ValueError("Incomplete minute archive: "+symbol)
            a = d[["open","high","low","close"]].to_numpy(dtype=float)
            if symbol=="BTCUSDT":
                hourly = a[59::60,3]
                market = ["missing"]*25+[classify(x[-1]/x[0]-1,np.std(np.diff(x)/x[:-1],ddof=1))
                    for x in np.lib.stride_tricks.sliding_window_view(hourly,25)]
            for frame in FRAMES:
                result = run_frame(a,market,(START-index.start)//M,frame,tick)
                output.update({"/".join((symbol,frame,k)):v for k,v in result.items()})
                print(symbol,frame,sum(v["n"] for v in result.values()),flush=True)
        atomic(ROOT/"history.json",dict(protocol=PROTOCOL,at=int(time.time()*1000),rows=output))


if __name__=="__main__":
    run()
