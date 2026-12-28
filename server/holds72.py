"""Matched forward paths for Phase 71 signals. Historical data only."""
import numpy as np
import pandas as pd

from .patterns71 import GRID, HOUR, MINUTE, net, samples

HOLDS = (1, 4, 12, 24, 72, 168)


def outcomes(frame, symbol, start, end):
    """Exclude the exit candle's range, include its executable opening reference."""
    x = samples(frame, symbol, start, end)
    longest = HOLDS[-1]
    x = x.loc[x.index < end-longest*HOUR, GRID].copy()
    idx = pd.RangeIndex(start, end, MINUTE)
    bars = frame.reindex(idx)[["open","high","low"]]
    entry = x.index + MINUTE
    buy = bars.open.reindex(entry).to_numpy()
    # Each block starts at :01, including :00 of the next clock hour.
    blocks = bars.iloc[1:].groupby((bars.index[1:]-MINUTE)//HOUR*HOUR)
    hourly = blocks.agg({"high":"max","low":"min"})
    complete = blocks.count().eq(60).all(axis=1)
    hourly.loc[~complete] = np.nan
    for h in HOLDS:
        last = bars.open.reindex(entry+h*HOUR).to_numpy()
        gross = last/buy-1
        end_blocks = x.index+(h-1)*HOUR
        high = hourly.high.rolling(h).max().reindex(end_blocks).to_numpy()
        low = hourly.low.rolling(h).min().reindex(end_blocks).to_numpy()
        x[f"gross{h}"] = gross
        x[f"net{h}"] = net(gross)
        x[f"stress{h}"] = net(gross,1.5)
        x[f"mfe{h}"] = np.maximum(high,last)/buy-1
        x[f"mae{h}"] = np.minimum(low,last)/buy-1
    x["symbol"] = symbol
    return x.dropna()


def disjoint(times, symbols, h):
    """First entry wins within each symbol. A new entry may coincide with exit."""
    busy = {}
    keep = np.zeros(len(times), dtype=bool)
    for i,(t,s) in enumerate(zip(times,symbols,strict=True)):
        if t >= busy.get(s,t):
            keep[i] = True
            busy[s] = t+h*HOUR
    return keep


def stats(x,h):
    if x.empty:
        return dict(n=0, wins=0, gross=None, normal=None, stress=None, hour=None,
                    mfe=None, mae=None, best=None, worst=None)
    moves = x[f"net{h}"]
    return dict(n=len(x), wins=int((moves>0).sum()), gross=float(x[f"gross{h}"].mean()),
                normal=float(moves.mean()), stress=float(x[f"stress{h}"].mean()),
                hour=float(x.net1.mean()), mfe=float(x[f"mfe{h}"].median()),
                mae=float(x[f"mae{h}"].median()), best=float(x[f"mfe{h}"].max()),
                worst=float(x[f"mae{h}"].min()))
