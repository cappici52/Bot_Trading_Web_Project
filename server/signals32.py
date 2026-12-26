"""Historical long-only setups, evaluated at bar close in Bangkok sessions."""
import numpy as np
import pandas as pd
from .intraday32 import DAY,OFFSET,STEP,closed,profile

RULES = ("base","breakout","pullback","sweep")
COST = .0015


def features(x,btc):
    five,m,h,f,d = (closed(x,n) for n in (5,15,60,240,1440))
    index = five.index
    def last(v):
        return v.reindex(index,method="ffill")
    a = pd.DataFrame(index=index)
    a["daily"] = last(d.close/d.close.rolling(20).mean()-1)
    a["four"] = last(f.close/f.close.ewm(span=20,adjust=False).mean()-1)
    a["up"] = (a.daily>0)&(a.four>0)
    a["down"] = (a.daily<0)&(a.four<0)
    a["hour"] = last(h.close.pct_change(4))
    a["higher"] = last((h.high>h.high.shift()) & (h.low>h.low.shift()))
    a["btc"] = last(btc.close.pct_change(4))
    a["corr"] = last(h.close.pct_change().rolling(48).corr(btc.close.pct_change())).clip(-1,1)
    a["support"] = last(m.low.rolling(16).min().shift())
    a["resistance"] = last(m.high.rolling(16).max().shift())
    a["poc"] = last(profile(x))
    session = (index-STEP+OFFSET)//DAY
    value = (five.high+five.low+five.close)*five.volume/3
    a["vwap"] = value.groupby(session).cumsum()/five.volume.groupby(session).cumsum()
    tr = m.high.combine(m.close.shift(),np.maximum)-m.low.combine(m.close.shift(),np.minimum)
    a["atr"] = last(tr.rolling(14).mean())
    a["vol"] = last(m.close.pct_change().rolling(32).std())
    a["price"] = five.close
    # Setup on a newly completed 15m bar, confirmation on the following 5m bar.
    a["level"] = last(m.close)
    a["low"] = last(m.low)
    a["prior"] = last(m.close.shift())
    a["confirm"] = (five.close>five.open)&(five.close>five.close.shift())
    a["slot"] = (index+OFFSET)%(3*STEP)==STEP
    return a


def reward(entry,atr):
    return (3*atr-COST*(2*entry+3*atr))/(1.5*atr+COST*(2*entry-1.5*atr))


def setups(a):
    eligible = a.slot & a.confirm & a.notna().all(axis=1) & (a.atr>0)
    cost_ok = reward(a.price,a.atr)>=1.25
    market = ~((a["corr"]>=.6)&(a.btc<0))
    trend = a.up & (a.hour>0) & (a.price>a.vwap) & (a.price>a.poc)
    cross = (a.level>a.resistance)&(a.prior<=a.resistance)&(a.price>a.resistance)
    sweep = (a.low<a.support)&(a.level>a.support)&(a.price>a.support)
    pull = (a.low<=a.vwap.shift())&(a.level>a.vwap.shift())
    result = pd.DataFrame(dict(base=cross,breakout=cross & trend & a.higher & market,
                               pullback=pull & trend & market,
                               sweep=sweep & ~a.down & market & (a.price<a.vwap)),index=a.index)
    return result.mul(eligible,axis=0),cost_ok
