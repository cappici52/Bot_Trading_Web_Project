import numpy as np
from .audit22 import STEP


def capture(t,bars):
    # A position must be held for the whole close-to-close interval.
    times = bars.index.to_numpy()
    held = np.zeros(len(times),bool)
    for start,end in zip(t["at"],t.exit):
        held[np.searchsorted(times,start):np.searchsorted(times,end)] = True
    valid = np.diff(times)==STEP
    full = held[1:]&held[:-1]
    flat = ~held[1:]&~held[:-1]
    moves = np.diff(np.log(bars.close.to_numpy()))
    def share(sign):
        relevant = valid&(moves*sign>0)
        total = moves[relevant].sum()
        return float(moves[relevant&flat].sum()/total) if total else None
    return dict(invested=float(full[valid].mean()) if valid.any() else None,
                upsideFlat=share(1),downsideFlat=share(-1),gaps=int((~valid).sum()))
