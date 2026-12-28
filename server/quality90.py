"""Training and evaluation of historical plan quality. No live prediction path."""
import numpy as np

from .archive90 import FIELDS
from .planner35 import DAY

MODELS = ("logistic","boost")
CONTROLS = ("cash","all","noBTC","relative")


def features(p,symbol,tags):
    x = [symbol=="BTCUSDT",symbol=="ETHUSDT",tags["market"]=="up",
         tags["volatility"]=="high",tags["1h"]=="rising",tags["4h"]=="rising",
         tags["1d"]=="rising",tags["relative"]=="stronger",tags["volume"]=="active",
         tags["support"]=="near",tags["resistance"]=="room",p["rr"],p["style"]=="position"]
    if len(x)!=len(FIELDS) or not np.isfinite(x).all():
        raise ValueError("Invalid historical features")
    return [float(v) for v in x]


def training(history,start):
    rows = [r for r in history if r["until"]<start]
    if not rows or any(not r["created"]<r["at"]<r["until"] for r in rows):
        raise ValueError("Invalid or empty training fold")
    return rows


def probabilities(method,train,y,test):
    from sklearn.ensemble import GradientBoostingClassifier
    from sklearn.linear_model import LogisticRegression
    from sklearn.pipeline import make_pipeline
    from sklearn.preprocessing import StandardScaler
    if len(np.unique(y))!=2:
        raise ValueError("Both outcomes required")
    if method=="logistic":
        model = make_pipeline(StandardScaler(),LogisticRegression(C=.1,max_iter=500))
    elif method=="boost":
        model = GradientBoostingClassifier(max_depth=1,n_estimators=40,learning_rate=.05,
                                           min_samples_leaf=10,random_state=90)
    else:
        raise ValueError("Unknown estimator")
    return model.fit(train,y).predict_proba(test)[:,1]


def predict(method,train,test):
    x = [r["x"] for r in train]
    z = [r["x"] for r in test]
    payoffs = np.array([r["net"]/r["risk"] for r in train])
    wins = payoffs>0
    stops = np.array([r["stop"] for r in train])
    win = probabilities(method,x,wins,z)
    stop = probabilities(method,x,stops,z)
    gain = float(payoffs[wins].mean())
    loss = float(-payoffs[~wins].mean())
    predictions = []
    for row,p,q in zip(test,win,stop,strict=True):
        w,l = gain*row["risk"],loss*row["risk"]
        ev = float(p*w-(1-p)*l)
        predictions.append(dict(win=float(p),stop=float(q),gain=w,loss=l,ev=ev,
                                keep=ev>0,winRef=float(wins.mean()),stopRef=float(stops.mean())))
    return predictions


def calibration(rows,method,target):
    actual = np.array([r["net"]>0 if target=="win" else r["stop"] for r in rows],float)
    pred = np.array([r[method][target] for r in rows])
    ref = np.array([r[method][target+"Ref"] for r in rows])
    bins = []
    for i in range(5):
        ix = np.minimum((pred*5).astype(int),4)==i
        if ix.any():
            bins.append(dict(bucket=i,n=int(ix.sum()),forecast=float(pred[ix].mean()),
                             observed=float(actual[ix].mean())))
    return dict(brier=float(np.mean((pred-actual)**2)),reference=float(np.mean((ref-actual)**2)),
                ece=sum(b["n"]*abs(b["forecast"]-b["observed"]) for b in bins)/len(rows),bins=bins)


def keep(row,method):
    if method in MODELS:
        return row[method]["keep"]
    return {"cash":False,"all":True,"noBTC":row["symbol"]!="BTCUSDT",
            "relative":row["stronger"]}[method]


def summary(rows,method):
    chosen = [r for r in rows if keep(r,method)]
    return dict(n=len(chosen),wins=sum(r["net"]>0 for r in chosen),
                stops=sum(r["stop"] for r in chosen),net=sum(r["net"] for r in chosen),
                stress=sum(r["stress"] for r in chosen),gross=sum(r["gross"] for r in chosen))


def bounds(folds,method):
    # Shared draws per control. Keep the calendar and fold boundaries intact.
    rng = np.random.default_rng(90)
    draws = np.zeros((len(CONTROLS),20000))
    for fold in folds:
        n = (fold["end"]-fold["start"])//DAY
        daily = np.zeros((len(CONTROLS),n))
        for row in fold["rows"]:
            day = (row["at"]-fold["start"])//DAY
            for i,k in enumerate(CONTROLS):
                daily[i,day] += row["stress"]*(int(keep(row,method))-int(keep(row,k)))
        ix = rng.integers(n,size=(20000,(n+29)//30))
        widths = np.minimum(30,n-30*np.arange(ix.shape[1]))
        for i,v in enumerate(daily):
            sums = np.r_[0.,np.tile(v,2).cumsum()]
            draws[i] += (sums[ix+widths]-sums[ix]).sum(axis=1)
    return {k:float(np.quantile(d,.05/8)) for k,d in zip(CONTROLS,draws)}


def audit(folds,method):
    rows = [r for fold in folds for r in fold["rows"]]
    metrics = {k:calibration(rows,method,k) for k in ("win","stop")}
    lower = bounds(folds,method)
    parts = [summary(f["rows"],method) for f in folds]
    checks = dict(count=sum(r["n"] for r in parts)>=100 and min(r["n"] for r in parts)>=20,
                  positive=all(min(r["net"],r["stress"])>0 for r in parts),
                  calibration=all(m["brier"]<m["reference"] and m["ece"]<=.05 for m in metrics.values()),
                  controls=min(lower.values())>0)
    return dict(metrics=metrics,lower=lower,checks=checks,passed=all(checks.values()))
