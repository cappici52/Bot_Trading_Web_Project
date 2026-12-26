"""Backtest accounting in USDT per unit of initial equity. No order adapter."""
import numpy as np
import pandas as pd
from .panel26 import ROOT as PRIOR
from .confirm19 import read

FEE = .0015


def audit():
    report = read(PRIOR/"audit.json")
    if not report:
        return None
    frames = []
    for row in report["rows"]:
        x = pd.read_csv(PRIOR/(row["name"]+".csv"),dtype={"gross":float,"net":float})
        if len(x)!=row["n"] or not np.allclose(x.gross-.003,x.net,atol=1e-12,rtol=0):
            raise ValueError("Phase 25 replay cost mismatch")
        frames.append(x)
    d = pd.concat(frames)
    exact = (1+d.gross)*(1-FEE)/(1+FEE)-1
    return dict(n=len(d),erased=int(((d.gross>0)&(d.net<=0)).sum()),
                flips=int(((d.net>0)!=(exact>0)).sum()),maxError=float((exact-d.net).abs().max()))


def rebalance(values,cash,weights,rate):
    equity = values.sum()+cash
    if (not np.isfinite(weights).all() or (weights<0).any() or weights.sum()>1+1e-12
            or not 0<=rate<1 or equity<=0):
        raise ValueError("Invalid allocation")
    # Post-trade equity must also pay for all actual sales and purchases.
    after = equity
    for _ in range(20):
        turnover = np.abs(after*weights-values).sum()
        updated = equity-rate*turnover
        if abs(updated-after)<1e-13*equity:
            after = updated
            break
        after = updated
    else:
        raise ArithmeticError("Fee convergence")
    return after*weights,after*max(0.,1-weights.sum()),turnover,rate*turnover


def portfolio(prices,targets,rate):
    if len(prices)!=7*len(targets)+1 or not np.isfinite(prices).all() or (prices<=0).any():
        raise ValueError("Incomplete daily marks")
    units = np.zeros(prices.shape[1])
    cash,fees,volume = 1.,0.,0.
    marks = [1.]
    weeks = [1.]
    for i,p in enumerate(prices):
        values = units*p
        if i and i%7==0 and i<len(prices)-1:
            weeks.append(float(values.sum()+cash))
        if i==len(prices)-1:
            w = np.zeros_like(units)
        elif i%7==0:
            w = targets[i//7]
        else:
            w = None
        if w is not None:
            values,cash,traded,cost = rebalance(values,cash,w,rate)
            units = values/p
            fees += cost
            volume += traded
        marks.append(float(values.sum()+cash))
    weeks.append(marks[-1])
    curve = np.array(marks)
    return dict(total=marks[-1]-1,fees=float(fees),turnover=float(volume),
                dd=float((1-curve/np.maximum.accumulate(curve)).max()),
                weekly=np.diff(weeks)/np.array(weeks[:-1]),curve=weeks)
