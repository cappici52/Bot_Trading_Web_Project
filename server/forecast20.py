"""Expected return of a technical proposal. Fit only on earlier observations."""
import numpy as np

from .filter19 import FIELDS, design
from .scenarios20 import after, SCENARIOS


def fit(t):
    x = t[FIELDS].to_numpy(float)
    y = t.gross.to_numpy(float)
    if len(t)<100 or not np.isfinite(x).all() or not np.isfinite(y).all():
        raise ValueError("Missing training observations")
    model = dict(center=x.mean(axis=0).tolist(),scale=np.maximum(1e-10,x.std(axis=0)).tolist(),
                 fields=FIELDS,n=len(t))
    x = design(t,model)
    penalty = np.eye(x.shape[1])*len(t)*.05
    penalty[0,0] = 0
    model["weights"] = np.linalg.solve(x.T@x+penalty,x.T@y).tolist()
    return model


def forecast(t,model):
    if model["fields"]!=FIELDS:
        raise ValueError("Feature mismatch")
    gross = design(t,model)@model["weights"]
    return dict(gross=gross,net=after(gross,*SCENARIOS["base"]),stress=after(gross,*SCENARIOS["stress"]))


def split(events,style,cut):
    # Embargo a full possible holding period including the exit candle.
    train = events[events["at"]<cut-(style.bars+1)*style.step]
    return fit(train),events[events["at"]>=cut]
