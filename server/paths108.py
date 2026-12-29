"""Derive private, checksum-verified candidate paths. No final coins during development."""
from concurrent.futures import ProcessPoolExecutor
import json
import time

import numpy as np
import pandas as pd

from .archive61 import checked
from .archive108 import FINAL, MONTHS, PLAN, ROOT, TICKS, location, register
from .backtest100 import candles, run_frame
from .meta_history import execution_lock
from .phase74 import classify
from .phase101 import segments
from .phase104 import LENGTH, retest, simulate
from .plans100 import DAY, M, levels, metrics

BEGIN=1514764800000
END=1754006400000


def load(s):
    files=[(location(s,m),m) for m in MONTHS if location(s,m).exists()]
    if not files:
        raise ValueError("No archive for "+s)
    return pd.concat([checked(path,m) for path,m in files],verify_integrity=True)


def regimes(frame):
    closes=frame.close.reindex(pd.RangeIndex(BEGIN,END,M)).to_numpy()[59::60]
    windows=np.lib.stride_tricks.sliding_window_view(closes,25)
    changes=windows[:,-1]/windows[:,0]-1
    sigma=np.std(np.diff(windows)/windows[:,:-1],axis=1,ddof=1)
    return ["missing"]*25+[classify(x,y) for x,y in zip(changes,sigma)]


def init(states):
    global _states
    _states=states


def paths(frame,tick,states):
    finished=[]
    rows=[]
    for begin,end in segments(frame):
        if end-begin<61*DAY:
            continue
        a=frame.loc[begin:end-1,["open","high","low","close"]].to_numpy(dtype=float)
        hourly=states[(begin-BEGIN)//(60*M):(end-BEGIN)//(60*M)]
        _,original=run_frame(a,hourly,0,"1d",tick,start=begin,kinds=["BREAKOUT"],raw=True)
        daily=candles(a,1440)
        for trade in original["BREAKOUT"]:
            i=(trade["start"]-begin)//M
            day=i//1440
            warm=sum(t<=begin+day*DAY for t in finished)>=PLAN["warmup"]
            finished.append(trade["end"])
            if not warm or (day+1)*1440+LENGTH>len(a) or trade["market"]=="missing":
                continue
            _,h,l,c=daily[day-60:day].T
            _,_,e,r=next(x for x in levels("1d",tick,*metrics(h,l,c)) if x[0]=="BREAKOUT")
            for kind,j in (("break",i),("retest",retest(a,i,e,r))):
                if j is None:
                    continue
                result=simulate(a,j,e,r,begin,trade["market"],2)
                rows.append(dict(result,kind=kind,entry=float(a[j,0]),stop=e-r,
                                 marks=a[j:(result["end"]-begin)//M,3].copy()))
    return rows


def prepare(s):
    frame=load(s)
    rows=paths(frame,TICKS[s],_states)
    closes=frame.close.loc[frame.index%DAY==DAY-M]
    daily={str(i+M):v for i,v in closes.items()}
    arrays={str(i):r.pop("marks") for i,r in enumerate(rows)}
    meta=dict(plan=PLAN,symbol=s,rows=rows,daily=daily,minutes=len(frame),
              start=int(frame.index[0]),end=int(frame.index[-1])+M)
    tmp=ROOT/(s+".tmp.npz")
    np.savez_compressed(tmp,**arrays,meta=json.dumps(meta,allow_nan=False))
    tmp.replace(ROOT/(s+".npz"))
    return s


def run(wait=False):
    register()
    with execution_lock(ROOT/"development"):
        states=regimes(load("BTCUSDT"))
        with ProcessPoolExecutor(2,initializer=init,initargs=(states,)) as pool:
            while True:
                todo=[s for s in TICKS if s not in FINAL and not (ROOT/(s+".npz")).exists()]
                if not todo:
                    return
                ready=[s for s in todo if (ROOT/(s+".ready")).exists()]
                for s in pool.map(prepare,ready):
                    print(s,flush=True)
                if not ready:
                    if not wait:
                        raise ValueError("Complete server.archive108 first")
                    time.sleep(8)


if __name__=="__main__":
    import sys
    run("--wait" in sys.argv)
