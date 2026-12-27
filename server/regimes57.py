"""BTC trend known at Sunday close. Never compress time for block resampling."""
import numpy as np

from .archive57 import PLAN, RULES, STATES
from .signals56 import window
from .phase56 import blocks, score, compound


def regimes(btc, times):
    prices = window(btc, times, np.arange(-30, -1), "close")
    if not (np.isfinite(prices) & (prices > 0)).all():
        raise ValueError("Incomplete BTC reference")
    first, last = prices[:, 0], prices[:, -1]
    up = last > first*1.05
    down = last < first*.95
    return dict(any=np.ones(len(times), bool), up=up, flat=~(up | down), down=down)


def compare(states, masks, normal, stress):
    idx = blocks(len(normal))
    results = {}
    for key in STATES:
        weeks = states[key]
        eligible = masks["all"] & weeks[:, None]
        coverage = float(eligible[weeks].mean()) if weeks.any() else 0.
        base, costly = (np.where(eligible, x, 0).mean(1) for x in (normal, stress))
        scores = {}
        for rule in RULES:
            take = masks[rule] & eligible
            result = score(take, normal, stress, base, costly, idx, coverage, tail=PLAN["tail"])
            result.update(active=int(take.any(1).sum()),
                          perTrade=float(normal[take].mean()) if take.any() else None)
            scores[rule] = result
        results[key] = dict(weeks=int(weeks.sum()), coverage=coverage, base=compound(base),
                            baseStress=compound(costly), scores=scores)
    return results
