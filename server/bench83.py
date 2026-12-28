"""Daily benchmark signals and trade accounting on genuine archived minute bars."""
import numpy as np
import pandas as pd

from .exits73 import DAY, MINUTE, CAPITAL, FEE, SLIP

BENCH = ("cash","hold","dca","sma","trend")


def targets(history,days,method):
    if method not in ("sma","trend"):
        raise ValueError("Unknown trend rule")
    # Index is UTC day open. Shift past the decision day's unfinished candle.
    close = history.reindex(pd.RangeIndex(days[0]-200*DAY,days[-1]+DAY,DAY)).shift()
    fast,slow = (close,close.rolling(200).mean()) if method=="sma" else (
        close.rolling(20).mean(),close.rolling(50).mean())
    return (fast-slow).reindex(days).to_numpy()


def daily(frame,start,end):
    days = pd.RangeIndex(start,end,DAY)
    grid = frame.loc[start:end-1]
    if not grid.index.equals(pd.RangeIndex(start,end,MINUTE)):
        raise ValueError("Incomplete benchmark path")
    return pd.DataFrame(dict(buy=grid.open.loc[days+MINUTE].to_numpy(),
                             mark=grid.close.loc[days+DAY-MINUTE].to_numpy(),
                             lastOpen=grid.open.loc[days+DAY-MINUTE].to_numpy()),index=days)


def benchmark(data,method,signals=None,scale=1.):
    if method not in BENCH:
        raise ValueError("Unknown benchmark")
    fee,slip = FEE*scale,SLIP*scale
    cash,qty,cost = CAPITAL,0.,0.
    curve,exposure = [cash],[0.]
    count = missing = 0
    installment = CAPITAL/((len(data)+6)//7)
    for i,(price,mark,last) in enumerate(data.itertuples(index=False,name=None)):
        budget = 0.
        if method=="dca" and i%7==0:
            budget = min(cash,installment)
        elif method=="hold" and i==0:
            budget = cash
        elif method in ("sma","trend"):
            if not np.isfinite(signals[i]):
                missing += 1
                if qty:
                    raise ValueError("Signal gap during open position")
            elif signals[i]>0 and not qty:
                budget = cash
            elif signals[i]<=0 and qty:
                cash = qty*price*(1-slip)*(1-fee)
                cost += qty*price-cash
                qty = 0.
        if budget:
            units = budget/(price*(1+slip)*(1+fee))
            cost += budget-units*price
            qty += units
            cash -= budget
            count += 1
        if i==len(data)-1 and qty:
            proceeds = qty*last*(1-slip)*(1-fee)
            cost += qty*last-proceeds
            cash += proceeds
            qty = 0.
        curve.append(float(cash+qty*mark))
        exposure.append(float(qty*mark))
    return dict(curve=curve,exposure=exposure,n=count,cost=float(cost),missing=missing)


def holdings(log,data):
    # Day-end inventory on the same marks as the simulator.
    marks = np.zeros(len(data)+1)
    close_times = data.index.to_numpy()+DAY-MINUTE
    for r in log:
        qty = r["budget"]/(r["entry"]*(1+SLIP)*(1+FEE))
        held = (close_times>=r["t"]) & (close_times<r["exit"])
        marks[1:][held] += qty*data.mark.to_numpy()[held]
    return marks.tolist()
