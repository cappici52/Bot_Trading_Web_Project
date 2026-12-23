import pandas as pd

BUDGETS = dict(strong=(.8,.15),up=(.65,.2),range=(.25,.25),down=(.10,.05),crash=(0.,0.),unknown=(0.,0.))


def tactical(c):
    # A fresh 20-hour closing breakout permits a position for up to 24 hours.
    high = c.shift().rolling(20).max()
    trigger = c.gt(high)
    fresh = trigger&~trigger.shift(fill_value=False)
    active = fresh.rolling(24,min_periods=1).max().eq(1)&c.gt(c.rolling(20).mean())
    return active.div(active.sum(axis=1).clip(lower=1),axis=0)


def allocate(mode,core,satellite):
    if not core.index.equals(mode.index) or not satellite.index.equals(mode.index):
        raise ValueError("Misaligned weights")
    budgets = pd.DataFrame([BUDGETS[m] for m in mode],index=mode.index)
    w = core.mul(budgets[0],axis=0)+satellite.mul(budgets[1],axis=0)
    if w.isna().any().any() or (w<0).any().any() or w.sum(axis=1).gt(.95000001).any():
        raise ValueError("Invalid allocation")
    return w
