"""Pre-decision variables and a single fixed, regularized logistic ranker."""
import numpy as np
import pandas as pd

from .exits73 import HOUR, MINUTE, TERM

FIELDS = ("trend","volume","volatility","btcTrend","btcBuy")
PENALTY = 4.


def features(asset, btc, entry):
    cut = entry-MINUTE
    if cut%HOUR:
        raise ValueError("Expected an hourly decision")
    ix = pd.RangeIndex(cut-25*HOUR,cut,MINUTE)
    a = asset.reindex(ix)[["close","volume"]].to_numpy()
    b = btc.reindex(ix)[["close","volume","buy"]].to_numpy()
    if (not np.isfinite(a).all() or not np.isfinite(b).all() or
            (a[:,0]<=0).any() or (b[:,0]<=0).any() or (a[:,1]<0).any() or
            (b[:,2]<0).any() or (b[:,2]>b[:,1]).any()):
        return None
    c = a[59::60,0]
    v = a[:,1].reshape(25,60).sum(axis=1)
    typical = np.median(v[:-1])
    btc_volume = b[-60:,1].sum()
    if typical<=0 or btc_volume<=0:
        return None
    return [float(x) for x in (c[-1]/c[0]-1,v[-1]/typical,
            np.std(c[1:]/c[:-1]-1,ddof=1),b[-1,0]/b[59,0]-1,b[-60:,2].sum()/btc_volume)]


def fit(rows, boundary):
    if any(r["t"]+TERM>=boundary for r in rows):
        raise ValueError("Training label overlaps evaluation")
    valid = [r for r in rows if r["x"] is not None]
    y = np.array([r["net"]>.10 for r in valid],dtype=float)
    if len(np.unique(y))!=2:
        raise ValueError("Both outcomes required")
    raw = np.array([r["x"] for r in valid])
    mu,sd = raw.mean(axis=0),raw.std(axis=0)
    sd[sd<1e-12] = 1.
    x = np.column_stack((np.ones(len(raw)),(raw-mu)/sd))
    penalty = np.diag([0.]+[PENALTY]*len(FIELDS))
    w = np.zeros(x.shape[1])
    for _ in range(50):
        p = 1/(1+np.exp(-np.clip(x@w,-35,35)))
        grad = x.T@(p-y)+penalty@w
        h = x.T@((p*(1-p))[:,None]*x)+penalty
        step = np.linalg.solve(h,grad)
        w -= step
        if np.max(np.abs(step))<1e-10:
            break
    else:
        raise ValueError("Fit did not converge")
    model = dict(mean=mu.tolist(),sd=sd.tolist(),weights=w.tolist())
    model["cut"] = float(np.median([score(model,r["x"]) for r in valid]))
    return model


def score(model, values):
    if values is None:
        return None
    z = (np.asarray(values)-model["mean"])/model["sd"]
    return float(model["weights"][0]+z@model["weights"][1:])


def auc(rows):
    good = [r["score"] for r in rows if r["score"] is not None and r["net"]>.1]
    rest = [r["score"] for r in rows if r["score"] is not None and r["net"]<=.1]
    if not good or not rest:
        return None
    diff = np.subtract.outer(good,rest)
    return float((diff>0).mean()+.5*(diff==0).mean())
