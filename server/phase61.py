"""Offline scanner calibration, frozen independently for every timeframe and side."""
import json
import numpy as np
import pandas as pd

from .archive61 import ROOT, SYMBOLS, load, verify_cutoff, execution_lock, MINUTE
from .meta_history import atomic
from .learning55 import reliability
from .replay61 import FRAMES, FEATURES, HOLD, examples

DAY = 1440*MINUTE
CAL, TEST, END = 1735689600000, 1743465600000, 1754006400000
FILE = ROOT/"scanner-v2.json"


def split(x):
    # Entire 8-hour outcome and an additional 8-hour embargo precede each boundary.
    end = x.entry+HOLD*MINUTE
    return (x[end+HOLD*MINUTE<CAL], x[(x.anchor>=CAL)&(end+HOLD*MINUTE<TEST)],
            x[(x.anchor>=TEST)&(end<END)])


def lower_bound(test, returns):
    dates = (test.entry.to_numpy()-TEST)//DAY
    days = (END-TEST)//DAY
    daily = np.bincount(dates,weights=returns,minlength=days)
    idx = np.random.default_rng(61).integers(days,size=(10000,(days+6)//7))
    idx = ((idx[:,:,None]+np.arange(7))%days).reshape(10000,-1)[:,:days]
    return float(np.quantile(daily[idx].mean(1),.05/10))


def study(x):
    from sklearn.preprocessing import StandardScaler
    from sklearn.linear_model import LogisticRegression
    train, cal, test = split(x)
    result = dict(train=len(train),cal=len(cal),n=len(test),wins=int(test.win.sum()),
                  mean=float(test.net.mean()) if len(test) else None,model=None)
    if (len(train)<100 or len(cal)<40 or len(test)<50 or
            min(train.win.nunique(),cal.win.nunique())<2):
        return result
    scaler = StandardScaler().fit(train[FEATURES])
    lr = LogisticRegression(C=.25,max_iter=500).fit(scaler.transform(train[FEATURES]),train.win)
    raw = lr.decision_function(scaler.transform(cal[FEATURES]))
    platt = LogisticRegression().fit(raw[:,None],cal.win)
    weights = lr.coef_[0]/scaler.scale_
    intercept = lr.intercept_[0]-weights@scaler.mean_
    weights *= platt.coef_[0,0]
    intercept = intercept*platt.coef_[0,0]+platt.intercept_[0]
    p = 1/(1+np.exp(-(test[FEATURES].to_numpy()@weights+intercept)))
    y = test.win.to_numpy()
    stats = reliability(y,p)
    baseline = float(np.mean((y-train.win.mean())**2))
    checked = stats["ece"]<=.05 and stats["brier"]<baseline
    selected = p>=.6
    lower = lower_bound(test,np.where(selected,test.net,0.))
    result.update(model=dict(weights=weights.tolist(),intercept=float(intercept),checked=checked,
                             baseline=baseline,**stats),selected=int(selected.sum()),lower=lower,
                  qualified=bool(checked and selected.sum()>=50 and lower>0))
    return result


def run():
    verify_cutoff()
    ROOT.mkdir(parents=True,exist_ok=True)
    with execution_lock(ROOT/"study"):
        if not FILE.exists():
            frames = {k:[] for k in FRAMES}
            for s in SYMBOLS:
                for k, rows in examples(load(s),s).items():
                    frames[k].extend(rows)
            report = {}
            for k, rows in frames.items():
                x = pd.DataFrame(rows)
                report[k] = {side:study(x[x.sign==sign]) for side,sign in (("BUY",1),("SELL",-1))}
            atomic(FILE,dict(version=2,frames=report))
        return json.loads(FILE.read_text())


if __name__=="__main__":
    data = run()
    public = ROOT.parents[1]/"web"/"public"
    public.mkdir(exist_ok=True)
    atomic(public/"scanner61.json", data)
    for k, sides in data["frames"].items():
        for side,r in sides.items():
            m = r["model"] or {}
            print(k,side,r["train"],r["cal"],r["n"],r["wins"],round(r["mean"]*100,3) if r["n"] else None,
                  m.get("checked"),r.get("selected"),r.get("qualified"))
