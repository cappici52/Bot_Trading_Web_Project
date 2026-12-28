"""Risk comparisons on the existing archived Phase 83 windows only."""
import json
import math

import numpy as np
import pandas as pd

from . import archive61, archive81, archive83, phase79, phase81, phase83
from .bench83 import daily, targets, holdings
from .exits73 import CAPITAL, DAY, simulate
from .phase73 import lower_bound, atomic, execution_lock
from .risk84 import CAP, ratios, attribution, passive

ROOT = archive81.ROOT.parent/"phase84"
CONTROLS = ("cash","hold","hold5","hold10","dca","sma","trend")
BOTS = phase81.METHODS
PLAN = dict(version=1,prior=phase83.PLAN,controls=list(CONTROLS),cap=CAP,
            budget="Phase 81 sizing retained. 25% of sleeve balance on entry for daily rules. "
                   "DCA splits 25% of starting capital. Additional 5% and 10% holds. No leverage.",
            risk="UTC daily returns, zero target and yield, sample SD, downside RMS, sqrt(365).",
            attribution="Equal basket on realized trade intervals vs time-weighted reference notional "
                        "buy and hold. Mark stopped trades at next minute open, separate fill residual.",
            gates="Require higher net and positive stressed lower bound vs all seven controls in "
                  "both windows. Paired circular 14-day blocks, 20000 draws, tail .05/42.")


def panel(key,group,prior,btc,source):
    start,end = prior["start"],prior["end"]
    opens = {}
    logs = {m:[] for m in BOTS}
    results = {m:[] for m in (*CONTROLS,*BOTS)}
    for symbol,_ in group:
        frame = archive81.load(key,symbol)
        data = daily(frame,start,end)
        opens[symbol] = frame.loc[start:end-1,"open"].to_numpy(copy=True)
        history = pd.concat([archive83.warmup(symbol,start),data.mark],verify_integrity=True)
        for k in CONTROLS:
            signal = targets(history,data.index,k) if k in ("sma","trend") else None
            row = passive(data,k,signal)
            row["stress"] = passive(data,k,signal,1.5)["curve"]
            row["missing"] = int(np.isnan(signal).sum()) if signal is not None else 0
            results[k].append(row)
        trades,picks,rows,base,_ = phase81.opportunities(symbol,frame,btc,start,end,source)
        if any(weight>CAP for weight,_ in picks.values()):
            raise ValueError("Budget exceeded")
        for k in BOTS:
            _,chosen = phase81.choices(rows,picks,k)
            normal = base if k=="original" else simulate(trades,k,start,end,decisions=chosen)
            stressed = simulate(trades,k,start,end,1.5,decisions=chosen)
            logs[k].extend(normal["history"])
            results[k].append(dict(curve=normal["curve"],cost=normal["costs"],missing=0,
                                   exposure=holdings(normal["history"],data),stress=stressed["curve"]))
    scores,curves = {},{}
    for k,parts in results.items():
        curve = np.mean([v["curve"] for v in parts],axis=0)
        stress = np.mean([v["stress"] for v in parts],axis=0)
        invested = np.mean([v["exposure"] for v in parts],axis=0)
        row = dict(**ratios(curve),net=float(curve[-1]/CAPITAL-1),stress=float(stress[-1]/CAPITAL-1),
                   dd=float((1-curve/np.maximum.accumulate(curve)).max()),
                   exposure=float(np.mean(invested[1:]/curve[1:])),curve=curve.tolist(),
                   missing=sum(v["missing"] for v in parts),cost=sum(v["cost"] for v in parts)/len(parts))
        if k in BOTS:
            if not np.allclose(curve,prior["scores"][k]["curve"],atol=1e-7,rtol=0):
                raise ValueError("Phase 83 replay mismatch")
            detail = attribution(logs[k],opens,start)
            if not math.isclose(detail["net"],row["net"]*CAPITAL,abs_tol=1e-7):
                raise ValueError("Portfolio attribution mismatch")
            row["detail"] = detail
        scores[k],curves[k] = row,stress
    lower = lower_bound((end-start)//DAY,comparisons=2*len(CONTROLS)*len(BOTS))
    bounds = {k:{b:lower(curves[k],curves[b]) for b in CONTROLS} for k in BOTS}
    return dict(start=start,end=end,scores=scores,bounds=bounds)


def verdict(panels):
    return {k:all(p["scores"][k]["net"]>p["scores"][b]["net"] and p["bounds"][k][b]>0
                  for p in panels.values() for b in CONTROLS) for k in BOTS}


def run():
    groups = archive81.register()
    ROOT.mkdir(exist_ok=True,parents=True)
    with execution_lock(ROOT/"study"):
        protocol = ROOT/"protocol.json"
        if not protocol.exists():
            atomic(protocol,PLAN)
        if json.loads(protocol.read_text(encoding="utf8"))!=PLAN:
            raise ValueError("Protocol mismatch")
        path = ROOT/"report.json"
        if not path.exists():
            prior = phase83.run()
            source = phase81.source_models(json.loads((phase79.ROOT/"report.json").read_text(encoding="utf8")))
            btc = archive61.load("BTCUSDT")
            panels = {k:panel(k,g,prior["panels"][k],btc,source) for k,g in groups.items()}
            atomic(path,dict(plan=PLAN,groups=groups,panels=panels,passed=verdict(panels)))
        data = json.loads(path.read_text(encoding="utf8"))
        if (data["plan"]!=PLAN or data["groups"]!=groups or set(data["panels"])!=set(groups)
                or data["passed"]!=verdict(data["panels"])):
            raise ValueError("Invalid risk report")
        public = ROOT.parents[1]/"web"/"public"
        public.mkdir(exist_ok=True,parents=True)
        atomic(public/"study84.json",data)
        return data


if __name__=="__main__":
    data = run()
    print(data["passed"])
    for key,p in data["panels"].items():
        for k in BOTS:
            print(key,k,p["scores"][k]["detail"])
