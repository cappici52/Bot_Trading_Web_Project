"""Closed Sunday features, with a separate Tuesday outcome window."""
import numpy as np
import pandas as pd
from .archive56 import DAY, RULES, DESIGN


def schedule(start, end):
    days = pd.date_range(pd.Timestamp(start, unit="ms", tz="UTC"),
                         pd.Timestamp(end, unit="ms", tz="UTC"), freq="W-TUE")
    times = np.array([int(t.timestamp()*1000) for t in days])
    return times[times + 7*DAY < end]


def window(frame, times, offsets, field):
    index = times[:, None] + DAY*np.asarray(offsets)
    return frame[field].reindex(index.ravel()).to_numpy(float).reshape(index.shape)


def signals(frame, btc, times):
    offsets = np.arange(-71, -1)
    c, h, l = (window(frame, times, offsets, k) for k in ("close", "high", "low"))
    ref = window(btc, times, offsets, "close")
    valid = np.ones(len(times), bool)
    for arr in (c, h, l, ref):
        valid &= (np.isfinite(arr) & (arr > 0)).all(axis=1)
    last = c[:, -1]
    ma = c[:, -20:].mean(1)
    prev = c[:, -16:-2]
    atr = (np.maximum(h[:, -15:-1], prev) - np.minimum(l[:, -15:-1], prev)).mean(1)
    flags = (
        (last > ma) & (ma > c[:, -60:].mean(1)),
        last > h[:, -21:-1].max(1),
        last < ma - 2*c[:, -20:].std(1),
        (last > c[:, -29]) & (last*ref[:, -29] > ref[:, -1]*c[:, -29]),
        last > c[:, -2] + 1.5*atr,
        (last > ma) & (last > c[:, ::-7].mean(1)),
    )
    return {"all": valid, **{k: valid & v for k, v in zip(RULES, flags, strict=True)}}


def outcomes(frame, times):
    opens = window(frame, times, np.arange(-1, 8), "open")
    valid = (np.isfinite(opens) & (opens > 0)).all(1)
    gross = np.divide(opens[:, -1], opens[:, 1], where=valid, out=np.zeros(len(times)))
    return valid, {k: gross*(1-DESIGN[k])/(1+DESIGN[k])-1 for k in ("normal", "stress")}
