"""Phase 18 executable policy definitions and isolated historical event replay."""
import numpy as np
import pandas as pd

from .horizons import DAY, STYLES

POLICIES = ("fixed","atr","staged")
FEE = .001
SLIP = .0005  # historical half-spread and slippage
BREAKEVEN = (1+SLIP)*(1+FEE)/((1-SLIP)*(1-FEE))


def sizing(style,atr,volatile,policy):
    base = style.stop/100
    risk = base if policy=="fixed" else float(np.clip(2*atr,.5*base,1.75*base))
    # Require two modeled round trips of room to the 2R target.
    fraction = min(.15,.005/(risk+.003))*(.5 if volatile else 1)
    return risk,fraction if risk>=.003 else 0.


def floor_price(entry,risk,peak,policy):
    if policy=="fixed":
        return entry*(1-risk)
    floor = max(entry*(1-risk),peak*(1-risk))
    if peak>=entry*(1+risk):
        floor = max(floor,entry*BREAKEVEN)
    return floor


def target_price(entry,risk,stage,policy):
    return entry*(1+(stage if policy=="staged" else 2)*risk)


def online(t):
    return (t//3600000+7)%24>=12


def replay(bars,table,style,rule,policy,lo,hi,noon=False):
    times = bars.index.to_numpy()
    o,h,l = [bars[k].to_numpy() for k in ("open","high","low")]
    atr,state = table.atr.to_numpy(),table.state.to_numpy()
    limit = style.bars
    # Each time slice starts flat. Leave a full horizon and possible overnight wait.
    pad = (limit+1)*style.step+(DAY//2 if noon else 0)
    candidates = np.flatnonzero(table[rule].to_numpy()&(times>=lo)&(times<hi-pad))
    busy = -1
    records = []
    for i in candidates:
        start = i+1
        end = start+limit
        if start<=busy or end>=len(times) or times[end]-times[i]!=(limit+1)*style.step:
            continue
        if noon:
            if not online(times[start]):
                continue
            while end<len(times) and not online(times[end]):
                end+=1
            if end>=len(times) or times[end]>=hi or times[end]-times[i]!=(end-i)*style.step:
                continue
        risk,size = sizing(style,atr[i],state[i]=="volatile",policy)
        if not size:
            continue
        price = o[start]
        entry = price*(1+SLIP)
        peak = price
        remaining,stage,value = 1.,1,0.
        reason = "time"
        worst = 0.
        for j in range(start,end):
            if noon and not online(times[j]):
                worst = min(worst,value+remaining*l[j]/price-1)
                continue
            floor = floor_price(entry,risk,peak,policy)
            stop = l[j]<=floor
            mark = min(o[j],floor) if stop else l[j]
            worst = min(worst,value+remaining*mark/price-1)
            if stop:
                value += remaining*mark/price
                reason = "stop" if floor<entry else "protected"
                remaining = 0
                break
            while remaining and h[j]>=target_price(entry,risk,stage,policy):
                sold = 1/3 if policy=="staged" and stage<3 else remaining
                value += sold*target_price(entry,risk,stage,policy)/price
                remaining -= sold
                stage += 1
            if not remaining:
                reason = "target"
                break
            peak = max(peak,h[j])
        if remaining:
            j = end
            value += remaining*o[end]/price
        busy = j
        net = value/BREAKEVEN-1
        stress = value*(1-SLIP-.0005)*(1-FEE-.0005)/((1+SLIP+.0005)*(1+FEE+.0005))-1
        records.append((times[start],times[j],size,net,stress,state[i],reason,min(net,(1+worst)/BREAKEVEN-1)))
    return pd.DataFrame(records,columns=["at","exit","size","net","stress","state","reason","adverse"])
