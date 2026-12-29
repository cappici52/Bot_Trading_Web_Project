"""Time-separated replay for daily breakouts and swing scenarios."""
from collections import Counter, defaultdict
from datetime import datetime, timezone

import numpy as np
import pandas as pd

from .archive101 import PLAN, ROOT, TICKS, MONTHS, location, register
from .archive61 import checked
from .backtest100 import run_frame
from .meta_history import atomic, execution_lock, now_ms
from .phase74 import classify
from .plans100 import stats, M, DAY, FRAMES

START = int(pd.Timestamp(PLAN["start"],tz="UTC").timestamp()*1000)
SPLIT = int(pd.Timestamp("2024-04-01",tz="UTC").timestamp()*1000)


def load(symbol,locate=location):
    return pd.concat([checked(locate(symbol,m),m) for m in MONTHS],verify_integrity=True)


def segments(frame):
    # A partial UTC day cannot contribute a synthetic candle or a path across a gap.
    days = frame.index.to_numpy()//DAY
    unique,counts = np.unique(days,return_counts=True)
    good = unique[counts==1440]
    for group in np.split(good,np.flatnonzero(np.diff(good)!=1)+1):
        if len(group):
            yield int(group[0]*DAY),int((group[-1]+1)*DAY)


def analyze(frame,btc,tick,*,plan=PLAN,retain=None):
    counts,paths = defaultdict(Counter),defaultdict(list)
    complete = 0
    for begin,end in segments(frame):
        if end<=START:
            continue
        complete += (end-max(begin,START))//DAY
        raw = frame.loc[begin:end-1,["open","high","low","close"]].to_numpy(dtype=float)
        times = pd.RangeIndex(begin,end,60*M)
        market = btc.reindex(times,fill_value="missing").to_numpy()
        first = max(0,(START-begin)//M)
        for name,kinds in plan["frames"].items():
            if len(raw)<FRAMES[name]*61:
                continue
            n,rows = run_frame(raw,market,first,name,tick,start=begin+first*M,kinds=kinds,raw=True)
            for k in kinds:
                key = name+"/"+k
                counts[key].update(n[k])
                paths[key].extend(rows[k])
    result = {}
    for key,rows in paths.items():
        if retain is not None:
            retain[key]=rows
        report = stats(rows,counts[key],100,family=plan["family"])
        def slice_result(part):
            return dict(n=len(part),mean=sum(x["net"] for x in part)/len(part) if part else None)
        report["years"] = {y:slice_result([x for x in rows if
            str(datetime.fromtimestamp(x["start"]/1000,timezone.utc).year)==y]) for y in PLAN["segments"]}
        report["earlier"] = slice_result([x for x in rows if x["end"]<=SPLIT])
        report["recent"] = slice_result([x for x in rows if x["start"]>=SPLIT])
        report["stable"] = report["qualified"] and all(v["n"]>=10 and v["mean"]>0
                                                     for v in report["years"].values())
        result[key]=report
    return dict(days=complete,rows=result)


def regimes(btc):
    prices = btc.close.reindex(pd.RangeIndex(MONTHS[0].value//1000000,
                              int(pd.Timestamp(PLAN["end"],tz="UTC").timestamp()*1000),M))
    closes = prices.to_numpy()[59::60]
    states = ["missing"]*25+[classify(x[-1]/x[0]-1,np.std(np.diff(x)/x[:-1],ddof=1))
                               for x in np.lib.stride_tricks.sliding_window_view(closes,25)]
    return pd.Series(states[:-1],index=prices.index[::60])


def run():
    register()
    with execution_lock(ROOT/"research"):
        btc = load("BTCUSDT")
        market = regimes(btc)
        output = {}
        for s,tick in TICKS.items():
            output[s] = analyze(btc if s=="BTCUSDT" else load(s),market,tick)
            print(s,output[s]["days"],flush=True)
        atomic(ROOT/"report.json",dict(plan=PLAN,at=now_ms(),symbols=output))


if __name__=="__main__":
    run()
