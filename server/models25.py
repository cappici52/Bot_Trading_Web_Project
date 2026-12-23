import pandas as pd
from .signals25 import FIELDS
from .history25 import SYMBOLS, END

MODELS = ("logistic","LightGBM","XGBoost")
CUTS = (1704067200000,1711929600000,1719792000000,END)
COST = .003


def fit(train):
    from sklearn.linear_model import LogisticRegression
    from sklearn.pipeline import make_pipeline
    from sklearn.preprocessing import StandardScaler
    from lightgbm import LGBMClassifier
    from xgboost import XGBClassifier
    params = dict(n_estimators=50,max_depth=3,learning_rate=.05,n_jobs=2,random_state=25)
    estimators = [make_pipeline(StandardScaler(),LogisticRegression(C=.1,max_iter=500)),
                  LGBMClassifier(**params,verbosity=-1,num_leaves=7),XGBClassifier(**params)]
    y = (train.gross>COST).astype(int)
    if y.nunique()!=2:
        raise ValueError("Insufficient classes")
    return {k:m.fit(train[FIELDS],y) for k,m in zip(MODELS,estimators)}


def split(data,start,end):
    train = data[(data.end<start)&data.s.isin(SYMBOLS[:4])]
    test = data[(data.entry>=start)&(data.end<=end)].copy()
    return train,test


def score(data):
    folds = []
    for start,end in zip(CUTS,CUTS[1:]):
        train,test = split(data,start,end)
        test["fold"] = start
        for k,m in fit(train).items():
            test[k] = m.predict_proba(test[FIELDS])[:,1]>=.55
        folds.append(test)
    return pd.concat(folds).sort_values(["entry","s"])
