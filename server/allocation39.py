"""Daily close decisions, next UTC open. Historical research only."""
import numpy as np
import pandas as pd

from .contract38 import FIRST, TEST, END, HOUR, SYMBOLS, ROOT as PRIOR, load

ROOT = PRIOR.parent/"phase39"
DAY = 24*HOUR
CAPITAL = 10000.
COST = .0015
SPLIT = 1722470400000  # final twelve months
RULES = ("hold", "half", "trend", "channel", "ladder")
GATES = dict(near=.05, reduction=.20)


def daily(symbol):
    x = load(symbol)
    # Only the UTC opening and closing observations are needed, never intraday extrema.
    times = pd.RangeIndex(FIRST, END, DAY)
    return pd.DataFrame(dict(open=x.open.loc[times].to_numpy(),
                             close=x.close.loc[times+DAY-HOUR].to_numpy()), index=times)


def decisions(close):
    """NaN means keep the existing units. Zero explicitly sells to cash."""
    sma = {n:close.rolling(n).mean() for n in (50,60,120,150,180)}
    monday = pd.to_datetime(close.index+DAY, unit="ms", utc=True).weekday == 0
    upper = close.shift().rolling(90).max()
    lower = close.shift().rolling(45).min()
    channel = pd.Series(np.select([close>upper,close<lower],[1.,0.],default=np.nan),
                        index=close.index).ffill().fillna(0.)
    trend = (sma[50]>sma[150]).astype(float)
    ladder = sum((close>sma[n]).astype(float) for n in (60,120,180))/3
    return pd.DataFrame(dict(trend=trend.where(monday), channel=channel,
                             ladder=ladder.where(monday))).shift(1)


def orders(x):
    y = decisions(x.close).loc[TEST:].copy()
    y["hold"] = np.nan
    y["half"] = np.nan
    y.loc[TEST, ["hold","half"]] = [1.,.5]
    return y


def replay(x, targets, cost, initial):
    cash, units, fees, buys, sells = initial, 0., 0., 0, 0
    marks, invested = [], []
    for (o,c), target in zip(x[["open","close"]].itertuples(index=False,name=None), targets, strict=True):
        if np.isfinite(target):
            if not 0 <= target <= 1:
                raise ValueError("Only spot weights permitted")
            equity = cash+units*o
            delta = equity*target-units*o
            # Exact post-cost target, no borrowing. Ignore tiny weekly tier adjustments.
            if abs(delta)>1e-9 and (target in (0,1) or abs(delta)/equity >= .05):
                value = delta/(1+np.sign(delta)*cost*target)
                fee = abs(value)*cost
                cash -= value+fee
                units += value/o
                fees += fee
                buys += int(value>0)
                sells += int(value<0)
                if min(cash, units*o) < -1e-7:
                    raise ValueError("Negative balance")
                if target == 0:
                    units = 0.
                if target == 1:
                    cash = 0.
        marks.append(cash+units*c)
        invested.append(units*c)
    if units>0:
        fee = invested[-1]*cost
        fees += fee
        marks[-1] -= fee
        sells += 1
    return dict(curve=np.array(marks), invested=np.array(invested), costs=fees, buys=buys, sells=sells)


def measures(values):
    a = np.r_[CAPITAL,values]
    r = np.diff(a)/a[:-1]
    return dict(net=float(a[-1]/CAPITAL-1), dd=float((1-a/np.maximum.accumulate(a)).max()),
                sharpe=float(np.sqrt(365)*r.mean()/r.std(ddof=1)) if r.std()>1e-12 and len(r)>1 else None)


def verdict(row, hold):
    if row["key"]=="hold":
        return "reference"
    if row["net"]>hold["net"] and row["stress"]>hold["stress"]:
        return "ahead"
    if (hold["dd"]>0 and row["dd"]<=hold["dd"]*(1-GATES["reduction"])
            and row["net"]>=hold["net"]-GATES["near"] and row["stress"]>=hold["stress"]-GATES["near"]):
        return "defensive"
    return "below"


def evaluate():
    inputs = {s:daily(s) for s in SYMBOLS}
    signals = {s:orders(x) for s,x in inputs.items()}
    sizes = CAPITAL/len(inputs)
    rows = []
    for key in RULES:
        base, stressed = [], []
        assets = {}
        for s,x in inputs.items():
            frame = x.loc[TEST:]
            for rate, collection in ((COST,base),(1.5*COST,stressed)):
                collection.append(replay(frame,signals[s][key],rate,sizes))
            assets[s] = base[-1]["curve"][-1]/sizes-1
        curve = sum(a["curve"] for a in base)
        money = sum(a["invested"] for a in base)
        before = (SPLIT-TEST)//DAY-1
        index = pd.to_datetime(frame.index,unit="ms",utc=True)
        months = pd.Series(curve,index=index).groupby(index.strftime("%Y-%m")).last()
        rows.append(dict(key=key, **measures(curve), assets=assets,
                         stress=sum(a["curve"][-1] for a in stressed)/CAPITAL-1,
                         exposure=float(np.mean(money[:-1]/curve[:-1])),
                         costs=sum(a["costs"] for a in base),
                         orders=sum(a["buys"]+a["sells"] for a in base),
                         early=curve[before]/CAPITAL-1, late=curve[-1]/curve[before]-1,
                         months=months.to_dict()))
    for row in rows:
        row["verdict"] = verdict(row,rows[0])
    return dict(start=TEST, end=END, split=SPLIT, gates=GATES, rows=rows)
