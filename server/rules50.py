"""Fixed regime policy. Historical observations only, never submitted as orders."""
import math
import numpy as np
from .rules46 import PROTOCOL
from .rules49 import CAPITAL, compare as fixed

TARGETS = {"strong":1., "fading":.70, "sideways":.40, "down":0., "recovery":.50}
STEP = .25
BAND = .05


def regime(row):
    short, medium, long = (row[f"trend{n}"] for n in (7,14,28))
    if short and medium and long:
        return "strong"
    if not (short or medium or long):
        return "down"
    if long and (short or medium):
        return "fading"
    if short:
        return "recovery"
    return "sideways"


def adjust(cash, btc, price, goal, fee):
    """Trade to a post-cost weight, charging only on the exchanged notional."""
    nav = cash+btc*price
    current = btc*price/nav
    gap = goal-current
    if goal == 0:
        return cash+btc*price*(1-fee),0.,btc*price*fee
    elif abs(gap)<BAND:
        return cash,btc,0.
    else:
        change = max(-STEP,min(STEP,gap))
    target = current+change
    delta = nav*change/(1+math.copysign(fee,change)*target)
    cost = abs(delta)*fee
    return max(0.,cash-delta-cost),max(0.,btc+delta/price),cost


def simulate(rows, fee, *, target_limit=None, policy=None):
    cash, btc, costs, previous = float(CAPITAL),0.,0.,float(CAPITAL)
    trades = 0
    series = []
    for i,row in enumerate(rows):
        if row is None:
            series.append(None)
            continue
        start,end = row["open"],row["end"]
        if not (0<start<math.inf and 0<end<math.inf):
            raise ValueError("Invalid BTC price")
        state = regime(row)
        old = btc
        goal = TARGETS[state]
        if policy is not None:
            goal = policy(i,row,goal,btc>0)
            if not 0<=goal<=1:
                raise ValueError("Invalid policy target")
        if target_limit is not None:
            limit = target_limit(row)
            if not 0<=limit<=1:
                raise ValueError("Invalid allocation limit")
            goal = min(goal,limit)
        cash,btc,cost = adjust(cash,btc,start,goal,fee)
        trades += int(cost>0)
        weight = btc*start/(cash+btc*start)
        change = (btc-old)*start
        value = cash+btc*end*(1-fee)
        if i+1==len(rows) or rows[i+1] is None:
            cost += btc*end*fee
            trades += int(btc>0)
            cash,btc = value,0.
        costs += cost
        series.append(dict(state=state,weight=weight,change=change,nav=value,
                           daily=value/previous-1,cost=cost))
        previous = value
    return series,dict(net=previous/CAPITAL-1,costs=costs,trades=trades)


def compare(rows):
    baseline = fixed(rows)
    series, stats = simulate(rows,PROTOCOL["cost"])
    stats["stress"] = simulate(rows,PROTOCOL["stress"])[1]["net"]
    valid = np.array([s is not None for s in series])
    values = np.array([s["nav"] for s in series if s])
    path = np.r_[CAPITAL,values]
    stats["dd"] = float((path/np.maximum.accumulate(path)-1).min())
    stats["exposure"] = float(np.mean([s["weight"] for s in series if s]))
    base = np.r_[CAPITAL,[v for v in baseline["paths"]["100"] if v is not None]]
    passive = np.diff(base)/base[:-1]
    daily = np.diff(path)/path[:-1]
    for key,mask in (("up",passive>0),("down",passive<0)):
        stats[key] = float(daily[mask].sum()/passive[mask].sum()) if mask.any() else None
    full = np.r_[CAPITAL,[s["nav"] if s else np.nan for s in series]]
    stats["worst"] = None
    if len(rows)>=30:
        complete = np.convolve(valid.astype(int),np.ones(30,dtype=int),"valid")==30
        # A fresh segment starts with the cash balance from the previous segment.
        last = np.maximum.accumulate(np.where(np.isfinite(full),np.arange(len(full)),0))
        windows = (full[30:]/full[last[:-30]]-1)[complete]
        if windows.size:
            stats["worst"] = float(windows.min())
    groups = {}
    states = np.array([s["state"] for s in series if s])
    for key in TARGETS:
        mask = states==key
        groups[key] = dict(n=int(mask.sum()),mean=float(daily[mask].mean()) if mask.any() else None,
                           btc=float(passive[mask].mean()) if mask.any() else None)
    refs = ("100","70","cash")
    return dict(n=baseline["n"],total=len(rows),series=series,groups=groups,
                stats={"dynamic":stats,**{k:baseline["stats"][k] for k in refs}},
                paths={k:baseline["paths"][k] for k in refs})
