"""BTC-relative selection on the previously defined development panel only."""
from contextlib import closing
import numpy as np
import pandas as pd

from .archive24 import START, DAY, DB
from .panel26 import DEV, verify_cutoff
from .strategy_forward import open_readonly
from .contract38 import ROOT as PRIOR

ROOT = PRIOR.parent/"phase41"
REPORT = ROOT/"rotation.json"
FIRST = 1635724800000  # Monday 1 November 2021
END = 1717200000000  # liquidate 1 June 2024 UTC
BTC = "BTCUSDT"
DATES = pd.RangeIndex(FIRST,END+DAY,DAY)


def history():
    verify_cutoff()
    expected = pd.RangeIndex(START,END+DAY,DAY)
    with closing(open_readonly(DB)) as db:
        db.execute("BEGIN")
        frames = {}
        for symbol in DEV:
            x = pd.read_sql_query("SELECT t,o,c,v FROM bars WHERE s=? AND t BETWEEN ? AND ? ORDER BY t",
                                  db,params=(symbol,START,END), index_col="t")
            if not x.index.equals(expected) or not np.isfinite(x.to_numpy()).all() or (x<=0).any().any():
                raise ValueError("Missing or invalid history for "+symbol)
            frames[symbol] = x
    return tuple(pd.DataFrame({s:x[k] for s,x in frames.items()}) for k in ("o","c","v"))


def signals(close, volume):
    # A full UTC day between the last close and the simulated rebalance open.
    mom = close.pct_change(90,fill_method=None)
    liquid = volume.rolling(30).median() >= 1_000_000
    eligible = liquid & (mom>0) & mom.gt(mom[BTC],axis=0)
    scores = mom.where(eligible).shift(2)
    risk_on = (close[BTC]>close[BTC].rolling(200).mean()).shift(2,fill_value=False)
    return scores, risk_on


def schedule(period):
    utc = pd.to_datetime(DATES[:-1],unit="ms",utc=True)
    return DATES[:-1][utc.weekday==0 if period=="weekly" else utc.day==1]


def choose(ranking, held, k, buffer):
    keep = [s for s in ranking[:k+2] if s in held] if buffer else []
    return (keep+[s for s in ranking if s not in keep])[:k]


def ranks(scores, dates):
    return {int(t):scores.loc[t].dropna().sort_values(ascending=False,kind="stable").index.tolist()
            for t in dates}
