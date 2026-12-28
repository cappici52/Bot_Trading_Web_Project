"""Read-only BTC regime study with frozen Phase 73 entry slots."""
import json
import numpy as np
import pandas as pd

from . import archive74, archive73, archive61
from .archive74 import ROOT, PLAN, POLICY
from .exits73 import prepare, simulate, MINUTE, HOUR, DAY, CAPITAL
from .phase73 import lower_bound, START, SPLIT, END, execution_lock, atomic

FILE = ROOT/"results.json"


def classify(change, volatility):
    if not np.isfinite([change,volatility]).all():
        return "missing"
    if volatility>=.01:
        return "volatile"
    if change>=.03:
        return "strong"
    if change>=.01:
        return "up"
    return "down" if change<=-.01 else "range"


def regime(btc, entry):
    cut = entry-MINUTE
    # The final minute of the last closed hour precedes the decision.
    window = btc.close.reindex(pd.RangeIndex(cut-25*HOUR,cut,MINUTE)).to_numpy()
    if not np.isfinite(window).all() or (window<=0).any():
        return dict(state="missing",change=None,volatility=None)
    closes = window[59::60]
    change = float((closes[-1]-closes[0])/closes[0])
    volatility = float(np.std(closes[1:]/closes[:-1]-1,ddof=1))
    return dict(state=classify(change,volatility),change=change,volatility=volatility)


def panel(frames,start,end):
    trades = prepare(frames,start,end)
    if not trades:
        raise ValueError("No eligible Phase 73 signals")
    btc = frames["BTCUSDT"]
    states = {t:regime(btc,t) for t in {r[0] for r in trades}}
    picks = {(t,s):POLICY[states[t]["state"]] for t,s,_,_ in trades}
    matched = {k:(weight,"stop5") for k,(weight,_) in picks.items()}
    scores, curves = {}, {}
    for rule,decisions in (("hold",None),("stop5",None),("matched",matched),("adaptive",picks)):
        row = simulate(trades,rule,start,end,decisions=decisions)
        stress = simulate(trades,rule,start,end,1.5,decisions=decisions)
        log = row.pop("history")
        scores[rule] = dict(**row,stress=stress["net"],n=len(log),wins=sum(x["net"]>0 for x in log),
                            days=len({x["t"]//DAY for x in log}))
        curves[rule] = stress["curve"]
        if rule=="adaptive":
            fills = {(x["t"],x["symbol"]):x for x in log}
    decisions = [dict(t=t,symbol=s,**states[t],weight=w,rule=k,trade=fills.get((t,s)))
                 for (t,s),(w,k) in picks.items()]
    coverage = {s:len(f.loc[start:end-1])/((end-start)//MINUTE) for s,f in frames.items()}
    adaptive = scores["adaptive"]
    lower = lower_bound((end-start)//DAY)
    refs = dict(cash=CAPITAL,hold=curves["hold"],stop5=curves["stop5"],matched=curves["matched"])
    limits = {k:lower(curves["adaptive"],ref) for k,ref in refs.items()}
    checks = dict(count=adaptive["n"]>=50,days=adaptive["days"]>=20,
                  coverage=min(coverage.values())>=.99 and all(x["state"]!="missing" for x in decisions),
                  dd=adaptive["dd"]<=.30,halves=min(adaptive["halves"])>0,stress=adaptive["stress"]>0,
                  **{k:v>0 for k,v in limits.items()})
    return dict(start=start,end=end,coverage=coverage,decisions=decisions,scores=scores,limits=limits,
                failed=[k for k,v in checks.items() if not v])


def quarter(key,archive):
    first,end = (int(pd.Timestamp(d,tz="UTC").timestamp()*1000) for d in archive.WINDOWS[key])
    return panel({s:archive.load(key,s) for s in archive61.SYMBOLS},first+2*DAY,end)


def run():
    archive74.register()
    with execution_lock(ROOT/"study"):
        if not FILE.exists():
            frames = {s:archive61.load(s) for s in archive61.SYMBOLS}
            panels = dict(dev=panel(frames,START,SPLIT),test=panel(frames,SPLIT,END))
            del frames
            for archive in (archive73,archive74):
                for key in archive.WINDOWS:
                    panels[key] = quarter(key,archive)
            atomic(FILE,dict(plan=PLAN,panels=panels,
                             passed=all(not panels[k]["failed"] for k in ("dev","test"))))
        data = json.loads(FILE.read_text(encoding="utf8"))
        if data["plan"]!=PLAN or data["passed"]!=all(not data["panels"][k]["failed"] for k in ("dev","test")):
            raise ValueError("Invalid report")
        return data


if __name__=="__main__":
    report = run()
    public = ROOT.parents[1]/"web"/"public"
    public.mkdir(exist_ok=True,parents=True)
    atomic(public/"study74.json",report)
    for k,p in report["panels"].items():
        print(k,p["coverage"],p["failed"])
        for rule,r in p["scores"].items():
            print(rule,r["n"],round(r["final"],2),*(round(r[a]*100,2) for a in ("net","dd","stress")))
