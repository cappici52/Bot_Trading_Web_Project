"""Regularized logistic meta-filter with purged chronological validation."""
from contextlib import closing
import numpy as np
import pandas as pd

from .benchmark19 import compare
from .cost19 import costs
from .hours19 import hours, stats
from .research19 import ROOT, ROLES, STYLES, take, open_readonly, execution_lock
from .meta_history import atomic

FIELDS = ["r1","r3","r6","r24","btc","trend","ema","atr","vol","rsi","volume"]


def sigmoid(x):
    return 1/(1+np.exp(-np.clip(x,-35,35)))


def design(t,model):
    z = (t[FIELDS].to_numpy(float)-model["center"])/model["scale"]
    return np.column_stack([np.ones(len(t)),np.clip(z,-6,6)])


def fit(t):
    x = t[FIELDS].to_numpy(float)
    y = (t.net>0).to_numpy(float)
    if len(x)<100 or y.min()==y.max() or not np.isfinite(x).all():
        raise ValueError("Insufficient training data")
    model = dict(center=x.mean(axis=0).tolist(),scale=np.maximum(1e-10,x.std(axis=0)).tolist(),
                 prior=float(y.mean()),fields=FIELDS)
    x = design(t,model)
    w = np.zeros(x.shape[1])
    penalty = np.eye(len(w))*10
    penalty[0,0] = 0
    for _ in range(30):
        p = sigmoid(x@w)
        gradient = x.T@(p-y)+penalty@w
        hessian = (x.T*(p*(1-p)))@x+penalty
        update = np.linalg.solve(hessian,gradient)
        w -= update
        if np.linalg.norm(update)<1e-7:
            break
    model["weights"] = w.tolist()
    return model


def predict(t,model):
    if model["fields"]!=FIELDS:
        raise ValueError("Feature mismatch")
    return sigmoid(design(t,model)@model["weights"])


def evaluate(t,model):
    p = predict(t,model)
    y = (t.net>0).to_numpy(float)
    return dict(base=stats(take(t)),chosen=stats(take(t,p>=model["threshold"])),
                brier=float(np.mean((p-y)**2)),constant=float(np.mean((model["prior"]-y)**2)),
                accuracy=float(np.mean((p>=.5)==y)),naive=float(np.mean((model["prior"]>=.5)==y)))


def train(t,style):
    start,end = int(t["at"].min()),int(t["at"].max())
    cut = start+int(.7*(end-start))
    train = t[t["at"]<cut-(style.bars+1)*style.step]
    valid = t[t["at"]>=cut]
    model = fit(train)
    scores = predict(valid,model)
    trials = []
    for level in (.3,.4,.5,.6,.7):
        chosen = take(valid,scores>=level)
        trials.append(dict(level=level,**stats(chosen)))
    # Never select thresholds on the new confirmation window.
    qualified = [v for v in trials if v["n"]>=30]
    model["threshold"] = max(qualified,key=lambda v:v["stress"])["level"] if qualified else 1.
    return dict(model=model,trials=trials,train=len(train),validation=evaluate(valid,model))


def prepare(root=ROOT):
    with execution_lock(root/"training"),closing(open_readonly(root/"development.sqlite3")) as db:
        path = root/"research.json"
        if path.exists() or (root/"protocol.json").exists():
            raise ValueError("Research already frozen")
        report = {}
        for role in ROLES:
            events = pd.read_sql_query(f'SELECT * FROM "{role}" ORDER BY at',db)
            t = take(events)
            report[role] = dict(costs=costs(t,STYLES[role]),hours=hours(events),btc=compare(events),
                                baseline=stats(t),causes=t.cause.value_counts().to_dict(),
                                exits=t.reason.value_counts().to_dict(),**train(events,STYLES[role]))
        atomic(path,report)


if __name__=="__main__":
    prepare()
