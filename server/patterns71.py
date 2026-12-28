"""Closed UTC hour features and disjoint forward returns from verified minute bars."""
import numpy as np
import pandas as pd

from .archive61 import MINUTE
from .planner35 import FEE, SLIP, HOUR

RULES = ("breakout", "pullback", "reversion")
FILTERS = ("price", "volume", "pressure")
GRID = [r+"-"+f for r in RULES for f in FILTERS]
SESSIONS = ("00–08", "08–16", "16–24")
REGIMES = ("up", "flat", "down")
MOVES = ("surge", "quiet", "drop")


def features(bars):
    """Index each observation by the hour immediately after the signal candle."""
    c = bars.close
    prior = c.shift()
    ref = prior.rolling(24)
    ret = c/prior-1
    daily = c/c.shift(24)-1
    sd = ref.std(ddof=0)
    median = bars.volume.shift().rolling(24).median()
    x = pd.DataFrame(index=bars.index)
    x["change"] = ret
    x["daily"] = daily
    x["relative"] = bars.volume/median.where(median>0)
    x["buyShare"] = bars.buy/bars.volume.where(bars.volume>0)
    x["regime"] = np.select([daily>.01,daily<-.01],["up","down"],default="flat")
    x["breakout"] = c > bars.high.shift().rolling(24).max()
    x["pullback"] = (daily>.01) & (ret<=-.003) & (c>ref.mean())
    x["reversion"] = (sd>0) & (c<ref.mean()-2*sd)
    for rule in RULES:
        active = x[rule]
        x[rule+"-price"] = active
        x[rule+"-volume"] = active & (x.relative>=1.5)
        x[rule+"-pressure"] = active & (x.relative>=1.5) & (x.buyShare>=.55)
    x.index = x.index+HOUR
    return x


def net(gross, scale=1.):
    return (1+gross)*(1-scale*FEE)*(1-scale*SLIP)/((1+scale*FEE)*(1+scale*SLIP))-1


def samples(frame, symbol, start, end):
    # Include 25 completed hours for the earliest signal. Never impute missing minutes.
    idx = pd.RangeIndex(start-25*HOUR,end,MINUTE)
    data = frame.reindex(idx)
    grouped = data.groupby(data.index//HOUR*HOUR)
    bars = grouped.agg({"high":"max","close":"last","volume":"sum","buy":"sum"})
    complete = grouped["open"].count().eq(60) & grouped.count().eq(60).all(axis=1)
    bars.loc[~complete] = np.nan
    x = features(bars).reindex(pd.RangeIndex(start,end-HOUR,HOUR))
    # Delay one full minute, then hold for exactly 60 minutes.
    first = data.open.reindex(x.index+MINUTE).to_numpy()
    last = data.open.reindex(x.index+MINUTE+HOUR).to_numpy()
    x["gross"] = last/first-1
    ok = complete.rolling(25).sum().shift().eq(25) & complete & complete.shift(-1,fill_value=False)
    x = x.loc[ok.reindex(x.index,fill_value=False)].dropna()
    x["normal"] = net(x.gross)
    x["stress"] = net(x.gross,1.5)
    x["move"] = np.select([x.gross>=.01,x.gross<=-.01],["surge","drop"],default="quiet")
    x["symbol"] = symbol
    x["session"] = np.array(SESSIONS)[((x.index//HOUR+7)%24)//8]
    return x
