import numpy as np
import pandas as pd
from .audit22 import HOUR,STEP
from .cooldown21 import unlocked
from .scenarios20 import SCENARIOS,after


def follow(bars,start,finish,states):
    mark = peak = bars.open.iloc[start]
    entry = mark*1.0005
    floor = entry*.98
    for j in range(start,finish):
        stamp = bars.index[j]
        if bars.low.iloc[j]<=floor:
            return stamp,min(floor,bars.open.iloc[j]),"trail" if floor>entry else "stop"
        peak = max(peak,bars.high.iloc[j])
        if peak>=entry*1.02:
            boundary = (stamp+STEP)//HOUR*HOUR
            atr = states.at[boundary,"atr"]
            if np.isfinite(atr):
                floor = max(floor,entry*1.003005,peak-np.clip(3*atr,.01*peak,.05*peak))
    return bars.index[finish],bars.open.iloc[finish],"time"


def dynamic(symbol,bars,signal,states):
    rows = []
    busy = None
    for at in signal.index[signal]+HOUR:
        if not unlocked(at,busy,HOUR):
            continue
        start = bars.index.searchsorted(at)
        finish = start+144*4
        if (finish>=len(bars) or bars.index[start]!=at or bars.index[finish]!=at+144*HOUR):
            continue
        end,price,reason = follow(bars,start,finish,states)
        gross = price/bars.open.iloc[start]-1
        rows.append(dict(symbol=symbol,at=at,exit=end,reason=reason,gross=gross,
                         net=after(gross,*SCENARIOS["base"]),stress=after(gross,*SCENARIOS["stress"])))
        busy = end
    return pd.DataFrame(rows,columns=["symbol","at","exit","reason","gross","net","stress"])
