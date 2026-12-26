import numpy as np
import pandas as pd
from .sources27 import FIRST, END, DAY, bars

DATES = pd.Index(range(FIRST,END,7*DAY))
RULES = ("strength","breadth","flow","funding")


def funding_signal(rates,dates=DATES):
    answers = []
    for at in dates:
        # Saturday close is the last admissible instant for Monday entry.
        limit = at-DAY
        values = rates[rates.index<limit].tail(3)
        intervals = values.index.to_numpy()//(DAY//3)
        if not np.array_equal(intervals,np.arange(limit//(DAY//3)-3,limit//(DAY//3))):
            return None
        answers.append(float(values.mean()))
    return pd.Series(answers,index=dates)


def signals(close,volume,buy,dates=DATES):
    # Rows carry UTC day OPEN timestamps. Require the day to finish plus 24h.
    def known(x):
        return x.shift(2).loc[dates]
    liquid = known(volume.rolling(30).median())>=1_000_000
    strength = known(close.pct_change(28,fill_method=None)).where(liquid)
    flow = known(2*buy.rolling(7).sum()/volume.rolling(7).sum()-1).where(liquid)
    return strength,flow


def weights(score):
    return score.rank(axis=1,ascending=False,method="first").le(3).astype(float)/3


def targets(strength,flow,funding):
    w = weights(strength)
    positive = (strength>0).sum(axis=1)>strength.count(axis=1)/2
    return dict(strength=w,breadth=w.mul(positive,axis=0),flow=weights(flow),
                funding=None if funding is None else w.mul(funding<=.0001,axis=0))


def information(score,future):
    # Pairwise Spearman on eligible symbols for each week.
    y = future.where(score.notna())
    valid = y.count(axis=1)>=3
    a,b = score.rank(axis=1),y.rank(axis=1)
    a = a.sub(a.mean(axis=1),axis=0)
    b = b.sub(b.mean(axis=1),axis=0)
    corr = ((a*b).sum(axis=1)/np.sqrt((a*a).sum(axis=1)*(b*b).sum(axis=1)))[valid].dropna()
    return dict(n=len(corr),ic=float(corr.mean()) if len(corr) else None,
                positive=float((corr>0).mean()) if len(corr) else None)


def inputs(names,rates):
    series = {s:bars(s) for s in sorted(names)}
    def field(k):
        return pd.DataFrame({s:x[k] for s,x in series.items()})
    prices = field("open").loc[FIRST:END]
    strength,flow = signals(field("close"),field("volume"),field("buy"))
    future = (prices.shift(-7)/prices-1).loc[DATES]
    return prices,targets(strength,flow,funding_signal(rates)),dict(
        strength=information(strength,future),flow=information(flow,future))
