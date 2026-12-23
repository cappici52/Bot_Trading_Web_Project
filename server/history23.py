from contextlib import closing
import numpy as np
import pandas as pd
from .audit22 import HOUR
from .research19 import EDGE,SYMBOLS,development,open_readonly,verify_cutoff

START = 1640995200000  # 2022-01-01 UTC
END = 1725062400000  # 2024-08-31 UTC, exclusive
WARMUP = 30*24


def align(markets,start,end):
    if set(markets)!=set(SYMBOLS):
        raise ValueError("Missing asset")
    fields = {}
    for name in ("open","close"):
        x = pd.concat({s:markets[s][name] for s in SYMBOLS},axis=1).sort_index()
        x = x[(x.index>=start-WARMUP*HOUR)&(x.index<end)].dropna()
        if (x.empty or not x.index.is_unique or (x.index%HOUR!=0).any()
                or not np.isfinite(x.to_numpy()).all() or (x<=0).any().any()):
            raise ValueError("Invalid market data")
        fields[name] = x
    o,c = fields.values()
    if not o.index.equals(c.index) or start not in o.index or end-HOUR not in o.index:
        raise ValueError("Incomplete boundaries")
    return o,c


def history():
    verify_cutoff()
    with closing(open_readonly(EDGE/"history.sqlite3")) as db:
        return align(development(db,"D"),START,END)
