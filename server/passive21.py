import numpy as np
from .scenarios20 import SCENARIOS,after


def passive(markets,lo,hi,step):
    returns = []
    for bars in markets.values():
        if lo not in bars.index or hi-step not in bars.index:
            raise ValueError("Missing benchmark boundary")
        returns.append(bars.loc[hi-step,"close"]/bars.loc[lo,"open"]-1)
    gross = float(np.mean(returns))
    net = after(gross,*SCENARIOS["base"])
    return dict(cash=0.,hold=net,partial=.45*net,stress=after(gross,*SCENARIOS["stress"]))
