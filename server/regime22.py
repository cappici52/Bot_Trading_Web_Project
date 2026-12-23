import numpy as np
import pandas as pd
from .audit22 import HOUR


def indicators(b):
    c = b.close
    tr = pd.concat([b.high-b.low,(b.high-c.shift()).abs(),(b.low-c.shift()).abs()],axis=1).max(axis=1)
    atr = tr.rolling(14).mean()
    fast = c.ewm(span=48,adjust=False).mean()
    slow = c.ewm(span=200,adjust=False,min_periods=200).mean()
    up = (fast>slow+atr)&(c>slow)
    down = (fast<slow-atr)&(c<slow)
    return pd.DataFrame(dict(state=np.select([slow.isna(),up,down],["unknown","up","down"],default="range"),
        atr=atr,volumeRatio=b.volume/b.volume.shift().rolling(24).mean().replace(0,np.nan)))


def regimes(b):
    parts = b.groupby(b.index.to_series().diff().ne(HOUR).cumsum())
    x = pd.concat([indicators(g) for _,g in parts])
    x.index = x.index+HOUR
    return x
