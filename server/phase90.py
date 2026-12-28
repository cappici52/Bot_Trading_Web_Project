"""Expanding chronological plan-quality research. No automatic deployment."""
import json
import math

from . import archive61, archive88, phase89
from .archive90 import prepare, ROOT, PLAN, FOLDS, SYMBOLS
from .meta_history import atomic, execution_lock
from .quality90 import MODELS, CONTROLS, audit, features, predict, summary, training
from .regime89 import factors
from .replay86 import DURATIONS


def stopped(result,p,buy):
    # Opening gaps at or above TP3 are favorable target fills. A trailing
    # stop below TP3 may also close in profit.
    if result["reason"]=="gap":
        sale = buy+result["gross"]/p["units"]
        return sale<p["targets"][2] and not math.isclose(sale,p["targets"][2],rel_tol=1e-12)
    if result["reason"] not in ("stop","target","timeout"):
        raise ValueError("Unknown exit")
    return result["reason"]=="stop"


def extract(panels,frames,reference):
    start,end = panels["BTCUSDT"]["start"],panels["BTCUSDT"]["end"]
    rows = []
    pending = 0
    for s in SYMBOLS:
        panel = panels[s]
        if (panel["start"],panel["end"])!=(start,end):
            raise ValueError("Mismatched windows")
        for event in panel["entries"]:
            if event["status"]=="pending":
                pending += 1
                continue
            p,r,t = event["plan"],event["result"],event["at"]
            if event["status"]!="closed" or not start<=p["created"]<t<end or not p["risk"]>0:
                raise ValueError("Invalid observation")
            tags = factors(frames[s],frames["BTCUSDT"],s,p)
            rows.append(dict(symbol=s,created=p["created"],at=t,until=t+DURATIONS[p["style"]],
                             x=features(p,s,tags),risk=p["risk"],style=p["style"],
                             stronger=tags["relative"]=="stronger",
                             stop=bool(stopped(r,p,float(frames[s].at[t,"open"]))),
                             net=r["net"],stress=r["stress"],gross=r["gross"]))
    total = summary(rows,"all")
    prev = reference["scores"]["all"]
    if pending!=reference["pending"] or any(not math.isclose(total[k],prev[k],abs_tol=1e-7)
                                          for k in ("n","net","stress","gross")):
        raise ValueError("Phase 89 reconciliation failed")
    return dict(start=start,end=end,pending=pending,rows=sorted(rows,key=lambda r:r["at"]))


def dataset(initial):
    report = json.loads((phase89.ROOT/"report.json").read_text(encoding="utf8"))
    if report["plan"]!=phase89.PLAN or report["choice"]!="relative/stronger":
        raise ValueError("Unexpected Phase 89 baseline")
    frames = {s:phase89.history(s) for s in SYMBOLS}
    first = extract(initial,frames,report["check"])
    frames = {s:archive61.load(s) for s in SYMBOLS}
    folds = [extract({s:archive88.read(s,k) for s in SYMBOLS},frames,report["periods"][k]) for k in FOLDS]
    return dict(plan=PLAN,first=first,folds=folds)


def evaluate(first,folds):
    history = list(first["rows"])
    boundary = first["end"]
    for fold in folds:
        if fold["start"]!=boundary or not fold["rows"]:
            raise ValueError("Non-contiguous or empty evaluation")
        train = training(history,boundary)
        fold.update(train=len(train),purged=len(history)-len(train))
        for method in MODELS:
            forecasts = predict(method,train,fold["rows"])
            for r,pred in zip(fold["rows"],forecasts,strict=True):
                r[method] = pred
        history.extend(fold["rows"])
        boundary = fold["end"]
    rows = [r for fold in folds for r in fold["rows"]]
    def scores(items):
        return {k:summary(items,k) for k in (*CONTROLS,*MODELS)}
    periods = {k:dict(start=f["start"],end=f["end"],train=f["train"],purged=f["purged"],
                      scores=scores(f["rows"])) for k,f in zip(FOLDS,folds,strict=True)}
    details = [{k:v for k,v in r.items() if k not in ("x","until")} for r in rows]
    return dict(plan=PLAN,initial=len(first["rows"]),pending=first["pending"]+sum(f["pending"] for f in folds),
                scores=scores(rows),periods=periods,details=details,
                audits={k:audit(folds,k) for k in MODELS})


def run():
    initial = prepare()
    with execution_lock(ROOT/"study"):
        path = ROOT/"features.json"
        if not path.exists():
            atomic(path,dataset(initial))
        data = json.loads(path.read_text(encoding="utf8"))
        if data["plan"]!=PLAN:
            raise ValueError("Mismatched feature cache")
        report = evaluate(data["first"],data["folds"])
        atomic(ROOT/"report.json",report)
        public = ROOT.parents[1]/"web"/"public"
        public.mkdir(exist_ok=True,parents=True)
        atomic(public/"study90.json",report)
        return report


if __name__=="__main__":
    data = run()
    print(data["scores"])
    for method,a in data["audits"].items():
        print(method,a["checks"],a["lower"])
