"""One-shot pooled screening. All scores refer to independent equal-size opportunities."""
import json
import numpy as np
import pandas as pd

from .archive55 import (DEV,TEST,START,CAL,VALID,BLIND,END,ROOT,ID,DESIGN,register,
                        history,execution_lock,atomic)
from .learning55 import examples,period,fit,calibrated,reliability

FILE = ROOT/"pooled.json"


def describe(x):
    if x.empty:
        raise ValueError("No complete samples")
    return dict(n=len(x),wins=int(x.win.sum()),coins=int(x.symbol.nunique()),dates=int(x.entry.nunique()))


def performance(x,mask):
    selected = x.loc[mask]
    return dict(n=len(x),accepted=len(selected),wins=int(selected.win.sum()),
                net=float(selected.fee.sum()/len(x)),stress=float(selected.stress.sum()/len(x)),
                perTrade=float(selected.fee.mean()) if len(selected) else None)


def score(test,models,prior):
    y = test.win.to_numpy()
    masks = dict(all=np.ones(len(test),dtype=bool))
    diagnostics = {}
    for key,(model,mapper,threshold) in models.items():
        raw,p = calibrated(model,mapper,test)
        masks[key] = p>=threshold
        diagnostics[key] = dict(threshold=threshold,raw=reliability(y,raw),adjusted=reliability(y,p))
    results = {key:performance(test,mask) for key,mask in masks.items()}
    per_asset = {}
    for symbol in TEST:
        idx = test.symbol.to_numpy()==symbol
        if not idx.any():
            raise ValueError("Missing test asset "+symbol)
        per_asset[symbol] = {key:performance(test.loc[idx],mask[idx]) for key,mask in masks.items()}
    return dict(results=results,assets=per_asset,diagnostics=diagnostics,
                constant=reliability(y,np.full(len(y),prior)))


def report():
    data = json.loads(FILE.read_text())
    if (data["id"]!=ID or set(data["assets"])!=set(TEST) or set(data["diagnostics"])!=set(DESIGN["methods"])
            or data["sets"]["train"]["coins"]!=len(DEV) or data["sets"]["test"]["coins"]!=len(TEST)):
        raise ValueError("Incomplete report")
    for key in ("all",*DESIGN["methods"]):
        stats = data["results"][key]
        if stats["n"]!=data["sets"]["test"]["n"] or any(
                sum(a[key][k] for a in data["assets"].values())!=stats[k] for k in ("n","accepted","wins")):
            raise ValueError("Unreconciled opportunities")
    return data


def run():
    register()
    with execution_lock(ROOT/"study"):
        if FILE.exists():
            return report()
        pool = pd.concat([examples(s,history(s)) for s in DEV],ignore_index=True)
        train = period(pool,START,CAL)
        calibration = period(pool,CAL,VALID)
        valid = period(pool,VALID,BLIND)
        models = fit(train,calibration,valid)
        held = pd.concat([examples(s,history(s)) for s in TEST],ignore_index=True)
        test = period(held,BLIND,END)
        sets = dict(train=describe(train),calibration=describe(calibration),
                    validation=describe(valid),test=describe(test))
        atomic(FILE,dict(id=ID,sets=sets,**score(test,models,float(train.win.mean()))))
        return report()


if __name__=="__main__":
    print(run()["sets"])
