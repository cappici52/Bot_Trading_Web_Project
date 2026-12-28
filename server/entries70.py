"""Intraday price-only comparison. No live execution or account access."""
from itertools import product
import numpy as np

from .planner35 import levels, MINUTE, HOUR, DAY, FEE, SLIP
from .phase69 import replay

GRID = {"-".join(x): x for x in product(("support", "pullback"), ("atr", "structure"),
                                         ("1.5", "2", "3", "resistance"))}
BASE = "legacy"
CAPITAL = 10000.


def factors(scale):
    return (1+scale*FEE)*(1+scale*SLIP), (1-scale*FEE)*(1-scale*SLIP)


def setup(history):
    """Exactly fifteen complete 15-minute bars ending before the decision."""
    if history.shape != (225, 4) or not np.isfinite(history).all():
        raise ValueError("Incomplete history")
    bars = history.reshape(15, 15, 4)
    high, low, close = bars[:,:,1].max(1), bars[:,:,2].min(1), bars[:,-1,3]
    atr = (np.maximum(high[1:], close[:-1])-np.minimum(low[1:], close[:-1])).mean()
    if atr <= 0:
        return None
    return tuple(map(float, (close[-1], low[-12:].min(), high[-12:].max(), atr)))


def plan(t, context, key):
    close, support, resistance, atr = context
    entry = min(close, support+.5*atr)
    if key == BASE:
        if entry <= 1.5*atr:
            return None
        p = levels(entry, atr, CAPITAL)
        if p["rr"] < 1.25:
            return None
    else:
        mode, protection, goal = GRID[key]
        if mode == "pullback":
            entry = close-.5*atr
        if entry <= support:
            return None
        stop = entry-1.5*atr if protection == "atr" else support-.25*atr
        if stop <= 0:
            return None
        buy, sell = factors(1.)
        cost = entry*buy
        risk = cost-stop*sell
        target = resistance if goal == "resistance" else (cost+float(goal)*risk)/sell
        if (target*sell-cost)/risk < 1.25:
            return None
        # A single target replaces the legacy TP2 cancellation and TP3 exit.
        # TP1 cannot activate trailing before the position is closed.
        p = dict(entry=entry, zone=[entry-.15*atr,entry], stop=stop,
                 targets=[target]*3, trail=1.5*atr, units=min(.005*CAPITAL/risk,.25*CAPITAL/cost))
    return dict(**p, created=t, expires=t+HOUR, style="day")


def score(p, path):
    if not p:
        return None
    result = replay(p, path, p["created"]+4*HOUR)
    if result["outcome"] in ("gap","pending"):
        raise ValueError("Incomplete replay")
    if result["outcome"] != "closed":
        return None
    buy, sell = factors(1.5)
    o = result["buy"]/(1+SLIP)
    exit_level = result["sell"]/(1-SLIP)
    stress = p["units"]*(exit_level*sell-o*buy)
    return float(result["pnl"]), float(stress)


def opportunities(frame, start, end):
    """UTC 01, 05, ... 21. Midnight in Bangkok is a slot boundary."""
    first = start+HOUR-225*MINUTE
    end_index = end-MINUTE
    index = np.arange(first, end_index+MINUTE, MINUTE)
    values = frame.reindex(index)[["open","high","low","close"]].to_numpy(dtype=float)
    for t in range(start+HOUR, end-3*HOUR+1, 4*HOUR):
        if t+4*HOUR > end:
            break
        i = (t-first)//MINUTE
        window = values[i-225:i+240]
        if len(window)!=465 or not np.isfinite(window).all():
            yield t, None, None
            continue
        context = setup(window[:225])
        path = {t+j*MINUTE:tuple(b) for j,b in enumerate(window[226:],1)}
        yield t, context, path
