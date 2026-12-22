"""One research event per technical proposal. Consume outcomes in trade order."""
import numpy as np
import pandas as pd

from .horizons import STYLES
from .meta_features import prepared


def replay(bars, style, sell, proposals, stops, strategy="fixed", levels=None):
    cfg = style.settings()
    o,h,l,c = (bars[k].to_numpy() for k in ("open","high","low","close"))
    times = bars.index.to_numpy()
    fee = cfg.fee_bps/10000
    slip = (cfg.spread_bps/2+cfg.slippage_bps)/10000
    results = []
    for i in proposals:
        start = i+1
        finish = start+style.bars
        if finish>=len(o) or times[finish]-times[i]!=(style.bars+1)*style.step:
            continue
        risk = stops[i]
        entry = o[start]*(1+slip)
        peak = o[start]
        floor,target = entry*(1-risk),entry*(1+2*risk)
        if strategy=="zones":
            support,resistance = levels[i]
            if support<entry<resistance:
                floor = max(floor,support)
                target = min(target,resistance)
        proceeds,remaining,stage = 0.,1.,1
        exit_at,exit_price,reason = finish,o[finish],"time"
        for j in range(start,finish):
            if j>start and sell[j-1]:
                exit_at,exit_price,reason = j,o[j],"reversal"
                break
            bound = max(floor,peak*(1-risk))
            if l[j]<=bound:
                exit_at,exit_price,reason = j,min(o[j],bound),"trail" if bound>floor else "stop"
                break
            if strategy=="scale":
                while stage<=3 and h[j]>=entry*(1+stage*risk):
                    proceeds += entry*(1+stage*risk)/3
                    remaining = (3-stage)/3
                    stage += 1
                if not remaining:
                    exit_at,exit_price,reason = j,0.,"target"
                    break
            elif h[j]>=target:
                exit_at,exit_price,reason = j,target,"target"
                break
            peak = max(peak,h[j])
        realized = (proceeds+remaining*exit_price)/o[start]
        def net(extra):
            return realized*(1-slip-extra)*(1-fee-extra)/((1+slip+extra)*(1+fee+extra))-1
        size = min(.15,.0075/(risk+2*(fee+slip)))
        results.append((i,times[start],times[exit_at],net(0),net(.0005),size,reason))
    return pd.DataFrame(results,columns=["index","at","exit","net","stress","size","reason"])


def proposals(market, btc, role, symbol):
    style = STYLES[role]
    bars = market[role]
    x,buy,sell = prepared(market,btc,role)
    events = replay(bars,style,sell,np.flatnonzero(buy),np.full(len(x),style.stop/100))
    sample = x.iloc[events["index"].astype(int)].reset_index(drop=True)
    events["symbol"] = symbol
    return pd.concat([events,sample],axis=1),list(x.columns)


def take(events, mask=None):
    # A rejected proposal does not start a cooldown or consume a position.
    view = events if mask is None else events.loc[mask]
    held_until,chosen = {},[]
    for i,(s,at,exit_at) in enumerate(zip(view.symbol,view["at"],view.exit)):
        if at>held_until.get(s,-1):
            chosen.append(i)
            held_until[s] = exit_at
    return view.iloc[chosen].sort_values("exit",kind="stable")
