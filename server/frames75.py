"""Completed UTC candles only. Entries arrive one minute after hourly decisions."""
import numpy as np
import pandas as pd

from .panel26 import daily
from .exits73 import MINUTE, HOUR, DAY
from .phase74 import regime, POLICY

WEEK = 7*DAY
MONDAY = 4*DAY  # 1970-01-05
STAGES = ("original","macro","pullback","full")


def btc_history(minutes):
    # Phase 24 supplies daily warm-up before the Phase 61 minute archive starts.
    old = daily("BTCUSDT").close
    groups = minutes.close.groupby(minutes.index//DAY*DAY)
    recent = groups.last().where(groups.count()==1440)
    return pd.concat([old.loc[:recent.index.min()-1],recent],verify_integrity=True)


def trend(closes,cut):
    day = cut//DAY*DAY
    monday = (cut-MONDAY)//WEEK*WEEK+MONDAY
    def relative(end,count,step):
        raw = closes.reindex(pd.RangeIndex(end-count*step,end,DAY)).to_numpy()
        if not np.isfinite(raw).all() or (raw<=0).any():
            return None
        values = raw.reshape(count,-1)[:,-1]
        return float(values[-1]/values.mean()-1)
    return relative(monday,4,WEEK),relative(day,20,DAY)


def context(asset,btc,closes,entry):
    cut = entry-MINUTE
    if cut%HOUR:
        raise ValueError("Expected entry one minute after the hour")
    week,day = trend(closes,cut)
    boundary = cut//(4*HOUR)*(4*HOUR)
    begin = min(boundary-24*HOUR,cut-25*HOUR)
    window = asset.reindex(pd.RangeIndex(begin,cut,MINUTE))
    info = regime(btc,entry)
    result = dict(week=week,day=day,state=info["state"],hour=None,volume=None,dip=None,position=None)
    if not np.isfinite(window[["high","low","close","volume"]].to_numpy()).all():
        return result
    close = window.close.iloc[-1]
    peak = window.loc[:boundary-1,"high"].max()
    hour = window.iloc[-1500:]
    volumes = hour.volume.to_numpy().reshape(25,60).sum(axis=1)
    typical = np.median(volumes[:-1])
    small = window.iloc[-15:]
    low,high = small.low.min(),small.high.max()
    if typical<=0 or peak<=0 or hour.close.iloc[-61]<=0:
        return result
    result.update(dip=float((peak-close)/peak),hour=float(close/hour.close.iloc[-61]-1),
                  volume=float(volumes[-1]/typical),
                  position=float((close-low)/(high-low)) if high>low else None)
    return result


def reason(x):
    if x["state"]=="missing":
        return "missing"
    if not POLICY[x["state"]][0]:
        return "original"
    if any(x[k] is None for k in ("week","day","dip","hour","volume")):
        return "missing"
    if x["week"]<0 and x["day"]<0:
        return "macro"
    if not .005<=x["dip"]<=.05:
        return "pullback"
    if x["position"] is None or x["position"]<.5:
        return "full"
    return "accepted"


def policy(x,stage):
    original = POLICY[x["state"]]
    if stage=="original":
        return original
    why = reason(x)
    if why=="accepted" or (why in STAGES and STAGES.index(why)>STAGES.index(stage)):
        return original
    return (0,"skip")
