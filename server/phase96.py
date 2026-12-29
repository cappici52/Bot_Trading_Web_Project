"""Frozen regime routing on the Phase 95 historical inputs. No live actions."""
from dataclasses import dataclass
import json
import math
from time import time

import numpy as np
import pandas as pd

from . import phase95 as prior
from .exits73 import CAPITAL, DAY, HOUR, MINUTE, exit_fill, prepare
from .frames75 import context, policy, reason
from .phase74 import regime
from .meta_history import atomic, execution_lock

ROOT = prior.ROOT.parent/"phase96"
BASE = "75-full"
SWING = "73-stop5"
RELATIVE = "89-stronger"
MODEL = "router"
ROUTES = {"strong":SWING, "up":BASE, "range":RELATIVE, "down":None, "volatile":None}
PLAN = dict(version=1,prior=prior.PLAN,routes=ROUTES,baseline=BASE,
            clock="Last complete UTC hour at least one minute before entry. BTC 24-hour change. "
                  "Hourly SD >=1% takes priority. Strong >=3%, up >=1%, down <=-1%.",
            accounting="One cash book, one position per symbol. Retain the original exits. "
                       "Use the pre-order equity for simultaneous entries, symbol order.",
            evidence="Paired daily log return differences, window-stratified circular blocks, "
                     "14 days, 5000 draws, 95% interval. No promotion or live changes.")


@dataclass(frozen=True)
class Signal:
    at: int
    symbol: str
    state: str
    rule: str
    path: np.ndarray
    sale: float
    size: float
    scheduled: bool = False


def state_at(btc,at):
    cut = (at-MINUTE)//HOUR*HOUR
    state = regime(btc,cut+MINUTE)["state"]
    if state not in ROUTES:
        raise ValueError("Missing pre-entry BTC context")
    return state


def signals(frames,close,key,start,end,*,panels=None):
    btc = frames[prior.BTC]
    rows = []
    for at,s,path,atr in prepare(frames,start,end):
        info = context(frames[s],btc,close,at)
        if reason(info)=="missing":
            raise ValueError("Missing swing inputs")
        state = state_at(btc,at)
        if state!=info["state"]:
            raise ValueError("Swing clock mismatch")
        for name,(weight,rule) in ((SWING,(.25,"stop5")),(BASE,policy(info,"full"))):
            if weight:
                i,price,why = exit_fill(path,rule,atr)
                rows.append(Signal(at,s,state,name,path[:i+1],price,weight,why=="time"))
    for at,s,path,price,units,_ in prior.planner_slots(frames,key,start,end,panels=panels):
        rows.append(Signal(at,s,state_at(btc,at),RELATIVE,path,price,units))
    return sorted(rows,key=lambda r:(r.at,r.symbol,r.rule))


def book(rows,start,end,scale,method):
    buy,sell = prior.multipliers(scale)
    cash,cost = CAPITAL,0.
    active = {}
    blocked = {"overlap":0,"cash":0}
    changes = np.zeros((end-start)//MINUTE)
    attribution = {k:dict(signals=0,count=0,wins=0,pnl=0.,cost=0.) for k in ROUTES}
    previous = None
    for r in rows:
        if method==MODEL:
            if ROUTES[r.state]!=r.rule:
                continue
        elif method!=r.rule:
            continue
        a = attribution[r.state]
        a["signals"] += 1
        t = r.at
        if t!=previous:
            for s,(release,_,_,_,credit) in list(active.items()):
                if release<=t:
                    cash += credit
                    del active[s]
            equity = cash+sum(qty*path[(t-opened)//MINUTE,0]
                              for _,opened,qty,path,_ in active.values())
            previous = t
        if r.symbol in active:
            blocked["overlap"] += 1
            continue
        price = r.path[0,0]
        budget = r.size*price*buy if r.rule==RELATIVE else r.size*equity
        if not 0<budget or not math.isfinite(budget):
            raise ValueError("Invalid position")
        if budget>cash:
            blocked["cash"] += 1
            continue
        qty = budget/(price*buy)
        cash -= budget
        credit = qty*r.sale*sell
        drag = qty*(price*(buy-1)+r.sale*(1-sell))
        cost += drag
        # Only a pre-scheduled open can fund another order at that same open.
        release = t+(len(r.path)-int(r.scheduled))*MINUTE
        active[r.symbol] = (release,t,qty,r.path,credit)
        j = (t-start)//MINUTE
        changes[j:j+len(r.path)] += np.diff(np.r_[budget,r.path[:-1,3]*qty,credit])
        a["count"] += 1
        a["wins"] += int(credit>budget)
        a["pnl"] += float(credit-budget)
        a["cost"] += float(drag)
    curve = np.r_[CAPITAL,CAPITAL+changes.cumsum()[1439::1440]]
    for total in (cash+sum(v[-1] for v in active.values()),CAPITAL+sum(x["pnl"] for x in attribution.values())):
        if not math.isclose(curve[-1],total,abs_tol=1e-7):
            raise ArithmeticError("Unbalanced ledger")
    score = prior.result(curve,cost,sum(x["count"] for x in attribution.values()))
    return dict(**score,blocked=blocked,states=attribution),curve


def interval(pairs):
    rng = np.random.default_rng(96)
    draws = np.zeros(5000)
    days = 0
    for router,baseline in pairs:
        diff = np.diff(np.log(router))-np.diff(np.log(baseline))
        n = len(diff)
        days += n
        # Do not form blocks across portfolio resets.
        starts = rng.integers(n,size=(len(draws),(n+13)//14))
        idx = (starts[:,:,None]+np.arange(14))%n
        draws += diff[idx.reshape(len(draws),-1)[:,:n]].sum(1)
    return np.quantile(draws/days*10000,[.025,.975]).tolist()


def compare(frames,close,key,panel):
    start,end = [int(pd.Timestamp(d,tz="UTC").timestamp()*1000) for d in PLAN["prior"]["windows"][key]]
    if (start,end)!=(panel["start"],panel["end"]) or end>prior.LIMIT:
        raise ValueError("Window mismatch")
    rows = signals(frames,close,key,start,end)
    scores,curves = {},{}
    for name in (BASE,SWING,RELATIVE,MODEL):
        x,normal = book(rows,start,end,1,name)
        y,stress = book(rows,start,end,prior.PLAN["stress"],name)
        if name!=MODEL:
            ref = panel["scores"][name]
            for metric,value in {**{k:x[k] for k in ("net","cost","dd","buys")},"stress":y["net"]}.items():
                if not math.isclose(value,ref[metric],abs_tol=1e-7):
                    raise ValueError(f"Phase 95 mismatch {name} {key} {metric}")
        scores[name] = dict(**x,stress=y["net"],stressDD=y["dd"],stressStates=y["states"])
        curves[name] = (normal,stress)
    a,b = scores[MODEL],scores[BASE]
    return dict(start=start,end=end,scores=scores,edge=a["net"]-b["net"],
                stressEdge=a["stress"]-b["stress"],ddChange=a["dd"]-b["dd"]),list(zip(curves[MODEL],curves[BASE]))


def run():
    prior.verify_cutoff()
    source = json.loads((prior.ROOT/"report.json").read_text(encoding="utf8"))
    if source["plan"]!=prior.PLAN:
        raise ValueError("Rebuild Phase 95 before comparing")
    frames = {s:prior.archive61.load(s) for s in prior.archive61.SYMBOLS}
    first = int(prior.archive61.MONTHS[0].timestamp()*1000)
    if any(not x.index.equals(pd.RangeIndex(first,prior.LIMIT,MINUTE)) for x in frames.values()):
        raise ValueError("Incomplete minute archive")
    close = prior.frames75.btc_history(frames[prior.BTC])
    panels,pairs = {},[]
    for key in prior.WINDOWS:
        print("Replay",key,flush=True)
        panels[key],curves = compare(frames,close,key,source["panels"][key])
        pairs.append(curves)
    return dict(plan=PLAN,at=int(time()*1000),panels=panels,sourceAt=source["at"],
                normalCI=interval([x[0] for x in pairs]),stressCI=interval([x[1] for x in pairs]))


if __name__=="__main__":
    ROOT.mkdir(exist_ok=True,parents=True)
    with execution_lock(ROOT/"routing"):
        path = ROOT/"protocol.json"
        if not path.exists():
            atomic(path,PLAN)
        if json.loads(path.read_text(encoding="utf8"))!=PLAN:
            raise ValueError("Phase 96 protocol mismatch")
        report = run()
        atomic(ROOT/"report.json",report)
        for folder in ("public","dist"):
            path = ROOT.parents[1]/"web"/folder
            if path.is_dir():
                atomic(path/"study96.json",report)
        for key,p in report["panels"].items():
            s = p["scores"][MODEL]
            print(key,s["net"],s["stress"],s["dd"],s["buys"],s["blocked"])
        print(report["normalCI"],report["stressCI"])
