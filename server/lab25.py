import numpy as np
import pandas as pd
from .history25 import ROOT, SYMBOLS, load, aggregate, fetch, execution_lock
from .signals25 import RULES, examples
from .models25 import COST, CUTS, MODELS, score
from .audit25 import diagnose
from .meta_history import atomic

FRAMES = {"15m":1,"1h":4,"4h":16,"1d":96}
TRIALS = len(FRAMES)*(len(RULES)+len(MODELS))
WEEK = 604800000


def bounds(x):
    # Sample whole UTC weeks, keeping simultaneous asset outcomes together.
    groups = x.net.groupby((x.entry-CUTS[0])//WEEK).agg(["sum","size"])
    a = groups.reindex(range((CUTS[-1]-CUTS[0]+WEEK-1)//WEEK),fill_value=0).to_numpy()
    rng = np.random.default_rng(25)
    counts = rng.multinomial(len(a),np.full(len(a),1/len(a)),20000)
    sums,ns = (counts@a).T
    if (ns==0).any():
        return None,None
    return tuple(map(float,np.quantile(sums/ns,[.025,.025/TRIALS])))


def breakdown(x,key):
    return [dict(label=str(k),n=len(g),net=float(g.net.mean())) for k,g in x.groupby(key)]


def evaluate(data,frame,method):
    x = data[data[method]].copy()
    x["net"] = x.gross-COST
    n = len(x)
    loss = -x.net[x.net<0].sum()
    gain = x.net[x.net>0].sum()
    pf = float(gain/loss) if loss else None
    lower,adjusted = bounds(x) if n>=100 else (None,None)
    net = float(x.net.mean()) if n else None
    stress = net-COST*.5 if n else None
    # One sixth of current equity per active asset. Idle sleeves stay in cash.
    basket = x.groupby("entry")[["net","worst"]].sum()/len(SYMBOLS)
    equity = (1+basket.net).cumprod()
    before = equity.shift(fill_value=1.)
    trough = before*(1+basket.worst-COST*x.groupby("entry").size()/len(SYMBOLS))
    dd = float((1-trough/before.cummax()).max()) if n else None
    unseen = x[x.s.isin(SYMBOLS[4:])]
    folds = breakdown(x,"fold")
    checks = dict(count=n>=100,profit=n>0 and net>0,factor=bool(gain>1.3*loss),
                  drawdown=n>0 and dd<=.15,stress=n>0 and stress>0,
                  interval=lower is not None and lower>0,multiple=adjusted is not None and adjusted>0,
                  assets=bool(len(unseen) and unseen.net.mean()>0),
                  periods=len(folds)==3 and all(r["net"]>0 for r in folds))
    return dict(frame=frame,method=method,n=n,net=net,stress=stress,pf=pf,lower=lower,
                adjusted=adjusted,dd=dd,checks=checks,passed=all(checks.values()),
                total=float(equity.iloc[-1]-1) if n else None,folds=folds,
                symbols=breakdown(x,"s"),regimes=breakdown(x,"regime"))


def run():
    ROOT.mkdir(exist_ok=True,parents=True)
    with execution_lock(ROOT/"research"):
        fetch()
        bars = {s:load(s) for s in SYMBOLS}
        rows = []
        for frame,n in FRAMES.items():
            data = pd.concat([examples(aggregate(x,n),n,s) for s,x in bars.items()])
            scored = score(data)
            rows.extend(evaluate(scored,frame,m) for m in RULES+MODELS)
        rows.sort(key=lambda r:(r["passed"],r["n"]>=100,r["net"] if r["n"] else -1),reverse=True)
        atomic(ROOT/"results.json",dict(audit=diagnose(),rows=rows,trials=TRIALS))


if __name__=="__main__":
    run()
