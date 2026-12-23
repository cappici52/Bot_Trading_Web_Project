import numpy as np
import pandas as pd
from .signals25 import signals, FIELDS
from .panel26 import DAY, PROTOCOL as P

FEATURES = FIELDS+["atr","week"]


def features(x):
    f = signals(x)
    prev = x.close.shift()
    tr = pd.concat([x.high-x.low,(x.high-prev).abs(),(x.low-prev).abs()],axis=1).max(axis=1)
    f["atr"] = tr.rolling(14).mean()/x.close
    # Sunday UTC close becomes available for Monday's open.
    sunday = x.close[(x.index//DAY+3)%7==6]
    f["week"] = sunday.pct_change(4).reindex(x.index,method="ffill")
    f["entry"] = x.index+DAY
    f["end"] = f.entry+P["hold"]*DAY
    f["liquid"] = x.volume.rolling(30).median()>=5_000_000
    f["candidate"] = f.trend | f.breakout | f.bounce | f.flow
    f["weekly"] = f.candidate & (f.week>0) & (f.regime!="down")
    f["size"] = (P["risk"]/(P["stop"]*f.atr)).clip(0,1)
    return f


def barriers(path,atr):
    price = path[0][0]
    unit = price*atr
    stop = price-P["stop"]*unit
    target = price+P["target"]*unit
    trough = price
    for i,(o,h,l,c) in enumerate(path,1):
        if o<=stop or o>=target:
            fill,reason = (o,"gap") if o<=stop else (target,"target")
            trough = min(trough,fill)
            break
        if l<=stop:
            fill,reason = stop,"stop" if stop<=price else "trail"
            trough = min(trough,stop)
            break
        trough = min(trough,l)
        if h>=target:
            fill,reason = target,"target"
            break
        stop = max(stop,h-P["trail"]*unit)
    else:
        fill,reason = c,"time"
    return fill/price-1,trough/price-1,reason,i


def sample(x,s):
    parts = []
    for _,b in x.groupby(x.index.to_series().diff().ne(DAY).cumsum()):
        if len(b)<36:
            continue
        f = features(b)
        path = b[["open","high","low","close"]].to_numpy()
        f = f[(f.entry%(P["hold"]*DAY)==0)&f.liquid&(f.end<=b.index[-1]+DAY)
              &(f.atr>0)&(f.atr*P["stop"]<1)].dropna(subset=FEATURES)
        if f.empty:
            continue
        outcomes = [barriers(path[i+1:i+1+P["hold"]],atr)
                    for i,atr in zip(b.index.get_indexer(f.index),f.atr)]
        f[["gross","worst","reason","days"]] = pd.DataFrame(outcomes,index=f.index)
        f["s"] = s
        parts.append(f)
    return pd.concat(parts) if parts else pd.DataFrame()
