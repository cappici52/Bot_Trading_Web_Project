"""Fixed 4h triggers. Match all exits to exactly the same opportunities."""
import numpy as np
import pandas as pd
from .archive63 import PLAN, RULES, STEP, START, SPLIT, END, DEV, TEST, history
from .replay61 import closed_levels
from .research62 import allowed

DAY = 96*STEP
WIDTH = 16*STEP


def signals(x):
    groups = x.groupby(x.index//WIDTH)
    candles = groups.agg(dict(open="first", high="max", low="min", close="last"))
    candles = candles[groups.size()==16]
    candles.index *= WIDTH
    b = closed_levels(candles,WIDTH)
    ma = b.close.rolling(20).mean()
    return b.assign(target=ma, buy=b.close<ma-2*b.close.rolling(20).std(ddof=0))


def regimes(btc):
    previous = btc.close.shift(42)
    return pd.Series(np.select([btc.close>previous*1.05,btc.close<previous*.95],
                              ["up","down"],default="flat"),index=btc.index).where(previous.notna())


def resolve(path, stop, target):
    for o,h,l,c in path:
        if o<=stop:
            return o,"stop"
        if o>=target:
            return target,"target"
        if l<=stop:
            return stop,"stop"
        if h>=target:
            return target,"target"
    return c,"timeout"


def outcomes(path, atr, mean):
    entry = path[0,0]
    if not allowed(entry,1,atr,mean) or 1.5*atr>=entry:
        return {}
    results = {}
    for k,(mult,kind) in RULES.items():
        risk = mult*atr
        target = mean if kind=="mean" else entry+2*risk
        price, reason = resolve(path,entry-risk,target)
        results[k] = dict(reason=reason, **{
            cost:float((price-entry-PLAN[cost]*(price+entry))/entry)
            for cost in ("normal","stress")})
    return results


def panel(held):
    start, end, assets = (SPLIT,END,TEST) if held else (START,SPLIT,DEV)
    btc = history("BTCUSDT",held)
    state = regimes(signals(btc))
    rows = []
    for symbol in assets:
        x = btc if symbol=="BTCUSDT" else history(symbol,held)
        b = signals(x)
        prices = x[["open","high","low","close"]].to_numpy()
        for row in b[b.buy].itertuples():
            t = int(row.Index)
            if t<start or t+PLAN["hold"]*STEP>=end:
                continue
            if pd.isna(state.at[t]):
                raise ValueError("BTC regime unavailable")
            i = x.index.get_loc(t)
            path = prices[i:i+PLAN["hold"]]
            if len(path)!=PLAN["hold"]:
                raise ValueError("Incomplete outcome")
            scores = outcomes(path,row.atr,row.target)
            if scores:
                rows.append(dict(t=t,symbol=symbol,state=state.at[t],scores=scores))
    if not rows:
        raise ValueError("No valid signals")
    return rows
