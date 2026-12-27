"""Registered BTC-relative daily rotation. No connection to the execution engine."""
import hashlib
import json
import numpy as np
import pandas as pd

from .archive57 import BTC, DAY, DEV, NEW, ROOT as PRIOR, history, verify_cutoff
from .panel26 import daily
from .cost27 import rebalance

ROOT = PRIOR.parent/"phase65"
CAPITAL = 10000.
LOOKBACKS = (7,30,90)
HOLDS = (7,14,30)
GRID = {f"{m}/{h}":(m,h) for m in LOOKBACKS for h in HOLDS}
WINDOWS = {"dev":("2021-05-01","2023-12-31",tuple(s for s in DEV if s!=BTC)),
           "test":("2024-02-01","2025-07-31",NEW)}
PLAN = dict(version=1,windows=WINDOWS,capital=CAPITAL,grid=GRID,fee=.0015,stress=.00225,
            entry="UTC open two dates after signal close, three equal slots, empty slots cash",
            rule="positive return above BTC, 30-day median quote volume >= 1M USDT, symbol tie-break",
            cost="charge turnover including terminal liquidation",
            select="highest stressed development total, grid order on ties",
            gates="both panels: positive both halves, stressed positive, beat BTC both costs, DD <=30%, "
                  "positive stressed log-growth lower bounds vs cash and BTC, 30d blocks 10000 draws .05/36")
RAW = json.dumps(PLAN,sort_keys=True)
ID = hashlib.sha256(RAW.encode()).hexdigest()


def register():
    verify_cutoff()
    a,b = WINDOWS.values()
    if set(a[2])&set(b[2]) or BTC in a[2]+b[2] or a[1]>=b[0]:
        raise ValueError("Invalid panels")
    ROOT.mkdir(parents=True,exist_ok=True)
    path = ROOT/"protocol.json"
    if not path.exists():
        with path.open("x",encoding="utf8") as f:
            f.write(RAW)
    if path.read_text(encoding="utf8")!=RAW:
        raise ValueError("Protocol changed")


def inputs(key):
    first,last,assets = WINDOWS[key]
    start,end = [int(pd.Timestamp(d,tz="UTC").timestamp()*1000) for d in (first,last)]
    index = pd.RangeIndex(start-(max(LOOKBACKS)+2)*DAY,end+DAY,DAY)
    frames = {}
    for s in (BTC,*assets):
        raw = daily(s) if key=="dev" else history("check",s)
        x = raw.reindex(index)[["open","close","volume"]]
        if not np.isfinite(x.to_numpy()).all() or (x<=0).any().any():
            raise ValueError("Incomplete daily history "+s)
        frames[s] = x
    prices,close,volume = [pd.DataFrame({s:x[k] for s,x in frames.items()}) for k in frames[BTC]]
    return prices.loc[start:],close,volume


def momentum(close,volume,days):
    strength = close.pct_change(days,fill_method=None)
    liquid = volume.rolling(30).median()>=1_000_000
    mask = liquid & (strength>0) & strength.gt(strength[BTC],axis=0)
    return strength.where(mask).shift(2)


def targets(scores, dates, hold):
    plans = {}
    for t in dates[:-1:hold]:
        row = scores.loc[t].dropna()
        names = sorted(row.index,key=lambda s:(-row[s],s))[:3]
        plans[t] = {s:1/3 for s in names}
    return plans


def simulate(prices,plans,rate):
    if prices.index[0] not in plans or not np.isfinite(prices.to_numpy()).all() or (prices<=0).any().any():
        raise ValueError("Missing opening decision or invalid prices")
    cash,fees,turnover = CAPITAL,0.,0.
    units = np.zeros(len(prices.columns))
    curve,history = [],[]
    for t,p in zip(prices.index,prices.to_numpy(),strict=True):
        values = units*p
        final = t==prices.index[-1]
        if t in plans or final:
            allocation = {} if final else plans[t]
            if not set(allocation).issubset(prices.columns):
                raise ValueError("Outside panel")
            w = np.array([allocation.get(s,0.) for s in prices.columns])
            values,cash,traded,fee = rebalance(values,cash,w,rate)
            fees += fee
            turnover += traded
            units = values/p
            if not final:
                history.append(dict(at=int(t),assets=list(allocation),cash=float(cash),
                                    fee=float(fee),value=float(values.sum()+cash)))
        curve.append(float(values.sum()+cash))
    return np.asarray(curve),dict(fees=float(fees),turnover=float(turnover),history=history)
