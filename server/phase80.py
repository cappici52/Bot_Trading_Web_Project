"""Frozen offline walk-forward audit. No live orders or model promotion."""
import json


from . import phase79, phase75, archive61, archive75
from .exits73 import simulate, DAY, MINUTE, CAPITAL
from .frames75 import btc_history
from .phase73 import START, SPLIT, END, atomic, execution_lock, lower_bound
from .walk80 import STATES, market, monthly, describe, association

ROOT = phase79.ROOT.parent/"phase80"
PLAN = dict(version=1,prior=phase79.PLAN,
            refit="Expanding at each UTC month start. Full seven-day labels strictly before cutoff. "
                  "Refit scaling, L2 logistic and median cutoff. No search or regime filtering.",
            regime="Last completed UTC BTC daily close vs seven days earlier, +/-3% inclusive.",
            drift="Mean shift in original training SD. Monthly Pearson correlation of mean absolute "
                  "shift with Brier error minus constant training-rate Brier error. Descriptive only.",
            gates="Both Phase 79 windows independently, same gates plus positive stressed "
                  "paired lower bound vs frozen model. No live changes.")


def evaluate(frames,closes,prior,expected,history,fixed,rate):
    start,end = prior["start"],prior["end"]
    rows,trades,picks,base,missing = phase79.observations(frames,prior)
    for r in rows:
        r["market"] = market(closes,r["t"])
    months = monthly(rows,history+rows,start,end,fixed,rate)
    for r,old in zip(rows,expected["rows"],strict=True):
        if any(r[k]!=old[k] for k in ("t","symbol","x","net")) or r["fixedKeep"]!=old["keep"]:
            raise ValueError("Phase 79 signal mismatch")
    stats = describe(rows,fixed,rate)
    groups = {s:describe([r for r in rows if r["market"]==s],fixed,rate) for s in STATES}
    portfolios,curves = {},{}
    for key in ("original","fixed","walk"):
        keys = {(r["t"],r["symbol"]) for r in rows if key=="original" or r[key+"Keep"]}
        chosen = {k:v if k in keys else (0,"skip") for k,v in picks.items()}
        normal = base if key=="original" else simulate(trades,key,start,end,decisions=chosen)
        high = simulate(trades,key,start,end,1.5,decisions=chosen)
        curves[key] = high["curve"]
        portfolios[key] = dict(n=len(keys),dates=len({t//DAY for t,_ in keys}),
                               net=normal["net"],dd=normal["dd"],cost=normal["costs"],
                               stress=high["net"],halves=normal["halves"])
        if key!="walk":
            ref = expected["kept" if key=="fixed" else "original"]
            if any(abs(portfolios[key][k]-ref[k])>1e-8 for k in ("net","dd","cost","stress","n")):
                raise ValueError("Phase 79 portfolio mismatch")
    lower = lower_bound((end-start)//DAY)
    bounds = {k:lower(curves["walk"],v) for k,v in
              (("cash",CAPITAL),("original",curves["original"]),("fixed",curves["fixed"]))}
    w = portfolios["walk"]
    coverage = min(len(f.loc[start:end-1])/((end-start)//MINUTE) for f in frames.values())
    checks = dict(auc=(stats["walk"]["auc"] or 0)>.5,
                  lift=stats["walk"]["hits"]*stats["n"]>stats["big"]*w["n"],
                  coverage=coverage>=.99 and not missing and all(r["x"] is not None for r in rows),
                  count=w["n"]>=50,dates=w["dates"]>=20,halves=min(w["halves"])>0,
                  stress=w["stress"]>0,dd=w["dd"]<=.30,**{k:v>0 for k,v in bounds.items()})
    history.extend(rows)
    return dict(**stats,months=months,groups=groups,portfolios=portfolios,bounds=bounds,
                failed=[k for k,v in checks.items() if not v])


def study():
    old = json.loads((phase79.ROOT/"report.json").read_text(encoding="utf8"))
    prior = json.loads(phase75.FILE.read_text(encoding="utf8"))
    if old["plan"]!=phase79.PLAN or prior["plan"]!=archive75.PLAN:
        raise ValueError("Previous protocol changed")
    fixed = old["model"]
    history = list(old["panels"]["train"]["rows"])
    if phase79.fit(history,START)!=fixed:
        raise ValueError("Frozen model mismatch")
    rate = sum(r["net"]>.1 for r in history)/len(history)
    frames = {s:archive61.load(s) for s in archive61.SYMBOLS}
    closes = btc_history(frames["BTCUSDT"])
    panels = {}
    for key,start,end in (("dev",START,SPLIT),("test",SPLIT,END)):
        p = prior["panels"][key]
        if (p["start"],p["end"])!=(start,end):
            raise ValueError("Unexpected period")
        panels[key] = evaluate(frames,closes,p,old["panels"][key],history,fixed,rate)
    months = [m for p in panels.values() for m in p["months"]]
    return dict(plan=PLAN,panels=panels,rate=rate,
                correlation={k:association(months,k) for k in ("fixed","walk")},
                passed=all(not p["failed"] for p in panels.values()))


def run():
    archive75.register()
    ROOT.mkdir(exist_ok=True,parents=True)
    with execution_lock(ROOT/"study"):
        protocol = ROOT/"protocol.json"
        if not protocol.exists():
            atomic(protocol,PLAN)
        if json.loads(protocol.read_text(encoding="utf8"))!=PLAN:
            raise ValueError("Phase 80 protocol changed")
        path = ROOT/"report.json"
        if not path.exists():
            atomic(path,study())
        data = json.loads(path.read_text(encoding="utf8"))
        if data["plan"]!=PLAN or data["passed"]!=all(not data["panels"][k]["failed"] for k in ("dev","test")):
            raise ValueError("Invalid Phase 80 report")
        public = ROOT.parents[1]/"web"/"public"
        public.mkdir(exist_ok=True,parents=True)
        atomic(public/"study80.json",data)
        return data


if __name__=="__main__":
    data = run()
    print(data["correlation"],data["passed"])
    for k,p in data["panels"].items():
        print(k,p["failed"],p["portfolios"]["walk"],p["bounds"])
