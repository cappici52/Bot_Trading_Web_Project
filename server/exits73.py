"""Seven-day exits and one shared USDT cash ledger, historical prices only."""
import numpy as np
import pandas as pd

from .patterns71 import HOUR, MINUTE, samples
from .planner35 import FEE, SLIP, DAY
from .holds72 import disjoint

CAPITAL = 10000.
WEIGHT = .25
TERM = 7*DAY
RULES = ("hold","stop3","stop5","atr","target10","bracket","trail","armed")


def signal_times(frame, symbol, start, end):
    x = samples(frame,symbol,start,end)
    times = x.index[x["pullback-volume"] & (x.index<end-TERM)].to_numpy()
    # Only score paths completely observable through the scheduled exit for all rules.
    idx = pd.RangeIndex(start,end,MINUTE)
    valid = frame.reindex(idx)[["open","high","low","close"]].notna().all(axis=1)
    missing = np.r_[0,(~valid).to_numpy().cumsum()]
    at = (times-start)//MINUTE+1
    times = times[missing[at+TERM//MINUTE+1]==missing[at]]
    return times[disjoint(times,[symbol]*len(times),168)]+MINUTE


def exit_fill(path, rule, atr):
    """Arrays include the scheduled exit minute. Only its open may be used."""
    o,h,l,_ = path.T
    entry = o[0]
    if rule not in RULES or len(o)<2:
        raise ValueError("Unknown rule or empty trade")
    if rule=="hold":
        return len(o)-1,float(o[-1]),"time"
    target = entry*1.10 if rule in ("target10","bracket") else np.inf
    stop = entry*.95
    if rule=="stop3":
        stop = entry*.97
    elif rule=="atr":
        stop = max(0.,entry-3*atr)
    elif rule=="target10":
        stop = 0.
    elif rule in ("trail","armed"):
        # A high cannot move the stop until the next candle.
        peak = np.maximum.accumulate(np.r_[entry,h[:-2]])
        stop = peak*.95
        if rule=="armed":
            stop = np.where(peak>=entry*1.05,stop,entry*.95)
    hit = np.flatnonzero((l[:-1]<=stop)|(h[:-1]>=target))
    if not len(hit):
        return len(o)-1,float(o[-1]),"time"
    i = int(hit[0])
    level = float(stop[i]) if np.ndim(stop) else float(stop)
    if o[i]<=level:
        return i,float(o[i]),"stop"
    if o[i]>=target:
        return i,float(o[i]),"target"
    if l[i]<=level:
        return i,level,"stop"
    return i,target,"target"


def prepare(frames,start,end):
    trades = []
    for s, frame in frames.items():
        for stamp in signal_times(frame,s,start,end):
            t = int(stamp)
            # Fourteen full hourly true ranges before the decision.
            cut = t-MINUTE
            prior = frame.loc[cut-15*HOUR:cut-1,["high","low","close"]].to_numpy().reshape(15,60,3)
            last = prior[:-1,-1,2]
            atr = (np.maximum(prior[1:,:,0].max(1),last)-np.minimum(prior[1:,:,1].min(1),last)).mean()
            path = frame.loc[t:t+TERM,["open","high","low","close"]].to_numpy()
            if len(path)!=TERM//MINUTE+1 or not np.isfinite(path).all() or atr<=0:
                raise ValueError("Invalid path")
            trades.append((t,s,path,float(atr)))
    return sorted(trades,key=lambda v:(v[0],v[1]))


def simulate(trades,rule,start,end,scale=1.,*,decisions=None):
    fee,slip = FEE*scale,SLIP*scale
    cash = CAPITAL
    active = {}
    log = []
    # Each position contributes marked changes until its realized sale.
    changes = np.zeros((end-start)//MINUTE)
    for t,s,path,atr in trades:
        weight,exit_rule = (WEIGHT,rule) if decisions is None else decisions[t,s]
        if not 0 <= weight <= WEIGHT:
            raise ValueError("Invalid position size")
        if weight==0:
            continue
        for asset,(a,b,qty,bars,proceeds) in list(active.items()):
            if b<=t:
                cash += proceeds
                del active[asset]
        if s in active:
            raise ValueError("Overlapping entries")
        equity = cash+sum(qty*bars[(t-a)//MINUTE,0] for a,b,qty,bars,_ in active.values())
        # Size simultaneous orders from the same pre-order balance.
        if not log or log[-1]["t"]!=t:
            opening_equity = equity
        budget = opening_equity*weight
        if cash+1e-7<budget:
            raise ValueError("Insufficient cash")
        price = float(path[0,0])
        qty = budget/(price*(1+slip)*(1+fee))
        cash -= budget
        i,sale,why = exit_fill(path,exit_rule,atr)
        proceeds = qty*sale*(1-slip)*(1-fee)
        # Intrabar sales become available after that minute, scheduled exits at open.
        exit_at = t+i*MINUTE
        active[s]=(t,exit_at+(0 if why=="time" else MINUTE),qty,path,proceeds)
        j = (t-start)//MINUTE
        changes[j:j+i+1] += np.diff(np.r_[budget,path[:i,3]*qty,proceeds])
        cost = qty*(price-sale)+proceeds-budget
        log.append(dict(t=t,symbol=s,exit=exit_at,entry=price,sale=sale,why=why,
                        budget=float(budget),pnl=float(proceeds-budget),cost=float(-cost),
                        net=float(proceeds/budget-1),low=float(path[:-1,2].min()/price-1),
                        high=float(path[:-1,1].max()/price-1)))
    curve = np.r_[CAPITAL,CAPITAL+changes.cumsum()]
    if not np.isclose(curve[-1],cash+sum(v[-1] for v in active.values()),rtol=1e-10):
        raise ArithmeticError("Ledger mismatch")
    daily = curve[::1440]
    mid = daily[len(daily)//2]
    return dict(final=float(curve[-1]),net=float(curve[-1]/CAPITAL-1),
                dd=float((1-curve/np.maximum.accumulate(curve)).max()),
                costs=sum(x["cost"] for x in log),curve=daily.tolist(),history=log,
                halves=[float(mid/CAPITAL-1),float(curve[-1]/mid-1)])
