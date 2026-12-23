import numpy as np
import pandas as pd
from .audit22 import HOUR
from .horizons import DAY


def breadth(states,index):
    votes = pd.concat([x.state.reindex(index//HOUR*HOUR).reset_index(drop=True)
                       for x in states.values()],axis=1).fillna("unknown")
    return np.select([votes.eq("unknown").any(axis=1),votes.eq("up").sum(axis=1)>=2,
                      votes.eq("down").sum(axis=1)>=2],["unknown","up","down"],default="range")


def daily(path):
    values = path.net.groupby(path.index//DAY).last().to_numpy()
    return np.diff(np.log(np.r_[1.,values]))


def paired(path,benchmark):
    if not path.index.equals(benchmark.index):
        raise ValueError("Unpaired paths")
    diff = daily(path)-daily(benchmark)
    weeks = np.add.reduceat(diff,np.arange(0,len(diff),7))
    if len(diff)%7:
        weeks = weeks[:-1]
    if len(weeks)<8:
        return None
    rng = np.random.default_rng(2208)
    samples = rng.choice(weeks,size=(10000,len(weeks))).mean(axis=1)
    return [float(v) for v in np.expm1(np.quantile(samples,[.025,.975]))]


def robustness(path,state,benchmark):
    values = np.diff(np.log(np.r_[1.,path.net.to_numpy()]))
    by = {s:dict(n=int((state==s).sum()),net=float(np.expm1(values[state==s].sum())))
          for s in ("up","range","down","unknown")}
    return dict(regimes=by,thirds=[float(np.expm1(v.sum())) for v in np.array_split(values,3)],
                interval=paired(path,benchmark))
