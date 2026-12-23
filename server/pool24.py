from time import perf_counter
import numpy as np
import pandas as pd
from .archive24 import build, closing, sqlite3, ROOT, DB, atomic, DAY, END
from .flow24 import features, FIELDS

UNSEEN = {"SOLUSDT","XRPUSDT","ADAUSDT","LINKUSDT","NEARUSDT","AVAXUSDT","DOGEUSDT","ATOMUSDT"}


def predict(train, test):
    a = train[FIELDS].to_numpy()
    mu, scale = a.mean(0), a.std(0).clip(1e-8)
    def design(x):
        return np.column_stack([np.ones(len(x)),np.clip((x-mu)/scale,-5,5)])
    x = design(a)
    y = (train.target.to_numpy()>.003).astype(float)
    w = np.zeros(x.shape[1])
    penalty = np.diag([0]+[.01]*len(FIELDS))
    for _ in range(10):
        p = 1/(1+np.exp(-x@w))
        h = (x.T*(p*(1-p)))@x/len(x)+penalty
        w -= np.linalg.solve(h,x.T@(p-y)/len(x)+penalty@w)
    return 1/(1+np.exp(-design(test[FIELDS].to_numpy())@w))


def evaluate(frame):
    f = features(frame)
    f = f[f.liquid & (f.s!="LUNAUSDT")].dropna(subset=FIELDS+["target"])
    rows = []
    cuts = [1640995200000,1672531200000,1704067200000,END]
    for start,end in zip(cuts,cuts[1:]):
        unseen = f.s.isin(UNSEEN)
        train = f[~unseen & (f.index+DAY<start)]
        test = f[(f.index>=start)&(f.index+DAY<end)].copy()
        if len(train)<500 or test.empty or train.target.gt(.003).nunique()<2:
            continue
        test["p"] = predict(train,test)
        for held,g in test.groupby(test.s.isin(UNSEEN)):
            for name,mask in [("all",g.p>=0),("momentum",g.momentum>0),("model",g.p>=.55)]:
                r = g.target[mask]
                rows.append(dict(start=start,held=bool(held),method=name,n=len(r),assets=g.s[mask].nunique(),
                                 net=float(r.mean()-.003) if len(r) else None,
                                 stress=float(r.mean()-.006) if len(r) else None,
                                 win=float((r>.003).mean()) if len(r) else None))
    return rows


def run():
    build()
    clock = perf_counter()
    with closing(sqlite3.connect(DB)) as db:
        data = pd.read_sql_query("select * from bars order by s,t",db,index_col=["s","t"])
    rows = evaluate(data)
    atomic(ROOT/"study.json",dict(rows=rows,seconds=perf_counter()-clock,days=len(data)))


if __name__=="__main__":
    run()
