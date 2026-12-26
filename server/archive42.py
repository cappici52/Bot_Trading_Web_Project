"""Public Binance Spot daily history. No provider orders or live quotes."""
import httpx
import numpy as np
import pandas as pd
from .archive24 import parse
from .catalog24 import get
from .meta_history import atomic
from .confirm19 import read
from .edge_history import verify_cutoff, LIMIT
from .runtime import execution_lock
from .protocol42 import ROOT, WINDOWS, calendar, register, DAY


def validated(rows,dates):
    x = pd.DataFrame(rows,columns="t open high low close volume buy".split()).set_index("t")
    if (not x.index.equals(dates) or not np.isfinite(x.to_numpy()).all() or
            not (x.low>0).all() or not x.open.between(x.low,x.high).all() or
            not x.close.between(x.low,x.high).all() or not (x.volume>0).all() or
            not x.buy.between(0,x.volume).all()):
        raise ValueError("Incomplete archive")
    return x


def inputs(panel,client=None):
    dates,names = calendar(panel)
    span = pd.RangeIndex(dates[0]-210*DAY,dates[-1]+DAY,DAY)
    if span[-1]>=LIMIT or len(span)>1000:
        raise ValueError("Protected dates or oversized request")
    data = {}
    for s in names:
        path = ROOT/f"{span[0]}-{span[-1]}-{s}.json"
        rows = read(path)
        if rows is None:
            if client is None:
                raise FileNotFoundError(path)
            raw = get(client,"klines",symbol=s,interval="1d",startTime=span[0],
                      endTime=span[-1]+DAY-1,limit=1000)
            rows = [parse(r,span[0],span[-1]+DAY) for r in raw]
            validated(rows,span)
            atomic(path,rows)
        data[s] = validated(rows,span)
    return tuple(pd.DataFrame({s:x[k] for s,x in data.items()}) for k in ("open","close","volume"))


def prepare():
    verify_cutoff()
    with execution_lock(ROOT/"archive"),httpx.Client(timeout=30) as client:
        register()
        for panel in WINDOWS:
            print(panel,inputs(panel,client)[0].shape,flush=True)


if __name__=="__main__":
    prepare()
