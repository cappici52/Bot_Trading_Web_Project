"""Out-of-symbol replay. No test asset may enter a model fit or its cutoff."""
import json
import numpy as np

from . import archive61, archive81, phase79
from .archive81 import ROOT, PLAN, TRAIN, WINDOWS, timestamp
from .exits73 import prepare, simulate, MINUTE, DAY, CAPITAL
from .features79 import features, fit, auc
from .phase73 import START, atomic, execution_lock, lower_bound
from .phase74 import regime, POLICY
from .walk80 import monthly

METHODS = ("original","fixed","walk")


def source_models(saved):
    if saved["plan"]!=phase79.PLAN:
        raise ValueError("Unexpected source protocol")
    train = saved["panels"]["train"]["rows"]
    history = train+saved["panels"]["dev"]["rows"]
    if any(r["symbol"] not in TRAIN for r in history):
        raise ValueError("Test symbol in training data")
    fixed = fit(train,START)
    if fixed!=saved["model"]:
        raise ValueError("Frozen Phase 79 model mismatch")
    return history,fixed,sum(r["net"]>.10 for r in train)/len(train)


def opportunities(symbol,frame,btc,start,end,source):
    if symbol in TRAIN:
        raise ValueError("Training asset in evaluation")
    trades = prepare({symbol:frame},start,end)
    states = {(t,s):regime(btc,t)["state"] for t,s,_,_ in trades}
    picks = {k:POLICY[v] for k,v in states.items()}
    base = simulate(trades,"original",start,end,decisions=picks)
    rows = [dict(t=r["t"],net=r["net"],x=features(frame,btc,r["t"])) for r in base["history"]]
    # The history argument contains only BTC, ETH and SOL, even in the second period.
    history,fixed,rate = source
    monthly(rows,history,start,end,fixed,rate)
    return trades,picks,rows,base,"missing" in states.values()


def choices(rows,picks,key):
    kept = [r for r in rows if key=="original" or r[key+"Keep"]]
    times = {r["t"] for r in kept}
    return kept,{k:v if k[0] in times else (0,"skip") for k,v in picks.items()}


def sleeve(symbol,frame,btc,start,end,source):
    trades,picks,rows,base,missing = opportunities(symbol,frame,btc,start,end,source)
    scores = {}
    for key in METHODS:
        kept,chosen = choices(rows,picks,key)
        normal = base if key=="original" else simulate(trades,key,start,end,decisions=chosen)
        stress = simulate(trades,key,start,end,1.5,decisions=chosen)
        if len(normal["history"])!=len(kept):
            raise ValueError("Entry reconciliation failed")
        scores[key] = dict(n=len(kept),big=sum(r["net"]>.1 for r in kept),net=normal["net"],
                           cost=normal["costs"],curve=normal["curve"],stress=stress["curve"])
    coverage = len(frame.loc[start:end-1])/((end-start)//MINUTE)
    return dict(symbol=symbol,coverage=coverage,scores=scores,rows=rows,
                missing=missing or any(r["x"] is None for r in rows))


def combine(parts,key):
    # Linear proportional fills allow exact rescaling from 10k per sleeve to 10k total.
    scores = [p["scores"][key] for p in parts]
    curve = np.mean([s["curve"] for s in scores],axis=0)
    stress = np.mean([s["stress"] for s in scores],axis=0)
    rows = [r for p in parts for r in p["rows"]]
    selected = [r for r in rows if key=="original" or r[key+"Keep"]]
    mid = curve[len(curve)//2]
    rank = None if key=="original" else auc([dict(score=r[key],net=r["net"]) for r in rows])
    return dict(n=len(selected),big=sum(r["net"]>.1 for r in selected),auc=rank,
                dates=len({r["t"]//DAY for r in selected}),net=float(curve[-1]/CAPITAL-1),
                dd=float((1-curve/np.maximum.accumulate(curve)).max()),
                halves=[float(mid/CAPITAL-1),float(curve[-1]/mid-1)],
                positive=sum(s["net"]>0 for s in scores),cost=sum(s["cost"] for s in scores)/len(scores),
                stress=float(stress[-1]/CAPITAL-1)),stress


def evaluate(key,group,btc,source):
    first,end = map(timestamp,WINDOWS[key])
    start = first+2*DAY
    parts = []
    for s,turnover in group:
        part = sleeve(s,archive81.load(key,s),btc,start,end,source)
        part["turnover"] = turnover
        parts.append(part)
    coverage = min([len(btc.loc[start:end-1])/((end-start)//MINUTE)]+[p["coverage"] for p in parts])
    lower = lower_bound((end-start)//DAY)
    scores,curves = {},{"cash":CAPITAL}
    for method in METHODS:
        row,curve = combine(parts,method)
        scores[method] = row
        if method!="original":
            bounds = {k:lower(curve,ref) for k,ref in curves.items()}
            base = scores["original"]
            checks = dict(coverage=coverage>=.99 and not any(p["missing"] for p in parts),
                          auc=(row["auc"] or 0)>.5,lift=row["big"]*base["n"]>base["big"]*row["n"],
                          count=row["n"]>=50,dates=row["dates"]>=20,dd=row["dd"]<=.3,
                          halves=min(row["halves"])>0,stress=row["stress"]>0,
                          **{k:v>0 for k,v in bounds.items()})
            row.update(bounds=bounds,failed=[k for k,v in checks.items() if not v])
        curves[method] = curve
    for p in parts:
        del p["rows"]
        for s in p["scores"].values():
            del s["curve"],s["stress"],s["cost"]
    return dict(start=start,end=end,coverage=coverage,scores=scores,assets=parts)


def verdict(panels):
    return {m:all(not panels[k]["scores"][m]["failed"] for k in WINDOWS) for m in METHODS[1:]}


def run():
    groups = archive81.register()
    with execution_lock(ROOT/"study"):
        path = ROOT/"report.json"
        if not path.exists():
            source = source_models(json.loads((phase79.ROOT/"report.json").read_text(encoding="utf8")))
            btc = archive61.load("BTCUSDT")
            panels = {k:evaluate(k,g,btc,source) for k,g in groups.items()}
            atomic(path,dict(plan=PLAN,groups=groups,panels=panels,passed=verdict(panels)))
        data = json.loads(path.read_text(encoding="utf8"))
        if data["plan"]!=PLAN or data["groups"]!=groups or data["passed"]!=verdict(data["panels"]):
            raise ValueError("Invalid transfer report")
        public = ROOT.parents[1]/"web"/"public"
        public.mkdir(exist_ok=True,parents=True)
        atomic(public/"study81.json",data)
        return data


if __name__=="__main__":
    data = run()
    for k,p in data["panels"].items():
        print(k,p["coverage"])
        for method,r in p["scores"].items():
            print(method,r["n"],r["big"],r["net"],r["stress"],r.get("failed"))
