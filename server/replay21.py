import numpy as np
import pandas as pd
from .cooldown21 import COOLDOWN,unlocked
from .exits21 import trade
from .rotation21 import rotate
from .setups21 import signals
from .horizons import STYLES

DETAIL = dict(zip("ABCDE","AABCD"))
RULES = ("base","first","cool","pullback","retest","rotate","cool_run","pullback_run","retest_run")
COLUMNS = ["symbol","at","exit","gross","reason","net","stress","adverse","size","state"]


def prepare(markets,detail,role):
    style = STYLES[role]
    step = style.step
    tables = {s:signals(b,style) for s,b in markets.items()}
    rotate(tables)
    common = None
    for s,b in markets.items():
        idx = b.index[40*style.factor:].intersection(detail[s].index)
        common = idx if common is None else common.intersection(idx)
    if not len(common):
        raise ValueError("No common observations")
    return tables,int(common.min()),int(common.max())+step


def replay(tables,markets,role,rule,lo,hi,fine=True):
    style = STYLES[role]
    step = style.step
    sub = STYLES[DETAIL[role]].step if fine else step
    ratio = step//sub
    runner = rule.endswith("_run")
    key = rule.removesuffix("_run")
    cooldown = 0 if key in ("base","first") else COOLDOWN
    rows = []
    for s,bars in markets.items():
        x = tables[s]
        data = (bars.index.to_numpy(),*(bars[k].to_numpy() for k in ("open","high","low")))
        times = data[0]
        proposals = x.index[x[key].eq(True)]+step
        exits = set(x.index[x["leave" if key=="rotate" else "sell"].eq(True)]+step)
        busy = None
        for at in proposals:
            if at<lo or at+2*style.bars*step>=hi or not unlocked(at,busy,step,cooldown):
                continue
            j = np.searchsorted(times,at)
            end = j+2*style.bars*ratio
            if end>=len(times) or times[j]!=at or times[end]!=at+2*style.bars*step:
                continue
            record = trade(data,j,ratio,style,exits,runner)
            busy = record["exit"]
            rows.append(dict(symbol=s,**record))
    return pd.DataFrame(rows,columns=COLUMNS).sort_values("exit",kind="stable")
