import json
from time import perf_counter
import numpy as np
import pandas as pd
from .panel26 import DEV, daily, CUTS, PROTOCOL as P
from .barrier26 import FEATURES, sample


def panel(names):
    raw = {s:daily(s) for s in names}
    f = pd.concat([sample(x,s) for s,x in raw.items()],ignore_index=True)
    return f,{s:len(x) for s,x in raw.items()}


def boost(device):
    from xgboost import XGBClassifier
    return XGBClassifier(max_depth=3,n_estimators=50,learning_rate=.05,random_state=26,
                         device=device,tree_method="hist",n_jobs=2)


def benchmark(train):
    import xgboost
    times = {}
    for device in ("cpu","cuda"):
        if device=="cuda" and not xgboost.build_info().get("USE_CUDA"):
            continue
        try:
            runs = []
            for _ in range(3):
                t = perf_counter()
                m = boost(device).fit(train[FEATURES],train.gross>P["normal"])
                runs.append(perf_counter()-t)
                actual = json.loads(m.get_booster().save_config())["learner"]["generic_param"]["device"]
                if not actual.startswith(device):
                    raise RuntimeError("Device fallback")
            times[device] = round(float(np.median(runs))*1000,3)
        except Exception:
            if device=="cpu":
                raise
    return dict(ms=times,selected=min(times,key=times.get))


def training(data,start):
    return data[(data.end<start)&data.s.isin(DEV)]


def fit(train,device):
    from sklearn.pipeline import make_pipeline
    from sklearn.preprocessing import StandardScaler
    from sklearn.linear_model import LogisticRegression
    from lightgbm import LGBMClassifier
    models = [make_pipeline(StandardScaler(),LogisticRegression(C=.1,max_iter=500)),
              LGBMClassifier(verbosity=-1,n_estimators=50,max_depth=3,num_leaves=7,
                             n_jobs=2,random_state=26,learning_rate=.05),boost(device)]
    y = train.gross>P["normal"]
    for model in models:
        model.fit(train[FEATURES],y)
    meta = make_pipeline(StandardScaler(),LogisticRegression(C=.1,max_iter=500))
    meta.fit(train.loc[train.candidate,FEATURES],y[train.candidate])
    return models,meta


def predict(x,trained):
    models,meta = trained
    x = x.copy()
    a = x[FEATURES]
    x["ensemble"] = np.mean([m.predict_proba(a)[:,1] for m in models],axis=0)>=P["threshold"]
    x["meta"] = x.candidate & (meta.predict_proba(a)[:,1]>=P["threshold"])
    return x


def score(frame,folds):
    out = []
    for start,end in zip(CUTS,CUTS[1:]):
        x = frame[(frame.entry>=start)&(frame.end<=end)]
        if not x.empty:
            out.append(predict(x,folds[start]).assign(fold=start))
    return pd.concat(out,ignore_index=True)


if __name__=="__main__":
    data,_ = panel(DEV)
    print(len(data),benchmark(training(data,CUTS[-2])))
