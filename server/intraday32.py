"""Phase 32 uses only the historical Phase 18 research partition."""
from contextlib import closing
import numpy as np
import pandas as pd
from .edge_history import ROOT as SOURCE, LIMIT, SYMBOLS, frames, open_readonly, verify_cutoff
from .horizons import MINUTE, DAY

ROOT = SOURCE.parent/"phase32"
STEP = 5*MINUTE
OFFSET = 7*60*MINUTE
START = LIMIT-365*DAY
FIRST = START+1*DAY-OFFSET
END = LIMIT-OFFSET
EVALUATE = FIRST+64*DAY
COLUMNS = ["open","high","low","close","volume","buy"]


def validate(x):
    if (not x.index.equals(pd.RangeIndex(START,LIMIT,STEP)) or list(x.columns)!=COLUMNS
            or not np.isfinite(x.to_numpy()).all() or not (x.low>0).all()
            or not x.open.between(x.low,x.high).all() or not x.close.between(x.low,x.high).all()
            or not (x.volume>0).all() or not x.buy.between(0,x.volume).all()):
        raise ValueError("Invalid or incomplete Phase 18 research archive")
    return x.loc[FIRST:END-STEP].copy()


def history():
    verify_cutoff()
    with closing(open_readonly(SOURCE/"history.sqlite3")) as db:
        data = frames(db,"B")
    return {s:validate(data[s]) for s in SYMBOLS}


def closed(x,minutes):
    """Index each aggregate at its availability time, never its open."""
    step = minutes*MINUTE
    if minutes not in (5,15,60,240,1440):
        raise ValueError("Unsupported timeframe")
    labels = ((x.index+OFFSET)//step+1)*step-OFFSET
    groups = x.groupby(labels)
    bars = groups.agg(dict(open="first",high="max",low="min",close="last",volume="sum",buy="sum"))
    return bars.loc[groups.size()==step//STEP]


def profile(x):
    # Base volume attributed to typical price in 24 equal-width bins per prior session.
    def point(day):
        p = (day.high+day.low+day.close)/3
        if p.max()==p.min():
            return float(p.iloc[0])
        volume,edges = np.histogram(p,bins=24,weights=day.volume)
        i = int(volume.argmax())
        return float((edges[i]+edges[i+1])/2)
    groups = x.groupby(((x.index+OFFSET)//DAY+1)*DAY-OFFSET)
    return pd.Series({t:point(day) for t,day in groups if len(day)==DAY//STEP})


if __name__=="__main__":
    for symbol,x in history().items():
        print(symbol,len(x),len(closed(x,1440)),len(profile(x)))
