"""Frozen regime rules with as-of joins to completed higher candles."""
import numpy as np

from .edge_rules import signals, RULES
from .horizons import STYLES

PARENT = dict(zip("ABCDE","BCDEF"))
RANGE = {"sweep","reversion","vwap"}
TREND = {"trend","pullback","momentum","relative"}


def filtered(markets, higher, role, period):
    small,big = STYLES[role].step,STYLES[PARENT[role]].step
    tables = signals(markets,period,small)
    for s,x in tables.items():
        b = markets[s]
        c = higher[s].close
        # No as-of lookup past an absent expected bucket.
        key = (b.index+small)//big*big-big
        parent = (c/c.rolling(20).mean()-1).where(c.index.to_series().diff(19)==19*big)
        direction = parent.reindex(key).to_numpy()
        spread = (x.fast-x.slow)/x.slow
        ratio = x.atr/x.atr.rolling(40).median()
        shock = (b.high-b.low)/b.close > 5*x.atr.shift()
        down = (direction<0)&(spread<0)
        strong = (direction>0)&(spread>x.atr)
        turning = (direction>=0)&(spread>0)
        x["state"] = np.select([shock,down,ratio>1.6,strong,turning],
                               ["shock","down","volatile","up","early"],default="range")
        ready = np.isfinite(direction)&ratio.notna()&x.ready
        x.loc[~ready,"state"] = "missing"
        for rule in RULES:
            allowed = ["range","volatile"] if rule in RANGE else ["up","early","volatile"]
            if rule not in TREND|RANGE:
                allowed.append("range")
            x[rule] &= x.state.isin(allowed)
    return tables
