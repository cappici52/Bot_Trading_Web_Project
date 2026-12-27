"""Closed 4h indicators. Each contiguous segment starts its own indicator history."""
import numpy as np
import pandas as pd

from .archive64 import BTC, STEP, history, window
from .exits63 import signals, regimes, outcomes, WIDTH
from .archive63 import PLAN as PRIOR


def wilder(x, n=14):
    result = pd.Series(np.nan,index=x.index)
    valid = x.dropna()
    if len(valid)>=n:
        tail = valid.iloc[n-1:].copy()
        tail.iloc[0] = valid.iloc[:n].mean()
        result.loc[tail.index] = tail.ewm(alpha=1/n,adjust=False).mean()
    return result


def indicators(b):
    up,down = b.high.diff(),-b.low.diff()
    plus = wilder(up.where((up>down)&(up>0),0.).iloc[1:])
    minus = wilder(down.where((down>up)&(down>0),0.).iloc[1:])
    # The common smoothed true range cancels in the DX ratio.
    total = plus+minus
    dx = (100*(plus-minus).abs()/total).mask(total==0,0.)
    vol = b.close.pct_change(fill_method=None).rolling(42).std(ddof=0)
    return b.assign(adx=wilder(dx),vol=vol,median=vol.shift().rolling(84).median())


def segments(x):
    for _,part in x.groupby((x.index.to_series().diff()!=STEP).cumsum()):
        if len(part)>=60*16:
            yield part


def flags(state, adx, vol, median):
    if state not in ("up","down","flat") or not np.isfinite([adx,vol,median]).all():
        raise ValueError("Incomplete signals")
    picks = dict(btc=state!="flat",adx=bool(adx>=25),vol=bool(vol>median))
    return dict(all=True,**picks,combined=all(picks.values()))


def panel(key):
    start,end,assets,_ = window(key)
    state = pd.concat([regimes(signals(x)) for x in segments(history(key,BTC))]).dropna()
    rows = []
    coverage = {}
    hold = PRIOR["hold"]
    for symbol in assets:
        available = 0
        for x in segments(history(key,symbol)):
            b = indicators(signals(x)).dropna()
            prices = x[["open","high","low","close"]].to_numpy()
            valid = b[(b.index>=start)&(b.index+hold*STEP<end)&
                      (b.index+hold*STEP<=x.index[-1]+STEP)&b.index.isin(state.index)]
            available += len(valid)
            for r in valid[valid.buy].itertuples():
                t = int(r.Index)
                accept = flags(state.at[t],r.adx,r.vol,r.median)
                i = x.index.get_loc(t)
                scores = outcomes(prices[i:i+hold],r.atr,r.target)
                if scores:
                    row = scores["mean15"]
                    rows.append(dict(t=t,symbol=symbol,accept=accept,normal=row["normal"],
                                     stress=row["stress"],state=state.at[t]))
        coverage[symbol] = available/len(range(start,end-hold*STEP,WIDTH))
        if not available:
            raise ValueError("No eligible data for "+symbol)
    if not rows:
        raise ValueError("No complete entries")
    return rows,coverage
