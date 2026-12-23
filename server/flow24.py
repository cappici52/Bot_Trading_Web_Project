import pandas as pd
import numpy as np
from .archive24 import DAY

FIELDS = ["momentum","vol","pressure","volume","btc","corr"]


def features(df):
    parts = []
    for s,x in df.groupby(level="s"):
        x = x.droplevel("s").sort_index()
        group = x.index.to_series().diff().ne(DAY).cumsum()
        x["delta"] = 2*x.b-x.v
        g = x.groupby(group)
        x["cvd"] = g.delta.cumsum()
        x["pressure"] = g.delta.transform(lambda d:d.rolling(7).sum()) / g.v.transform(lambda v:v.rolling(7).sum())
        x["momentum"] = g.c.pct_change(7,fill_method=None)
        x["volume"] = np.log(x.v/g.v.transform(lambda v:v.rolling(30).mean()))
        x["liquid"] = g.v.transform(lambda v:v.rolling(30).median()) >= 5e6
        x["ret"] = g.c.pct_change(fill_method=None)
        x["vol"] = x.ret.rolling(30).std()
        x["target"] = g.c.shift(-1)/g.o.shift(-1)-1
        x["s"] = s
        parts.append(x)
    data = pd.concat(parts)
    market = data[data.s=="BTCUSDT"]
    data["btc"] = market.momentum.reindex(data.index)
    data["corr"] = pd.concat([p.ret.rolling(30).corr(market.ret.reindex(p.index))
                              for p in parts]).to_numpy()
    return data.replace([np.inf,-np.inf],np.nan)
