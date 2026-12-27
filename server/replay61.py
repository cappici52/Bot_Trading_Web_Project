"""Conditional scanner replay. Candle paths are research proxies, never execution quotes."""
import numpy as np
import pandas as pd

from .archive61 import MINUTE

FRAMES = {"5m":5, "15m":15, "1h":60, "4h":240, "1d":1440}
TICKS = {"BTCUSDT":.01, "ETHUSDT":.01, "SOLUSDT":.01}
FEATURES = ["sign","zone","rsi","fraction","body","distance"]
COST = .0015
HOLD = 480


def bars(x,n):
    if n == 1:
        return x
    groups = x.groupby(x.index//(MINUTE*n))
    out = groups.agg(dict(open="first",high="max",low="min",close="last"))
    out = out[groups.size()==n]
    out.index *= MINUTE*n
    return out


def levels(x, n):
    return closed_levels(bars(x,n), n*MINUTE)


def closed_levels(candles, width):
    b = candles.copy()
    prev = b.close.shift()
    delta = b.close-prev
    def smooth(series):
        series = series.copy()
        series.iloc[14] = series.iloc[1:15].mean()
        series.iloc[:14] = np.nan
        return series.ewm(alpha=1/14,adjust=False).mean()
    up, down = smooth(delta.clip(lower=0)), smooth((-delta).clip(lower=0))
    b["rsi"] = (100*up/(up+down)).fillna(50)
    b["atr"] = smooth(np.maximum(prev,b.high)-np.minimum(prev,b.low))
    b["bottom"] = b.low.rolling(15).min()
    b["top"] = b.high.rolling(15).max()
    b.index += width
    return b.dropna()


def outcome(path, entry, sign, risk):
    # Stop first on ambiguous candles. No credit for favorable price gaps.
    protected = False
    breakeven = 2*COST*entry/(1-sign*COST)
    for high, low, close in path:
        best, worst = (high-entry,low-entry) if sign==1 else (entry-low,entry-high)
        stop = breakeven if protected else -risk
        if worst <= stop:
            if protected:
                return 0.
            move = stop
            break
        if best >= 2*risk:
            move = 2*risk
            break
        if best >= risk:
            protected = True
            if worst <= breakeven:
                return 0.
    else:
        move = sign*(close-entry)
    return (move-COST*(2*entry+sign*move))/entry


def replay(x,symbol,n):
    if len(x)<20*n+HOLD:
        return []
    tick = TICKS[symbol]
    step = 1 if n==5 else 5
    c = bars(x,step)
    spans = c.index//(n*MINUTE)*(n*MINUTE)
    b = levels(x,n).reindex(spans)
    b.index = c.index
    end = c.index+step*MINUTE
    # Skip the candle already forming at plan creation, and the expiry boundary.
    valid = (c.index>spans)&(end<spans+n*MINUTE)&(end+HOLD*MINUTE<=x.index[-1]+MINUTE)
    risk = np.maximum(tick,np.floor(b.atr/tick+.5)*tick)
    low = c.low.groupby(spans).cummin()
    high = c.high.groupby(spans).cummax()
    paths = x[["high","low","close"]].to_numpy()
    prices = x.open.to_numpy()
    rows = []
    for sign, anchor in ((1,b.bottom),(-1,b.top)):
        engulf = ((sign*(c.close-c.open)>0)&(sign*(c.close.shift()-c.open.shift())<0)
                  &(sign*(c.close-c.open.shift())>=0)&(sign*(c.open-c.close.shift())<=0))
        for zone in (1,2):
            raw = anchor+sign*np.maximum(tick,b.atr/2) if zone==1 else anchor
            level = np.floor(raw/tick+.5)*tick
            active = (low>level-risk) if sign==1 else (high<level+risk)
            match = (valid & engulf & active & (level>2*risk) &
                     (sign*((b.bottom+b.top)/2-level)>0)&(sign*(c.close-level)>=0)&
                     (c.low<=level+.25*risk)&(c.high>=level-.25*risk))
            positions = np.flatnonzero(match)
            positions = positions[~spans[positions].duplicated()]
            for j in positions:
                i = int((end[j]-x.index[0])//MINUTE)
                price = float(prices[i])
                r, entry = float(risk.iloc[j]), float(level.iloc[j])
                if abs(price-entry)>r/2 or r<=price*2*COST:
                    continue
                a = b.iloc[j]
                net = outcome(paths[i:i+HOLD],price,sign,r)
                rows.append(dict(symbol=symbol,anchor=int(spans[j]),entry=int(end[j]),
                                 sign=sign,zone=zone,rsi=float(a.rsi),fraction=r/entry,
                                 body=sign*(a.close-a.open)/r,distance=sign*(a.close-entry)/r,
                                 net=float(net),win=int(net>0)))
    return rows


def examples(x,symbol):
    parts = [x.iloc[a:b] for a,b in zip(
        np.r_[0,np.flatnonzero(np.diff(x.index)!=MINUTE)+1],
        np.r_[np.flatnonzero(np.diff(x.index)!=MINUTE)+1,len(x)])]
    return {key:[row for part in parts for row in replay(part,symbol,n)] for key,n in FRAMES.items()}
