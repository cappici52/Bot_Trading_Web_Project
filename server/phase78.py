"""Fixed profit-protection comparison on previously studied historical windows."""
import json
import numpy as np

from . import archive61, archive73, archive74, archive75, archive76, phase75, phase76
from .exits73 import prepare, DAY, MINUTE, CAPITAL
from .exits78 import RULES, replay
from .phase73 import lower_bound, atomic, execution_lock
from .phase74 import regime, POLICY

ROOT = archive76.ROOT.parent/"phase78"
PLAN = dict(version=1, prior=archive74.PLAN, rules=list(RULES),
            exits="Prior stop retained. After +3% move to cost basis next minute, "
                  "5% trailing, half at +3%, trail 3 frozen hourly ATR14, "
                  "or linear 5% to 1% stop over seven days. Stops before ambiguous targets.",
            pick="Highest stressed net among five in 2024, tie by order. Freeze before "
                 "Jan-Jul 2025 evaluation. Seven earlier panels diagnostic only. Reused dates.",
            gates="Both dev and evaluation: 99% coverage, no missing regime, 50 trades, 20 dates, "
                  "positive halves and stress, DD<=30%, stressed lower bounds vs cash and "
                  "Phase74 positive. 20000 paired circular 14-day blocks .05/28.")


def lock_json(name,value):
    path = ROOT/name
    if not path.exists():
        atomic(path,value)
    if json.loads(path.read_text(encoding="utf8"))!=value:
        raise ValueError("Frozen study mismatch: "+name)


def impact(base,log):
    # Fix original budgets to isolate exit effects from later portfolio resizing.
    saved = missed = lost_winners = 0.
    rescued = large = 0
    for old,new in zip(base,log,strict=True):
        if (old["t"],old["symbol"])!=(new["t"],new["symbol"]):
            raise ValueError("Entries changed")
        a,b = old["net"],new["net"]
        delta = (b-a)*old["budget"]
        saved += max(delta,0)
        missed += max(-delta,0)
        rescued += int(a < -1e-10 and b >= -1e-10)
        if a>=.10 and delta<0:
            lost_winners -= delta
            large += 1
    return dict(saved=saved,missed=missed,rescued=rescued,large=large,lost=lost_winners)


def panel(frames,prior):
    start,end = prior["start"],prior["end"]
    trades = prepare(frames,start,end)
    decisions = {(t,s):POLICY[regime(frames["BTCUSDT"],t)["state"]] for t,s,_,_ in trades}
    coverage = min(len(f.loc[start:end-1])/((end-start)//MINUTE) for f in frames.values())
    missing = sum(regime(frames["BTCUSDT"],t)["state"]=="missing" for t,_,_,_ in trades)
    lower = lower_bound((end-start)//DAY)
    scores = {}
    for rule in ("original",*RULES):
        normal = replay(trades,decisions,start,end,rule)
        stressed = replay(trades,decisions,start,end,rule,1.5)
        log = normal.pop("log")
        curve = normal.pop("curve")
        if rule=="original":
            base,reference = log,stressed["curve"]
            old = prior["scores"]["original"]
            if (len(log)!=old["n"] or not np.allclose(curve,old["curve"],atol=1e-7,rtol=0)
                    or abs(stressed["net"]-old["stress"])>1e-9):
                raise ValueError("Phase 74 ledger mismatch")
        cash = lower(stressed["curve"],CAPITAL)
        edge = lower(stressed["curve"],reference)
        checks = dict(coverage=coverage>=.99 and not missing,count=len(log)>=50,
                      dates=len({r["t"]//DAY for r in log})>=20,dd=normal["dd"]<=.30,
                      halves=min(normal["halves"])>0,stress=stressed["net"]>0,cash=cash>0,edge=edge>0)
        scores[rule] = dict(**normal,stress=stressed["net"],cash=cash,edge=edge,
                            wins=sum(r["net"]>1e-10 for r in log),**impact(base,log),
                            failed=[k for k,v in checks.items() if not v])
    return dict(n=len(base),coverage=coverage,scores=scores)


def select(dev):
    return max(RULES,key=lambda k:dev["scores"][k]["stress"])


def study():
    prior = phase75.run()["panels"]
    def load(source,*args):
        return {s:source.load(*args,s) for s in archive61.SYMBOLS}
    frames = load(archive61)
    panels = {"dev":panel(frames,prior["dev"])}
    pick = select(panels["dev"])
    lock_json("selection.json",dict(pick=pick,dev=panels["dev"]))
    panels["test"] = panel(frames,prior["test"])
    del frames
    saved = json.loads(phase76.FILE.read_text(encoding="utf8"))
    if saved["plan"]!=archive76.PLAN:
        raise ValueError("Phase 76 protocol mismatch")
    panels["repeat"] = panel(load(archive76),saved["panels"]["repeat"])
    for source in (archive73,archive74,archive75):
        for key in source.WINDOWS:
            panels[key] = panel(load(source,key),prior[key])
    passed = all(not panels[k]["scores"][pick]["failed"] for k in ("dev","test"))
    return dict(plan=PLAN,panels=panels,pick=pick,passed=passed)


def run():
    archive75.register()
    archive76.register()
    ROOT.mkdir(exist_ok=True,parents=True)
    with execution_lock(ROOT/"study"):
        lock_json("protocol.json",PLAN)
        path = ROOT/"report.json"
        if not path.exists():
            atomic(path,study())
        data = json.loads(path.read_text(encoding="utf8"))
        pick = select(data["panels"]["dev"])
        lock_json("selection.json",dict(pick=pick,dev=data["panels"]["dev"]))
        passed = all(not data["panels"][k]["scores"][pick]["failed"] for k in ("dev","test"))
        if data["plan"]!=PLAN or data["pick"]!=pick or data["passed"]!=passed:
            raise ValueError("Inconsistent report")
        public = ROOT.parents[1]/"web"/"public"
        public.mkdir(exist_ok=True,parents=True)
        atomic(public/"study78.json",data)
        return data


if __name__=="__main__":
    report = run()
    print(report["pick"],report["passed"])
    for k,p in report["panels"].items():
        print(k,p["n"],{r:round(100*v["net"],2) for r,v in p["scores"].items()})
