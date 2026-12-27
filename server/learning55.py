"""Pooled daily signals with independent fitting, calibration, tuning and test."""
import numpy as np
import pandas as pd
from .archive55 import DAY, DESIGN

FEATURES = ["r1","r7","r14","r28","vol","flow","volumeRatio","location"]


def examples(symbol,x):
    if (x.empty or not x.index.is_unique or not x.index.is_monotonic_increasing
            or (x.index%DAY).any() or not np.isfinite(x.to_numpy()).all()
            or not (x.low>0).all() or not x.close.between(x.low,x.high).all()
            or not x.open.between(x.low,x.high).all() or not (x.volume>0).all()
            or not x.buy.between(0,x.volume).all()):
        raise ValueError("Invalid history "+symbol)
    x = x.reindex(pd.RangeIndex(x.index[0],x.index[-1]+DAY,DAY))
    z = pd.DataFrame(index=x.index)
    for n in (1,7,14,28):
        z["r"+str(n)] = x.close.pct_change(n,fill_method=None)
    z["vol"] = z.r1.rolling(14).std()
    z["flow"] = 2*x.buy/x.volume-1
    z["volumeRatio"] = np.log(x.volume/x.volume.shift().rolling(7).mean())
    z["location"] = (x.close-x.low)/(x.high-x.low)
    z["symbol"] = symbol
    z["entry"] = x.index+2*DAY
    z["exit"] = x.index+3*DAY
    ratio = x.open.shift(-3)/x.open.shift(-2)
    for key in ("fee","stress"):
        rate = DESIGN[key]
        z[key] = ratio*(1-rate)/(1+rate)-1
    valid = x.close.rolling(32).count().shift(-3)==32
    signal = (z.r1>0)&(z.r7<=0)&(z.r14<=0)&(z.r28<=0)
    z = z.loc[valid&signal].dropna().copy()
    z["win"] = (z.fee>0).astype(int)
    return z.reset_index(drop=True)


def period(frame,start,end):
    return frame.loc[(frame.entry>=start)&(frame.exit<end-DESIGN["embargo"]*DAY)].copy()


def bins(y,p):
    rows = []
    for i in range(10):
        mask = np.minimum(9,np.floor(p*10))==i
        if mask.any():
            rows.append(dict(bucket=i,n=int(mask.sum()),pred=float(p[mask].mean()),actual=float(y[mask].mean())))
    return rows


def reliability(y,p):
    groups = bins(y,p)
    return dict(brier=float(np.mean((p-y)**2)),ece=sum(g["n"]*abs(g["pred"]-g["actual"])
                for g in groups)/len(y),bins=groups)


def calibrated(model,mapper,x):
    raw = model.predict_proba(x[FEATURES])[:,1]
    return raw,mapper.predict_proba(raw[:,None])[:,1]


def select_threshold(valid,p):
    options = []
    for t in DESIGN["thresholds"]:
        mask = p>=t
        if mask.sum()>=100:
            options.append((float(valid.fee.to_numpy()[mask].sum()/len(valid)),t))
    if not options:
        raise ValueError("No threshold meets minimum sample size")
    return max(options)[1]


def fit(train,cal,valid):
    from sklearn.pipeline import make_pipeline
    from sklearn.preprocessing import StandardScaler
    from sklearn.linear_model import LogisticRegression
    from sklearn.ensemble import GradientBoostingClassifier
    models = dict(logistic=make_pipeline(StandardScaler(),LogisticRegression(C=.25,max_iter=500)),
                  boost=GradientBoostingClassifier(n_estimators=60,max_depth=2,min_samples_leaf=25,
                                                   learning_rate=.05,random_state=55))
    fitted = {}
    for key,m in models.items():
        m.fit(train[FEATURES],train.win)
        raw = m.predict_proba(cal[FEATURES])[:,1]
        mapper = LogisticRegression(C=10).fit(raw[:,None],cal.win)
        _,scores = calibrated(m,mapper,valid)
        fitted[key] = (m,mapper,select_threshold(valid,scores))
    return fitted
