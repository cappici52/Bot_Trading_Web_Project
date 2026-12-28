"""Closed candle technical context and indicative long-only research levels."""
from dataclasses import asdict
import math
import numpy as np
from .models import MINUTE,Bar
from .strategies import indicators
from .market_data.types import LIVE_INTERVALS

HOUR = 60*MINUTE
DAY = 24*HOUR
FEE,SLIP = .001,.0005
WEIGHTS = dict(trend=20,technical=15,structure=15,flow=15,alignment=10,news=10,cost=15)


def closed(bars,at,step,n):
    end = at//step*step
    selected = [b for b in bars if b.time+step<=end][-n:]
    if len(selected)!=n or any(b.time!=end-(n-i)*step for i,b in enumerate(selected)):
        raise ValueError("Missing closed bars")
    return selected


def aggregate(bars,at,m,n):
    step = m*MINUTE
    x = closed(bars,at//step*step,MINUTE,m*n)
    return [Bar(x[i].time,x[i].open,max(b.high for b in x[i:i+m]),min(b.low for b in x[i:i+m]),
                x[i+m-1].close,sum(b.volume for b in x[i:i+m])) for i in range(0,len(x),m)]


def context(series,btc,at):
    frames = {k:closed(series[k],at,step,80) for k,step in LIVE_INTERVALS.items() if k!="1m"}
    frames["5m"] = aggregate(series["1m"],at,5,44)
    frames["15m"] = aggregate(series["1m"],at,15,15)
    h = indicators(frames["1h"]).iloc[-1]
    return describe(frames,closed(btc,at,HOUR,49),h)


def describe(frames,major,h):
    """Shared calculation on complete, already closed frames."""
    def ret(x):
        c = np.array([b.close for b in x])
        return c[1:]/c[:-1]-1
    a,b = ret(frames["1h"][-49:]),ret(major)
    corr = float(np.corrcoef(a,b)[0,1]) if min(a.std(),b.std())>0 else None
    def rising(bars):
        return sum(v.close for v in bars[-5:])/5 > sum(v.close for v in bars[-14:])/14
    tf = {k:rising(v) for k,v in frames.items()}
    m = frames["15m"]
    support = min(x.low for x in m[-12:])
    resistance = max(x.high for x in m[-12:])
    strength = sum(tf.values())
    state = ("volatile" if h.atr/h.close>.04 else "up" if strength>=4 and h.adx>=25
             else "down" if strength<=1 and h.adx>=25 else "range")
    if tf["1d"] and tf["4h"] and h.adx>=30 and h.momentum>0:
        style = "position"
    elif tf["4h"] and tf["1h"]:
        style = "swing"
    else:
        style = "day"
    scale = {"day":"15m","swing":"1h","position":"4h"}[style]
    bars = frames[scale]
    atr = sum(max(x.high,y.close)-min(x.low,y.close) for x,y in zip(bars[-14:],bars[-15:-1]))/14
    if not math.isfinite(atr) or atr<=0:
        raise ValueError("Missing volatility")
    tech = {k:float(h[k]) for k in ("ema_fast","ema_slow","rsi","adx","macd","macd_signal","bb_low","bb_high","momentum")}
    return dict(tf=tf,state=state,style=style,atr=atr,support=support,resistance=resistance,
                tech=tech,corr=corr,btc=float(b[-1]),bar=frames["5m"][-1].time,
                close=frames["5m"][-1].close,scale=scale,bars=[asdict(x) for x in bars])


def levels(entry,atr,capital=10000.):
    stop = entry-1.5*atr
    if stop<=0 or not 0<entry or not 0<atr or not 0<capital:
        raise ValueError("Invalid risk")
    targets = [entry+i*atr for i in (1.5,3.,4.5)]
    cost = entry*(1+SLIP)*(1+FEE)
    def net(price):
        return price*(1-SLIP)*(1-FEE)-cost
    risk = -net(stop)
    units = min(.005*capital/risk,.25*capital/cost)
    return dict(entry=entry,zone=[entry-.15*atr,entry],stop=stop,targets=targets,
                units=units,investment=cost*units,risk=risk*units,profits=[units*net(t) for t in targets],
                rr=net(targets[1])/risk,trail=1.5*atr,capital=capital)


def price_plan(c,reference,at,capital=10000.):
    tf,h = c["tf"],c["tech"]
    entry = min(reference,c["close"],c["support"]+.5*c["atr"] if c["state"]=="range" else c["close"])
    p = levels(entry,c["atr"],capital)
    agree = sum(tf.values())
    flags = dict(trend=tf["1d"] and tf["4h"],technical=bool(h["ema_fast"]>h["ema_slow"]
        and h["macd"]>h["macd_signal"] and 40<=h["rsi"]<=70 and h["bb_low"]<=c["close"]<=h["bb_high"]),
        structure=c["support"]<entry<c["resistance"] and entry-c["support"]<=c["atr"],
        alignment=agree>=4)
    blocks = []
    if c["state"] in ("down","volatile"):
        blocks.append(c["state"])
    if c["corr"] is not None and c["corr"]>.6 and c["btc"]<-.01:
        blocks.append("btc")
    expiry = at+{"day":HOUR,"swing":4*HOUR,"position":DAY}[c["style"]]
    if c["style"]=="day":
        expiry = min(expiry,((at+7*HOUR)//DAY+1)*DAY-7*HOUR)
    return dict(**p,created=at,expires=expiry,flags=flags,blocks=blocks)


def propose(c,ask,spread,imbalance,pressure,news,at,capital=10000.):
    p = price_plan(c,ask,at,capital)
    flags = p.pop("flags")
    flags.update(flow=pressure is not None and pressure>0 and imbalance>0,
                 news=news=="quiet",cost=p["rr"]>=1.25 and spread<=5)
    score = sum(WEIGHTS[k] for k,v in flags.items() if v)
    blocks = [k for k in ("cost","flow","news") if not flags[k]]+p.pop("blocks")
    if score<70:
        blocks.append("score")
    return dict(**p,**{k:v for k,v in c.items() if k!="bars"},
                score=score,flags=flags,blocks=blocks,news=news,spread=spread,imbalance=imbalance,
                pressure=pressure,action="HOLD" if blocks else "WAIT_CONFIRM")
