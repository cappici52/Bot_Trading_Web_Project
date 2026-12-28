"""Phase 89: independent single-factor diagnostics at frozen plan creation."""
import numpy as np
import pandas as pd

from .planner35 import DAY, HOUR, MINUTE, context
from .replay86 import aggregate

FACTORS = {
    "market": ["up","range","down","volatile"],
    "volatility": ["high","low"],
    "15m": ["rising","other"],
    "1h": ["rising","other"],
    "4h": ["rising","other"],
    "1d": ["rising","other"],
    "relative": ["stronger","weaker","benchmark"],
    "volume": ["active","normal"],
    "support": ["near","far"],
    "resistance": ["room","tight"],
}
FILTERS = [f"{k}/{v}" for k,vs in FACTORS.items() for v in vs if v!="benchmark"]


def trailing(frame,t,minutes):
    idx = pd.RangeIndex(t-minutes*MINUTE,t,MINUTE)
    part = frame.loc[idx[0]:t-1]
    if not part.index.equals(idx) or not np.isfinite(part.to_numpy()).all():
        raise ValueError("Incomplete pre-decision evidence")
    return part


def closed_frames(frame,t):
    result = {}
    for k,step,n in (("1m",MINUTE,250),("1h",HOUR,80),("4h",4*HOUR,80),("1d",DAY,80)):
        result[k] = aggregate(trailing(frame,t//step*step,n*step//MINUTE),step)
    return result


def factors(frame,btc,symbol,p):
    t = p["created"]
    frames = closed_frames(frame,t)
    ref = aggregate(trailing(btc,t//HOUR*HOUR,49*60),HOUR)
    c = context(frames,ref,t)
    if not np.isclose(c["atr"],p["atr"],rtol=1e-10,atol=0) or c["resistance"]!=p["resistance"]:
        raise ValueError("Frozen plan context mismatch")
    bars = frames["1h"]
    closes = np.array([b.close for b in bars[-25:]])
    vol = np.std(np.diff(closes)/closes[:-1],ddof=1)
    rel = closes[-1]/closes[0]-ref[-1].close/ref[-25].close
    median = np.median([b.volume for b in bars[-25:-1]])
    if median<=0:
        raise ValueError("No volume reference")
    result = dict(market=c["state"],volatility="high" if vol>=.01 else "low",
                  relative="benchmark" if symbol=="BTCUSDT" else "stronger" if rel>0 else "weaker",
                  volume="active" if bars[-1].volume>=1.5*median else "normal",
                  support="near" if p["entry"]-c["support"]<=c["atr"] else "far",
                  resistance="room" if c["resistance"]-p["entry"]>=c["atr"] else "tight")
    for k in ("15m","1h","4h","1d"):
        result[k] = "rising" if c["tf"][k] else "other"
    return result


def lower(values):
    days = len(values)
    ix = np.random.default_rng(89).integers(days,size=(20000,(days+29)//30))
    widths = np.minimum(30,days-30*np.arange(ix.shape[1]))
    sums = np.r_[0.,np.tile(values,2).cumsum()]
    draws = (sums[ix+widths]-sums[ix]).sum(axis=1)
    return float(np.quantile(draws,.05/(2*len(FILTERS))))


def score(rows,key,start,end,validate=False):
    selected = rows if key=="all" else [r for r in rows if key in r["tags"]]
    daily = np.zeros((2,(end-start)//DAY))
    for r in selected:
        daily[:,(r["at"]-start)//DAY] += (r["net"],r["stress"])
    result = dict(n=len(selected),dates=len({r["at"]//DAY for r in selected}),
                  wins=sum(r["net"]>1e-8 for r in selected),
                  net=float(daily[0].sum()),stress=float(daily[1].sum()),
                  gross=sum(r["gross"] for r in selected),
                  halves=[a.sum(axis=1).tolist() for a in np.array_split(daily,2,axis=1)])
    if validate:
        base = np.zeros(daily.shape[1])
        for r in rows:
            base[(r["at"]-start)//DAY] += r["stress"]
        result.update(cashBound=lower(daily[1]),baseBound=lower(daily[1]-base))
    return result


def select(periods):
    # Do not reward empty groups for avoiding all trades.
    worst = {}
    for key in FILTERS:
        pairs = [(p["scores"][key],p["scores"]["all"]) for p in periods.values()]
        if all(10<=s["n"]<b["n"] for s,b in pairs):
            worst[key] = min(s["stress"]-b["stress"] for s,b in pairs)
    if not worst:
        raise ValueError("No filter has sufficient support")
    return max(worst,key=worst.get)


def passed(row):
    return (row["n"]>=100 and row["cashBound"]>0 and row["baseBound"]>0
            and all(min(half)>0 for half in row["halves"]))
