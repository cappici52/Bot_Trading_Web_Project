"""Daily BTC replay with Phase 46 decisions. No access to the prospective ledger."""
import math
import numpy as np

from .rules46 import PROTOCOL

MODES = ("daily", "merge", "trend", "passive", "cash")


def simulate(rows, mode):
    """Mark each position at net liquidation value. Reserve both costs once per entry."""
    if mode not in MODES:
        raise ValueError(mode)
    fee, stress = PROTOCOL["cost"], PROTOCOL["stress"]
    equity = peak = gross = stressed = 1.
    drawdown = costs = 0.
    trades = wins = days = longest = held = 0
    returns = []
    for row in [*rows, None]:
        if held and (row is None or mode=="daily" or
                     (mode=="merge" and not row["combined"]) or
                     (mode=="trend" and not row["trend"])):
            costs += equity*fee/(1-fee)
            wins += int(equity>basis)
            held = 0
        if row is None:
            held = 0
            returns.append(np.nan)
            continue
        take = (mode=="passive" or (mode!="cash" and
                (row["trend"] if held and mode=="trend" else row["combined"])))
        if not take:
            held = 0
            returns.append(0.)
            continue
        move = 1+row["gross"]
        if not 0 < move < math.inf:
            raise ValueError("Invalid price ratio")
        previous = equity
        if not held:
            trades += 1
            held = 0
            basis = equity
            equity /= 1+fee
            costs += fee*equity
            stressed *= (1-stress)/(1+stress)
            equity *= 1-fee
        equity *= move
        stressed *= move
        gross *= move
        days += 1
        held += 1
        longest = max(longest,held)
        peak = max(peak,equity)
        drawdown = min(drawdown,equity/peak-1)
        returns.append(equity/previous-1)
    return dict(trades=trades,days=days,longest=longest,win=wins/trades if trades else None,
                costs=costs,gross=gross-1,net=equity-1,stress=stressed-1,dd=drawdown), np.array(returns[:-1])


def compare(rows):
    n = sum(r is not None for r in rows)
    if not n:
        raise ValueError("No matched dates")
    stats, daily = {}, {}
    for mode in MODES:
        stats[mode], daily[mode] = simulate(rows,mode)
    intervals = {}
    if n>=50:
        block = 7
        starts = np.random.default_rng(47).integers(len(rows),size=(5000,math.ceil(len(rows)/block)))
        idx = ((starts[:,:,None]+np.arange(block))%len(rows)).reshape(len(starts),-1)[:,:len(rows)]
        for ref in ("daily","merge","passive","cash"):
            delta = (daily["trend"]-daily[ref])[idx]
            means = np.nanmean(delta[np.isfinite(delta).any(axis=1)],axis=1)
            intervals[ref] = np.quantile(means,[.025,.975]).tolist()
    return dict(n=n,total=len(rows),stats=stats,intervals=intervals)
