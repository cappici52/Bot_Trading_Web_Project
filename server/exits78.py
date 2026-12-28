"""Phase 78 offline exits. Sell legs share one entry and one seven-day slot."""
import numpy as np

from .exits73 import MINUTE, DAY, TERM, CAPITAL, FEE, SLIP, exit_fill

RULES = ("even","trail","partial","atr","decay")


def legs(path, base, rule, atr, scale=1.):
    """Return (fraction, minute, fill, reason). Protect only after observing the bar."""
    if base not in ("hold","stop5") or len(path)!=TERM//MINUTE+1:
        raise ValueError("Expected a Phase 74 position")
    end = len(path)-1
    entry = float(path[0,0])
    if rule in ("original","partial"):
        i,price,why = exit_fill(path,base,atr)
        if rule=="partial":
            target = entry*1.03
            # Original stop wins an ambiguous minute. No target after the exit.
            hits = np.flatnonzero(path[:i,1]>=target)
            if len(hits):
                j = int(hits[0])
                return [(.5,j,max(target,float(path[j,0])),"target"),(.5,i,price,why)]
        return [(1.,i,price,why)]
    peak = np.maximum.accumulate(np.r_[entry,path[:-2,1]])
    floor = .95*entry if base=="stop5" else 0.
    if rule=="even":
        fee,slip = FEE*scale,SLIP*scale
        level = entry*(1+fee)*(1+slip)/((1-fee)*(1-slip))
        stop = np.where(peak>=entry*1.03,level,floor)
    elif rule=="trail":
        stop = np.maximum(floor,peak*.95)
    elif rule=="atr":
        if not np.isfinite(atr) or atr<=0:
            raise ValueError("Invalid closed-hour ATR")
        stop = np.maximum(floor,peak-3*atr)
    elif rule=="decay":
        stop = entry*(.95+.04*np.arange(end)/end)
    else:
        raise ValueError("Unknown policy")
    hits = np.flatnonzero(path[:-1,2]<=stop)
    if len(hits):
        j = int(hits[0])
        return [(1.,j,float(min(stop[j],path[j,0])),"stop")]
    return [(1.,end,float(path[-1,0]),"time")]


def replay(trades, decisions, start, end, rule, scale=1.):
    fee,slip = FEE*scale,SLIP*scale
    cash = CAPITAL
    changes = np.zeros((end-start)//MINUTE)
    active,log = [],[]
    for t,s,path,atr in trades:
        weight,base = decisions[t,s]
        if not weight:
            continue
        if not log or log[-1]["t"]!=t:
            # Only settled legs fund new positions. Mark open quantities at this open.
            cash += sum(v for _,release,_,_,v in active if release<=t)
            active = [a for a in active if a[1]>t]
            equity = cash+sum(q*p[(t-at)//MINUTE,0] for at,_,q,p,_ in active)
        budget = float(equity*weight)
        if budget<=0 or budget>cash+1e-7:
            raise ValueError("Invalid simulated budget")
        cash -= budget
        price = float(path[0,0])
        qty = budget/((1+slip)*(1+fee))
        fills = legs(path,base,rule,atr,scale)
        total = cost = 0.
        for fraction,i,sale,why in fills:
            q = qty*fraction/price
            proceeds = q*sale*(1-slip)*(1-fee)
            release = t+(i+int(why!="time"))*MINUTE
            active.append((t,release,q,path,proceeds))
            total += proceeds
            cost += fraction*budget-proceeds+q*(sale-price)
            j = (t-start)//MINUTE
            changes[j:j+i+1] += np.diff(np.r_[fraction*budget,path[:i,3]*q,proceeds])
        log.append(dict(t=t,symbol=s,budget=budget,net=total/budget-1,cost=cost,fills=fills))
    curve = np.r_[CAPITAL,CAPITAL+changes.cumsum()]
    if not np.isclose(curve[-1],cash+sum(a[-1] for a in active),rtol=1e-10):
        raise ArithmeticError("Unbalanced exits")
    daily = curve[::1440]
    mid = daily[len(daily)//2]
    return dict(net=float(curve[-1]/CAPITAL-1),cost=sum(r["cost"] for r in log),
                dd=float((1-curve/np.maximum.accumulate(curve)).max()),
                halves=[float(mid/CAPITAL-1),float(curve[-1]/mid-1)],
                curve=daily.tolist(),log=log)
