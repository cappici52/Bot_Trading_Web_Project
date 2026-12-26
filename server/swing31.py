"""Research only. Binance daily volume is turnover in quote currency (USDT)."""
import numpy as np
import pandas as pd
from .sources27 import ROOT as PRIOR, EXPLORE, BLIND, DAY, START, FIRST, END, bars, verify_cutoff

ROOT = PRIOR.parent/"phase31"
DATES = pd.RangeIndex(START,END+DAY,DAY)
COLUMNS = ["open","high","low","close","volume","buy"]


def validate(frame):
    if not frame.index.equals(DATES) or list(frame.columns)!=COLUMNS:
        raise ValueError("Incomplete daily archive")
    x = frame
    if not (np.isfinite(x.to_numpy()).all() and (x.low>0).all() and
            x.open.between(x.low,x.high).all() and x.close.between(x.low,x.high).all()
            and (x.volume>0).all() and x.buy.between(0,x.volume).all()):
        raise ValueError("Invalid daily archive")
    return x


def liquid(volume):
    median = volume.rolling(30).median()
    return (median>=5_000_000)&(median.rank(axis=1,ascending=False,method="first")<=10)


def panel(names):
    verify_cutoff()
    frames = {s:validate(bars(s)) for s in names}
    return {k:pd.DataFrame({s:x[k] for s,x in frames.items()}) for k in COLUMNS}


if __name__=="__main__":
    for names in (EXPLORE,BLIND):
        x = panel(names)
        mask = liquid(x["volume"]).loc[FIRST:]
        print(len(names),len(x["close"]),mask.any().sum(),mask.sum(axis=1).median())
