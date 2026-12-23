import numpy as np
import pandas as pd
from .history23 import HOUR


def simulate(o,c,weights,mode,fee=.001,friction=.0005,band=True,hold=False):
    """Targets here are already lagged to their execution opens."""
    if not (o.index.equals(c.index) and o.index.equals(weights.index) and o.index.equals(mode.index)
            and o.columns.equals(c.columns) and o.columns.equals(weights.columns)):
        raise ValueError("Misaligned prices or targets")
    buy,sell = (1+fee)*(1+friction),(1-fee)*(1-friction)
    cash,units = 1.,np.zeros(len(o.columns))
    result = []
    previous = None
    for i,(at,price,close,w,state) in enumerate(zip(o.index,o.to_numpy(),c.to_numpy(),weights.to_numpy(),mode)):
        values = units*price
        equity = cash+values.sum()
        diff = np.abs(w-values/equity).max()
        force = state!=previous or state in ("crash","unknown")
        move = not band or force or diff>=.05 or (at%(24*HOUR)==0 and diff>=.02)
        turnover = charge = 0.
        if move and (not hold or i==0) and diff>1e-10:
            if not np.isfinite(w).all() or w.min()<0 or w.sum()>1.0000001:
                raise ValueError("Invalid budget")
            desired = w*equity/(buy if hold else 1)
            sells = np.maximum(values-desired,0)
            buys = np.maximum(desired-values,0)
            cash += sells.sum()*sell
            if buys.sum()*buy>cash:
                buys *= cash/(buy*buys.sum())
            cash -= buys.sum()*buy
            units = (values-sells+buys)/price
            charge = sells.sum()*(1-sell)+buys.sum()*(buy-1)
            turnover = (buys.sum()+sells.sum())/equity
            if cash< -1e-10 or units.min()< -1e-10:
                raise ValueError("Unfunded position")
        previous = state
        held = units@close
        nav = cash+held*sell
        if i==len(o)-1:
            charge += held*(1-sell)
            turnover += held/(cash+held)
        result.append((nav,turnover,charge,held/(cash+held)))
    return pd.DataFrame(result,index=o.index,columns=["net","turnover","paid","exposure"])
