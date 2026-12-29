"""Frozen Phase 99 observation policy. Prices are never sent to the order ledger."""
import math
from collections import Counter, defaultdict

import numpy as np

M = 60000
DAY = 1440*M
FRAMES = {"5m":5, "15m":15, "1h":60, "4h":240, "1d":1440}
TICK = {"BTCUSDT":.01, "ETHUSDT":.01, "SOLUSDT":.01}
KINDS = ("BUY_ZONE_1","BUY_ZONE_2","BREAKOUT","TREND","SWING","MEAN_REVERSION","SELL_ZONE_1","SELL_ZONE_2")
# UTC calendar blocks, one non-overlapping path per symbol/frame/kind.
FAMILY = len(TICK)*(len(FRAMES)*len(KINDS)-2)


def metrics(h,l,c):
    """Last dimension contains exactly 60 closed bars. Also accepts batched histories."""
    tr = np.maximum(h[...,1:],c[...,:-1])-np.minimum(l[...,1:],c[...,:-1])
    atr = tr[...,:14].mean(axis=-1)
    for i in range(14,59):
        atr = (atr*13+tr[...,i])/14
    def ema(n):
        a = c[...,0]
        for i in range(1,60):
            a = a+2*(c[...,i]-a)/(n+1)
        return a
    fast = ema(20)
    return (h[...,-15:].max(axis=-1),l[...,-15:].min(axis=-1),c[...,-15:].mean(axis=-1),
            l[...,-20:].min(axis=-1),atr,(c[...,-1]>fast)&(fast>ema(50)))


def levels(frame,tick,high,low,mean,support,atr,bull):
    if not (tick>0 and atr>0):
        return
    def rounded(x):
        return round(math.floor(float(x)/tick+.5)*tick,8)
    risk = max(tick,rounded(atr))
    delta = max(tick,atr/2)
    seen = set()
    for kind,x in zip(KINDS,(low+delta,low,high+tick,mean if bull else None,
                             support+atr/4 if FRAMES[frame]>=60 else None,mean-atr,high-delta,high)):
        if x is None:
            continue
        side = -1 if kind.startswith("SELL") else 1
        price = rounded(x)
        if (side,price) in seen:
            continue
        seen.add((side,price))
        if "ZONE" in kind and side*((high+low)/2-price)<=0:
            continue
        if min(price-side*risk,price+side*3*risk)>0:
            yield kind,side,price,risk


def confirms(side,entry,risk,previous,bar):
    o,h,l,c = bar
    return (l<=entry+.25*risk and h>=entry-.25*risk and side*(c-o)>0 and
            side*(previous[3]-previous[0])<0 and side*(c-previous[0])>=0 and
            side*(o-previous[3])<=0 and side*(c-entry)>=0)


def advance(p,high,low,close,timeout):
    """Stop first on ambiguous candles. Trail changes only after the bar."""
    s,e,r = p["side"],p["level"],p["risk"]
    best,worst = (high,low) if s==1 else (low,high)
    if s*(worst-p["stop"])<=0:
        return "trail" if p["hit"] else "sl"
    for n in (1,2,3):
        if s*(best-round(e+s*n*r,8))>=0:
            p["hit"] = max(n,p["hit"])
    if p["hit"]==3:
        return "tp3"
    if p["hit"]:
        p["stop"] = s*max(s*p["stop"],s*best-r)
    return "time" if timeout else None


def outcome(p,exit_price,exit_spread,at,reason):
    # SELL represents selling an existing coin and replacing it vs retaining it.
    s,a,b = p["side"],p["fill"],exit_price
    gross = s*(b-a)/a
    def net(scale):
        def cash(price,spread,side):
            return (price+side*spread*.5*scale)*(1+side*.0005*scale)*(1+side*.001*scale)
        return s*(cash(b,exit_spread,-s)-cash(a,p["spread"],s))/a
    return dict(start=p["entered"],end=at,reason=reason,hit=p["hit"],gross=gross,
                net=net(1),stress=net(1.5),double=net(2),market=p["market"])


def interval(rows, family=FAMILY):
    # Percentile bounds for mean trade return, resampling whole calendar weeks.
    blocks = defaultdict(list)
    for x in rows:
        blocks[x["start"]//(7*DAY)].append(x["net"])
    if len(blocks)<8 or len(rows)<30:
        return None
    sums,counts = np.array([(sum(v),len(v)) for v in blocks.values()]).T
    rng = np.random.default_rng(100)
    draws = rng.integers(len(sums),size=(50000,len(sums)))
    means = sums[draws].sum(axis=1)/counts[draws].sum(axis=1)
    return np.quantile(means,[.025,.975,.025/family]).tolist()


def stats(rows,counts,minimum,*,family=FAMILY):
    rows = sorted(rows,key=lambda x:x["start"])
    n = len(rows)
    out = dict(counts=dict(counts),n=n,qualified=False)
    if not n:
        return out
    net = np.array([x["net"] for x in rows])
    gains,losses = net[net>0].sum(),-net[net<0].sum()
    curve = np.r_[1.,np.cumprod(1+.1*net)]
    dd = float(max(1-curve/np.maximum.accumulate(curve)))
    ci = interval(rows,family)
    markets = defaultdict(list)
    for x in rows:
        markets[x["market"]].append(x["net"])
    cuts = {k:dict(n=len(v),mean=sum(v)/len(v)) for k,v in markets.items()}
    out.update({k:sum(x[k] for x in rows)/n for k in ("gross","net","stress","double")})
    out.update(wins=int(sum(net>0)),pf=float(gains/losses) if losses else None,dd=dd,ci=ci,
               tp=[sum(x["hit"]>=k for x in rows) for k in (1,2,3)],
               exits=dict(Counter(x["reason"] for x in rows)),markets=cuts,
               minutes=sum(x["end"]-x["start"] for x in rows)/n/M)
    populated = [v for k,v in cuts.items() if k!="missing" and v["n"]>=10]
    out["qualified"] = bool(n>=minimum and gains>0 and gains>=1.25*losses and dd<=.15 and
        min(out["net"],out["stress"],out["double"])>0 and ci and ci[2]>0 and
        len(populated)>=2 and all(v["mean"]>0 for v in populated))
    return out
