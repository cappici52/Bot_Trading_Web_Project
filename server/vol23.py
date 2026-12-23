import numpy as np
import pandas as pd

TARGET = .35


def limit(c,weights):
    if not c.index.equals(weights.index) or not c.columns.equals(weights.columns):
        raise ValueError("Misaligned volatility inputs")
    r = c.pct_change(fill_method=None)
    variance = pd.Series(0.,index=c.index)
    for a in c:
        for b in c:
            variance += weights[a]*weights[b]*r[a].rolling(168).cov(r[b])
    sigma = np.sqrt(variance.clip(lower=0)*24*365)
    scale = (TARGET/sigma.clip(lower=1e-10)).clip(upper=1.).fillna(0.)
    return weights.mul(scale,axis=0),sigma,scale
