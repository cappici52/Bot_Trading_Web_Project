import pandas as pd
import numpy as np
from .history23 import HOUR


def classify(c):
    fast = c.ewm(span=48,adjust=False).mean()
    slow = c.ewm(span=200,adjust=False,min_periods=200).mean()
    up = ((fast>1.01*slow)&(c>slow)).sum(axis=1)
    down = ((fast<.99*slow)&(c<slow)).sum(axis=1)
    week = c.pct_change(168,fill_method=None).median(axis=1)
    mode = np.select([slow.isna().any(axis=1),(up>=2)&(week>.05),up>=2,down>=2],
                     ["unknown","strong","up","down"],default="range")
    return pd.DataFrame(dict(mode=mode,up=up,down=down,week=week),index=c.index)


def segments(c):
    return c.groupby(c.index.to_series().diff().ne(HOUR).cumsum())
