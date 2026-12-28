"""Historical ranking study. Never writes to the planner or trading workers."""
import json
import numpy as np

from . import archive61, archive73, archive74, archive75, archive76, phase75, phase76
from .exits73 import prepare, simulate, MINUTE, DAY, CAPITAL
from .features79 import features, fit, score, auc, FIELDS, PENALTY
from .phase73 import lower_bound, atomic, execution_lock, START, SPLIT, END
from .phase74 import regime, POLICY

ROOT = archive76.ROOT.parent/"phase79"
PLAN = dict(version=1,prior=archive74.PLAN,fields=list(FIELDS),penalty=PENALTY,
            label="Phase 74 realized net strictly above 10% vs all other entries",
            split="Seven prior windows through 2023, train standardization and median logit. "
                  "No refit or threshold search. Evaluate 2024 and Jan-Jul 2025 independently. "
                  "Previously studied periods. Skip unavailable inputs.",
            gates="Both evaluations: AUC > .5 and higher big-win share than original, "
                  ">=99% coverage and no missing features or regimes, >=50 retained on >=20 dates, "
                  "positive halves and stress, DD<=30%, positive paired stressed bounds vs cash "
                  "and original, circular 14d blocks 20000 draws .05/28.")


def freeze(name,value):
    path = ROOT/name
    if not path.exists():
        atomic(path,value)
    if json.loads(path.read_text(encoding="utf8"))!=value:
        raise ValueError("Frozen Phase 79 file mismatch")


def observations(frames,prior):
    start,end = prior["start"],prior["end"]
    trades = prepare(frames,start,end)
    btc = frames["BTCUSDT"]
    states = {(t,s):regime(btc,t)["state"] for t,s,_,_ in trades}
    decisions = {k:POLICY[v] for k,v in states.items()}
    base = simulate(trades,"original",start,end,decisions=decisions)
    expected = prior["scores"]["original"]
    if (len(base["history"])!=expected["n"] or
            not np.allclose(base["curve"],expected["curve"],rtol=0,atol=1e-7)):
        raise ValueError("Original replay changed")
    rows = [dict(t=r["t"],symbol=r["symbol"],net=r["net"],
                 x=features(frames[r["symbol"]],btc,r["t"])) for r in base["history"]]
    return rows,trades,decisions,base,"missing" in states.values()


def rank(rows,model):
    for r in rows:
        r["score"] = score(model,r["x"])
        r["keep"] = r["score"] is not None and r["score"]>=model["cut"]


def summary(rows):
    return dict(n=len(rows),big=sum(r["net"]>.10 for r in rows),
                losses=sum(r["net"]<0 for r in rows))


def describe(rows):
    return dict(rows=rows,auc=auc(rows),original=summary(rows),
                kept=summary([r for r in rows if r["keep"]]))


def evaluate(frames,prior,model):
    start,end = prior["start"],prior["end"]
    rows,trades,picks,base,missing = observations(frames,prior)
    rank(rows,model)
    result = describe(rows)
    ref = simulate(trades,"original",start,end,1.5,decisions=picks)
    allowed = {(r["t"],r["symbol"]) for r in rows if r["keep"]}
    selected = {k:v if k in allowed else (0,"skip") for k,v in picks.items()}
    kept = simulate(trades,"filtered",start,end,decisions=selected)
    stress = simulate(trades,"filtered",start,end,1.5,decisions=selected)
    for key,row,high in (("original",base,ref),("kept",kept,stress)):
        result[key].update(net=row["net"],dd=row["dd"],cost=row["costs"],stress=high["net"])
    lower = lower_bound((end-start)//DAY)
    cash = lower(stress["curve"],CAPITAL)
    edge = lower(stress["curve"],ref["curve"])
    coverage = min(len(f.loc[start:end-1])/((end-start)//MINUTE) for f in frames.values())
    a,b = result["original"],result["kept"]
    checks = dict(auc=(result["auc"] or 0)>.5,lift=b["big"]*a["n"]>a["big"]*b["n"],
                  coverage=coverage>=.99 and not missing and all(r["x"] is not None for r in rows),
                  count=b["n"]>=50,dates=len({t//DAY for t,_ in allowed})>=20,
                  halves=min(kept["halves"])>0,stress=stress["net"]>0,dd=kept["dd"]<=.30,
                  cash=cash>0,edge=edge>0)
    result.update(cash=cash,edge=edge,failed=[k for k,v in checks.items() if not v])
    return result


def study():
    saved = json.loads(phase76.FILE.read_text(encoding="utf8"))
    previous = json.loads(phase75.FILE.read_text(encoding="utf8"))
    if saved["plan"]!=archive76.PLAN or previous["plan"]!=archive75.PLAN:
        raise ValueError("Prior protocol mismatch")
    panels = previous["panels"]
    def load(source,*args):
        return {s:source.load(*args,s) for s in archive61.SYMBOLS}
    train = observations(load(archive76),saved["panels"]["repeat"])[0]
    for source in (archive73,archive74,archive75):
        for key in source.WINDOWS:
            train.extend(observations(load(source,key),panels[key])[0])
    train.sort(key=lambda r:(r["t"],r["symbol"]))
    model = fit(train,START)
    freeze("model.json",model)
    rank(train,model)
    report = {"train":describe(train)}
    frames = load(archive61)
    for key,start,end in (("dev",START,SPLIT),("test",SPLIT,END)):
        prior = panels[key]
        if (prior["start"],prior["end"])!=(start,end):
            raise ValueError("Evaluation dates changed")
        report[key] = evaluate(frames,prior,model)
    return dict(plan=PLAN,model=model,panels=report,
                passed=all(not report[k]["failed"] for k in ("dev","test")))


def run():
    archive75.register()
    archive76.register()
    ROOT.mkdir(exist_ok=True,parents=True)
    with execution_lock(ROOT/"study"):
        freeze("protocol.json",PLAN)
        path = ROOT/"report.json"
        if not path.exists():
            atomic(path,study())
        data = json.loads(path.read_text(encoding="utf8"))
        freeze("model.json",data["model"])
        if data["plan"]!=PLAN or data["passed"]!=all(not data["panels"][k]["failed"] for k in ("dev","test")):
            raise ValueError("Invalid report")
        public = ROOT.parents[1]/"web"/"public"
        public.mkdir(exist_ok=True,parents=True)
        atomic(public/"study79.json",data)
        return data


if __name__=="__main__":
    for window,p in run()["panels"].items():
        print(window,{k:v for k,v in p.items() if k!="rows"})
