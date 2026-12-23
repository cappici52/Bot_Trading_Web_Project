from .lab25 import FRAMES, SYMBOLS, RULES, MODELS, load, aggregate, examples, score, COST
from .history25 import STEP, ROOT as PRIOR
from .meta_history import atomic
from .confirm19 import read
import pandas as pd
import numpy as np

ROOT = PRIOR.parent/"phase26"


def align(bars):
    votes = []
    for frame,n in FRAMES.items():
        c = aggregate(bars,n).close
        trend = (c/c.shift(8)-1).dropna()
        trend.index = trend.index+n*STEP
        votes.append((trend>0).rename(frame))
    # Only use bars which have already closed at the proposed entry.
    return pd.concat(votes,axis=1).ffill().dropna().astype(int).sum(axis=1)


def group(x,key):
    return [dict(label=str(k),n=len(g),net=float(g.net.mean()),wins=int((g.net>0).sum()))
            for k,g in x.groupby(key)]


def audit():
    ROOT.mkdir(exist_ok=True,parents=True)
    bars = {s:load(s) for s in SYMBOLS}
    votes = {s:align(b) for s,b in bars.items()}
    prior = read(PRIOR/"results.json")
    rows = []
    for frame,n in FRAMES.items():
        data = pd.concat([examples(aggregate(x,n),n,s) for s,x in bars.items()])
        d = score(data)
        d["votes"] = [votes[s].get(t,-1) for s,t in zip(d.s,d.entry)]
        for m in RULES+MODELS:
            x = d.loc[d[m],["entry","end","s","regime","gross","worst","votes"]].copy()
            x["net"] = x.gross-COST
            x["outcome"] = np.select([x.net>0,x.gross>0],["win","cost"],default="loss")
            name = m+"-"+frame
            if prior:
                r = next(r for r in prior["rows"] if r["frame"]==frame and r["method"]==m)
                if r["n"]!=len(x) or (len(x) and not np.isclose(x.net.mean(),r["net"])):
                    raise ValueError("Phase 25 replay mismatch "+name)
            x.to_csv(ROOT/(name+".csv"),index=False)
            rows.append(dict(name=name,n=len(x),votes=group(x,"votes"),
                             outcomes=group(x,"outcome"),regimes=group(x,"regime")))
    atomic(ROOT/"audit.json",{"rows":rows})


if __name__=="__main__":
    audit()
