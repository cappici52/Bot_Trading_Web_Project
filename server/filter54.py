"""Frozen annual classifiers. Fit only completed, earlier, pooled windows."""
from datetime import datetime, timezone
import numpy as np
from .reentry53 import Reentry, features, windows, PROTOCOL, simulate, limit, drawdown
from .rules46 import DAY
from .score51 import lower

YEARS = (2023,2024,2025)
MODELS = ("logistic","boost")
THRESHOLD = .50


def boundary(year):
    return int(datetime(year,1,1,tzinfo=timezone.utc).timestamp()*1000)


def inputs(frame,t):
    result = features(frame,t)
    from .rules46 import HOUR
    last = t-2*HOUR
    closes = frame.loc[last-23*HOUR:last,"close"]
    result["momentum"] = result["close"]/frame.at[last-24*HOUR,"close"]-1
    result["distance"] = result["close"]/closes.mean()-1
    return result


def vector(row):
    return [float(row[k]) for k in ("momentum","distance","vol","volumeOK","buying","calm")]


def fit(samples,cutoff):
    from sklearn.linear_model import LogisticRegression
    from sklearn.ensemble import GradientBoostingClassifier
    from sklearn.pipeline import make_pipeline
    from sklearn.preprocessing import StandardScaler
    train = [s for s in samples if s["end"]<cutoff-DAY]
    x = [s["x"] for s in train]
    y = [s["win"] for s in train]
    if len(y)<30 or len(set(y))<2:
        raise ValueError("Insufficient earlier outcomes")
    models = dict(logistic=make_pipeline(StandardScaler(),LogisticRegression(C=.25,max_iter=500)),
                  boost=GradientBoostingClassifier(n_estimators=40,max_depth=2,min_samples_leaf=8,
                                                   learning_rate=.05,random_state=54))
    return len(y),{k:m.fit(x,y) for k,m in models.items()}


class Gate(Reentry):
    def __init__(self,predict):
        super().__init__("price")
        self.predict = predict
        self.offers = 0

    def __call__(self,i,row,goal,held):
        target = super().__call__(i,row,goal,held)
        if self.actions.get(i)=="enter":
            self.offers += 1
            if self.predict is not None and self.predict(row)<THRESHOLD:
                self.phase = "done"
                self.actions[i] = "skip"
                return 0.
        return target


def replay(rows,fee,predict=None):
    policy = Gate(predict)
    series,stats = simulate(rows,fee,target_limit=limit,policy=policy)
    events = windows(series,policy.actions)
    complete = [e for e in events if not e["censored"]]
    stats.update(dd=drawdown(series)["dd"],offers=policy.offers,accepted=len(events),
                 closed=len(complete),wins=sum(e["net"]>0 for e in complete))
    return stats,np.array([s["daily"] if s else np.nan for s in series]),complete


def examples(rows,times):
    _,_,events = replay(rows,PROTOCOL["cost"])
    return [dict(end=times[e["end"]],x=vector(rows[e["start"]]),win=e["net"]>0) for e in events]


def tier(s,base):
    # The final tier requires an independently verified forward result, unavailable here.
    reasons = []
    if s["closed"]<10:
        reasons.append("count")
    if s["net"]<=0:
        reasons.append("net")
    if s["dd"]<base["dd"]-1e-12:
        reasons.append("risk")
    if reasons:
        return dict(level=0,missing=reasons)
    if s["closed"]<30:
        reasons.append("candidateCount")
    if s["net"]<=base["net"]:
        reasons.append("edge")
    if s["stress"]<=max(0,base["stress"]):
        reasons.append("stress")
    if reasons:
        return dict(level=1,missing=reasons)
    if s["closed"]<100:
        reasons.append("reviewCount")
    if s.get("lower") is None or s["lower"]<=0:
        reasons.append("bound")
    return dict(level=2,missing=reasons+["forward"])


def evaluate(rows,times,models):
    results = {}
    for name in ("price",*MODELS):
        def predict(row):
            year = datetime.fromtimestamp(row["at"]/1000,timezone.utc).year
            return float(models[year][name].predict_proba([vector(row)])[0,1])
        gate = None if name=="price" else predict
        stats,daily,_ = replay(rows,PROTOCOL["cost"],gate)
        stats["stress"] = replay(rows,PROTOCOL["stress"],gate)[0]["net"]
        if name=="price":
            ref = daily
        else:
            stats["lower"] = lower(daily-ref)
            stats.update(tier(stats,results["price"]))
        results[name] = stats
    return results
