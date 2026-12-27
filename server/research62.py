"""Fixed, retrospective scanner comparison. Independent overlapping examples."""
import json
import numpy as np
import pandas as pd

from .archive61 import ROOT as PRIOR, MINUTE, SYMBOLS, execution_lock, load, verify_cutoff
from .phase61 import TEST, END, atomic
from .replay61 import FRAMES, HOLD, COST, TICKS, levels, replay

ROOT = PRIOR.parent/"phase62"
FILE = ROOT/"comparison.json"
RULES = dict(version=1,frames=FRAMES,symbols=SYMBOLS,minutes=HOLD,cost=COST,
             original="Phase 61 v2, engulfing, 1 ATR stop and 2R target, protect at 1R",
             mean="close beyond SMA20 +/- 2 population SD, exit at frozen mean, 1 ATR stop",
             test=TEST,end=END,delay=250,notional=100.,entryWindow=30000)


def reversal(b, tick):
    ma = b.close.rolling(20).mean()
    sd = b.close.rolling(20).std(ddof=0)
    risk = np.maximum(tick,np.floor(b.atr/tick+.5)*tick)
    sign = np.where(b.close<ma-2*sd,1,np.where(b.close>ma+2*sd,-1,0))
    return pd.DataFrame(dict(sign=sign,target=ma,risk=risk),index=b.index)


def allowed(price, sign, risk, target):
    return risk>2*COST*price and sign*(target-price)>2*COST*price


def mean_net(path, price, sign, risk, target):
    for high,low,close in path:
        best,worst = (high,low) if sign==1 else (low,high)
        if sign*(worst-price)<=-risk:
            exit_price = price-sign*risk
            break
        if sign*(best-target)>=0:
            exit_price = target
            break
    else:
        exit_price = close
    return (sign*(exit_price-price)-COST*(price+exit_price))/price


def compare(x,symbol,n):
    # Never bridge a missing minute.
    if not x.index.equals(pd.RangeIndex(x.index[0],x.index[-1]+MINUTE,MINUTE)):
        raise ValueError("Incomplete archive")
    old = [r for r in replay(x,symbol,n) if r["anchor"]>=TEST and r["entry"]+HOLD*MINUTE<END]
    candidates = reversal(levels(x,n),TICKS[symbol])
    paths = x[["high","low","close"]].to_numpy()
    prices = x.open.to_numpy()
    new = []
    for t,sign,target,risk in candidates[candidates.sign!=0].itertuples(name=None):
        if t<TEST or t+HOLD*MINUTE>=END:
            continue
        i = int((t-x.index[0])//MINUTE)
        price = prices[i]
        if allowed(price,sign,risk,target):
            net = mean_net(paths[i:i+HOLD],price,sign,risk,target)
            new.append(dict(sign=sign,net=net))
    return old,new


def summary(returns):
    return dict(n=len(returns),wins=sum(float(v)>0 for v in returns),
                mean=float(np.mean(returns)) if len(returns) else None)


def groups():
    return {f:{method:{side:[] for side in ("BUY","SELL")} for method in ("original","mean")}
            for f in FRAMES}


def run():
    verify_cutoff()
    ROOT.mkdir(parents=True,exist_ok=True)
    with execution_lock(ROOT/"study"):
        if not FILE.exists():
            data = groups()
            for symbol in SYMBOLS:
                x = load(symbol)
                for f,n in FRAMES.items():
                    for method,rows in zip(("original","mean"),compare(x,symbol,n),strict=True):
                        for r in rows:
                            data[f][method]["BUY" if r["sign"]==1 else "SELL"].append(r["net"])
            for methods in data.values():
                for sides in methods.values():
                    for side, values in sides.items():
                        sides[side] = summary(values)
            atomic(FILE,dict(rules=RULES,results=data))
        return report()


def report():
    data = json.loads(FILE.read_text())
    if data["rules"] != json.loads(json.dumps(RULES)):
        raise ValueError("Comparison changed")
    return data["results"]


if __name__=="__main__":
    for f,methods in run().items():
        print(f,[(k,s,r["n"],round(100*r["mean"],3) if r["n"] else None)
                 for k,m in methods.items() for s,r in m.items()])
