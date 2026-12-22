"""Long-only signals at a candle close. All channel levels exclude that candle."""
import numpy as np
import pandas as pd

RULES = ("trend","pullback","breakout","retest","reversion","momentum",
         "squeeze","vwap","sweep","volume","donchian","relative")
PERIODS = (20,40)


def indicators(b,n):
    c,h,l,v = b.close,b.high,b.low,b.volume
    prior = c.shift()
    avg = c.rolling(n).mean()
    dev = c.rolling(n).std()
    tr = pd.concat([h-l,(h-prior).abs(),(l-prior).abs()],axis=1).max(axis=1)
    atr = tr.rolling(14).mean()
    high,low = h.shift().rolling(n).max(),l.shift().rolling(n).min()
    vwap = (((c+h+l)/3)*v).rolling(n).sum()/v.rolling(n).sum()
    z = (c-avg)/dev.replace(0,np.nan)
    spread = dev/avg
    ret = c.pct_change(n)
    vol = v/v.shift().rolling(n).mean().replace(0,np.nan)
    fast = c.rolling(n//2).mean()
    slow = c.rolling(2*n).mean()
    jump = c>high
    strong = fast>slow
    broken = high.where(jump).shift().ffill(limit=5)
    data = dict(atr=atr/c,resistance=high,support=low,fast=fast,slow=slow,ret=ret,
                trend=strong&~strong.shift(fill_value=False),
                pullback=strong&(prior<avg.shift())&(c>avg),
                breakout=jump&~jump.shift(fill_value=False),
                retest=(l<=broken)&(c>broken)&(c>b.open),
                reversion=(z.shift()<-2)&(z>=-2),
                momentum=(ret>2*atr/c)&(ret.shift()<=2*(atr/c).shift()),
                squeeze=(spread.shift()<spread.shift().rolling(n).quantile(.25))&(c>avg+2*dev),
                vwap=(l<vwap-atr)&(c>vwap)&(c>b.open),
                sweep=(l<low)&(c>low)&(v>0),
                volume=jump&(vol>=1.8),
                donchian=(c>h.shift().rolling(2*n).max())&strong,
                relative=(c>fast)&(prior<=fast.shift())&(ret>0))
    return pd.DataFrame(data)


def signals(markets,n,step):
    tables = {}
    for symbol,b in markets.items():
        groups = (b.index.to_series().diff()!=step).cumsum()
        x = pd.concat([indicators(chunk,n) for _,chunk in b.groupby(groups)])
        x["ready"] = x.slow.notna() & x.atr.gt(0) & b.volume.gt(0)
        tables[symbol] = x
    ranks = pd.concat({s:t.ret for s,t in tables.items()},axis=1)
    best = ranks.max(axis=1).where(ranks.notna().all(axis=1))
    for t in tables.values():
        t["relative"] &= t.ret.eq(best.reindex(t.index))
        for name in RULES:
            t[name] &= t.ready
    return tables
