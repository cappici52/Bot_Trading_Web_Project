"""Historical weekly allocation. No production order or feed dependency."""
from contextlib import closing
import numpy as np
import pandas as pd

from .archive24 import DB
from .archive42 import inputs
from .protocol42 import ROOT as PRIOR, calendar, BTC, DAY
from .strategy_forward import open_readonly

ROOT = PRIOR.parent/"phase43"
REPORT = ROOT/"regimes.json"
ETH = "ETHUSDT"
STATES = ("down","volatile","range","alts","bitcoin")


def source(panel):
    dates,names = calendar(panel)
    opens,close,volume = inputs(panel)
    # ETH is a context series only outside the familiar basket.
    if panel=="assets":
        with closing(open_readonly(DB)) as db:
            eth = pd.read_sql_query("SELECT t,c FROM bars WHERE s=? AND t BETWEEN ? AND ? ORDER BY t",
                                    db, params=(ETH,int(close.index[0]),int(close.index[-1])),index_col="t").c
    elif panel=="both":
        eth = inputs("time")[1][ETH]
    else:
        eth = close[ETH]
    eth = eth.reindex(close.index)
    needed = eth.loc[dates[0]-32*DAY:]
    if not np.isfinite(needed).all() or not (needed>0).all():
        raise ValueError("Missing ETH context")
    return opens.loc[dates,list(names)],close,volume,eth


def state(trend,vol,corr,breadth,relative,eligible):
    if not np.isfinite([trend,vol,corr,breadth,relative]).all():
        raise ValueError("Unavailable market evidence")
    if trend < -.03:
        return "down"
    if vol>=.04 or (corr>=.80 and vol>=.025):
        return "volatile"
    if trend<=.03:
        return "range"
    if breadth>=.60 and relative>0 and eligible>=3:
        return "alts"
    return "bitcoin"


def plan(dates,close,volume,eth):
    btc = close[BTC]
    alt = close.drop(columns=BTC)
    returns = close.pct_change(fill_method=None)
    momentum = close.pct_change(30,fill_method=None)
    liquid = volume[alt.columns].rolling(30).median()>=1_000_000
    trend = btc/btc.rolling(200).mean()-1
    relative = (eth/btc).pct_change(30,fill_method=None)
    signals = []
    for t in dates[:-1]:
        if pd.Timestamp(t,unit="ms",tz="UTC").weekday()!=0:
            continue
        cut = t-2*DAY
        r = returns.loc[cut-29*DAY:cut]
        if len(r)!=30 or not np.isfinite(r.to_numpy()).all():
            raise ValueError("Incomplete correlation window")
        matrix = r.corr().to_numpy()
        corr = float(matrix[np.triu_indices(len(matrix),1)].mean())
        vol = float(r[BTC].std(ddof=1))
        m = momentum.loc[cut]
        ahead = m[alt.columns]>m[BTC]
        breadth = float(ahead.mean())
        valid = ahead & liquid.loc[cut] & (m[alt.columns]>0)
        ranked = m[alt.columns][valid].sort_values(ascending=False,kind="stable").index.tolist()
        gap,ratio = float(trend.at[cut]),float(relative.at[cut])
        regime = state(gap,vol,corr,breadth,ratio,len(ranked))
        signals.append(dict(at=int(t),cut=int(cut),trend=gap,vol=vol,corr=corr,
                            breadth=breadth,relative=ratio,leaders=ranked[:3],state=regime))
    return signals


def allocation(signal,policy):
    if policy=="trend":
        return {BTC:1.} if signal["trend"]>0 else {}
    regime = signal["state"]
    if regime=="alts":
        return {s:1/3 for s in signal["leaders"]}
    if regime=="down":
        return {}
    if regime=="volatile":
        return {BTC:.25}
    if regime=="range":
        return {BTC:.5}
    if regime=="bitcoin":
        return {BTC:1.}
    raise ValueError("Unknown regime")
