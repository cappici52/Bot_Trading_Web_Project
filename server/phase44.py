"""One-shot audit of prior decisions. No tuning, model selection or live execution."""
import time
import numpy as np
from .ledger44 import ROOT,accounts
from .cross44 import compare,TOLERANCE
from .phase43 import report as research,source
from .phase42 import report as validation
from .protocol42 import KNOWN, BTC, DAY
from .phase41 import targets, REPORT as ROTATION
from .selection41 import history, signals, ranks, schedule, DATES
from .transfer42 import replay,stats
from .edge_history import verify_cutoff
from .meta_history import atomic
from .confirm19 import read
from .runtime import execution_lock

REPORT = ROOT/"review.json"
COST = .0015


def rotation():
    o,c,v = history()
    scores,gate = signals(c,v)
    prior = read(ROTATION)
    original = next(r for r in prior["rows"] if r["period"]=="weekly" and r["k"]==2)
    later = validation()["panels"]
    result = []
    for names in (list(c),[BTC,*KNOWN]):
        plan = targets(ranks(scores[names],schedule("weekly")),gate,2,"buffer")
        curve,_,fees = replay(o.loc[DATES,names],plan,2,COST,True)
        result.append(dict(**stats(curve),fees=fees))
    if abs(result[0]["net"]-original["net"])*10000>TOLERANCE or abs(result[0]["fees"]-original["cost"])>TOLERANCE:
        raise ValueError("Phase 41 discrepancy")
    for key in ("time","both"):
        p = next(v for v in later if v["key"]==key)
        r = next(v for v in p["rows"] if v["key"]=="W2" and v["size"]==1.)
        result.append(dict(net=r["net"],dd=r["dd"],fees=r["costs"]))
    return result


def timing(prices,events):
    samples = []
    for e in events:
        if e["state"]!="alts":
            continue
        t = e["at"]
        if t+8*DAY>prices.index[-1] or t-DAY<prices.index[0]:
            continue
        def trade(start,end,names):
            ratio = prices.loc[t+end*DAY,names]/prices.loc[t+start*DAY,names]
            return float(ratio.mean()*(1-COST)/(1+COST)-1)
        coins = list(e["weights"])
        normal = trade(0,7,coins)
        samples.append(dict(at=t,base=normal,btc=trade(0,7,[BTC]),sooner=trade(-1,7,coins),delay=trade(1,7,coins),
                            early=trade(0,6,coins),late=trade(0,8,coins)))
    if not samples:
        return dict(n=0,means=None,better=None)
    return dict(n=len(samples),
                means={k:float(np.mean([s[k] for s in samples])) for k in ("base","btc","sooner","delay","early","late")},
                better={k:sum(s[k]>s["base"] for s in samples) for k in ("btc","sooner","delay","early","late")})


def report():
    data = read(REPORT)
    if not data or data["version"]!=1 or len(data["panels"])!=3 or len(data["accounts"])!=19:
        raise ValueError("Incomplete audit")
    return data


def build():
    with execution_lock(ROOT/"audit"):
        if REPORT.exists():
            return report()
        verify_cutoff()
        study = research()
        rotations = rotation()
        panels = []
        for panel in study["panels"]:
            prices = source(panel["key"])[0]
            timing_result = timing(prices,panel["history"])
            audit = compare(panel)
            panels.append(dict(key=panel["key"],timing=timing_result,**audit))
        ledgers = accounts()
        ok = all(r["ok"] for r in ledgers) and all(not p["changed"] and
              all(r["ok"] for r in p["checks"]) for p in panels)
        data = dict(version=1,at=time.time_ns()//1000000,accounts=ledgers,rotation=rotations,
                    panels=panels,ok=ok,tolerance=TOLERANCE)
        atomic(REPORT,data)
        return data


if __name__=="__main__":
    d = build()
    print(d["ok"],sum(a.get("fills",0) for a in d["accounts"]),d["rotation"])
    for p in d["panels"]:
        print(p["key"],p["weeks"],p["changed"],max(r["error"] for r in p["checks"]),p["timing"])
