"""Long-only, fixed rules. Plans are hypothetical until a separate simulator accepts them."""
from math import isfinite
import numpy as np
from .swing31 import liquid

RULES = ("trend","breakout","pullback","reversion")
COST = .0015
TERM = dict(zip(RULES,(14,10,7,2)))


def signals(x):
    c,h,l = x["close"],x["high"],x["low"]
    fast,slow = (c.ewm(span=n,adjust=False,min_periods=n).mean() for n in (20,50))
    up = fast>slow
    mean = c.rolling(20).mean()
    floor = mean-2*c.rolling(20).std()
    atr = h.combine(c.shift(),np.maximum).subtract(l.combine(c.shift(),np.minimum)).rolling(14).mean()
    ok = liquid(x["volume"]) & (atr>0)
    rules = dict(trend=up & ~up.shift(fill_value=True),
                 breakout=c>h.rolling(20).max().shift(),
                 pullback=up & (c>fast) & (c.shift()<=fast.shift()),
                 reversion=(c>floor)&(c.shift()<=floor.shift()))
    return atr,{k:v&ok for k,v in rules.items()}


def size(entry,atr,equity,cash):
    if not all(isfinite(v) and v>0 for v in (entry,atr,equity,cash)):
        return None
    stop = entry-1.5*atr
    if stop<=0:
        return None
    risk = entry-stop+COST*(entry+stop)
    units = min(.01*equity/risk,min(.25*equity,cash)/(entry*(1+COST)))
    return dict(entry=entry,stop=stop,target=entry+3*atr,units=units,risk=units*risk)


def exit_price(p,o,h,l,c,age,term):
    # A gap fills at open. Resolve unknown intrabar order conservatively.
    if o<=p["stop"] or o>=p["target"]:
        return o,"gap"
    if l<=p["stop"]:
        return p["stop"],"stop"
    if h>=p["target"]:
        return p["target"],"target"
    if age>=term:
        return c,"timeout"
    return None
