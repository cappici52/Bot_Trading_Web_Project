"""Phase 40 matched long-only exit experiment. Historical candles only."""
import numpy as np
import pandas as pd

from .arena38 import paper
from .contract38 import HOUR, TEST, load, ROOT as PREVIOUS

ROOT = PREVIOUS.parent/"phase40"
REPORT = ROOT/"exits.json"
ENTRIES = ("desk","turtle","bands")
EXITS = ("wideFixed","tightFixed","wideTrail","tightTrail")
LIMIT = 480
COST = .0015
STAKE = 2500.


def indicators(x):
    """Reset on gaps. The output row at t is available only at the NEXT open."""
    c = x.close
    tr = pd.concat([x.high-x.low,(x.high-c.shift()).abs(),(x.low-c.shift()).abs()],axis=1).max(axis=1)
    atr = tr.ewm(alpha=1/20,adjust=False,min_periods=20).mean()
    macd = c.ewm(span=21,adjust=False).mean()-c.ewm(span=42,adjust=False).mean()
    lower = c.rolling(100).mean()-2*c.rolling(100).std(ddof=0)
    bands = (c<lower) & (macd<0) & (macd>macd.ewm(span=9,adjust=False).mean())
    turtle = c>x.high.shift().rolling(480).max()
    signals = pd.DataFrame(dict(atr=atr, desk=paper(x).eq(1), turtle=turtle, bands=bands))
    signals.loc[signals.index[:200],list(ENTRIES)] = False
    return signals


def market(symbol):
    x = load(symbol)
    segments = (x.index.to_series().diff()!=HOUR).cumsum()
    frames = [indicators(part).shift() for _,part in x.groupby(segments)]
    result = x.join(pd.concat(frames)).loc[TEST:].copy()
    result["gap"] = result.index.to_series().diff()!=HOUR
    result.iloc[0,result.columns.get_loc("gap")] = False
    return result


def paths(prices, gaps, i, atr, limit=LIMIT):
    """All arms use the same initial ATR, quantity and entry. Never trail within a bar."""
    entry = prices[i,0]
    if not 0 < 2*atr < entry or gaps[i]:
        raise ValueError("Unusable entry")
    target = entry+2*atr
    stops = {key:entry-(1 if key.startswith("tight") else 2)*atr for key in EXITS}
    done = {}
    for j in range(i,min(i+limit,len(prices))):
        o,h,l,c = prices[j]
        for key in tuple(stops):
            stop = stops[key]
            fixed = key.endswith("Fixed")
            if gaps[j]:
                price, reason = o,"gap"
            elif o<=stop:
                price, reason = o,"stop"
            elif fixed and o>=target:
                price, reason = o,"target"
            elif l<=stop:
                price, reason = stop,"stop"
            elif fixed and h>=target:
                price, reason = target,"target"
            elif j==len(prices)-1 or j==i+limit-1:
                price, reason = c,"end" if j==len(prices)-1 else "timeout"
            else:
                if not fixed and h>=target:
                    stops[key] = max(stop,h-2*atr)
                continue
            done[key] = (j,price,reason)
            del stops[key]
        if not stops:
            break
    return done


def matched(frame, source):
    """Size from the smallest stressed balance at the last synchronized close."""
    x = frame[["open","high","low","close"]].to_numpy()
    gaps = frame.gap.to_numpy()
    next_free = 0
    balances = dict.fromkeys(EXITS,STAKE)
    rows = []
    for i in np.flatnonzero(frame[source].eq(True).to_numpy()):
        if i < next_free or gaps[i]:
            continue
        entry, atr = x[i,0], frame.atr.iloc[i]
        if not 0 < 2*atr < entry:
            continue
        # Fixed units across all arms, including stress, capped by a conservative cash reserve.
        reserve = min(STAKE,min(balances.values()))
        units = min(reserve*.01/(2*atr+2*entry*COST*1.5),reserve*.25/entry)
        exits = paths(x,gaps,i,atr)
        rows.append((i,entry,units,exits))
        next_free = max(exit_[0] for exit_ in exits.values())+1
        for key,(_,price,_) in exits.items():
            balances[key] += units*(price-entry-(price+entry)*1.5*COST)
    return rows
