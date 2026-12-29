"""Offline retest of frozen rules. No access to live ledgers or order routes."""
import json
import math
from time import time

import numpy as np
import pandas as pd

from . import archive61, archive88, exposure29, frames75, phase68, regime89
from .edge_history import LIMIT, verify_cutoff
from .entries87 import accepts
from .exits73 import prepare, CAPITAL, DAY, MINUTE, FEE, SLIP
from .exits78 import replay
from .meta_history import atomic, execution_lock
from .phase67 import BTC, ETH
from .replay86 import DURATIONS, profit
from .rules31 import exit_price

ROOT = archive88.ROOT.parent/"phase95"
WINDOWS = ("2024","extra","2025")
RULES = ("29-confirmed","67-rotation","68-adaptive","73-stop5","74-adaptive",
         "75-macro","75-full","78-even","89-stronger")
CONTROLS = ("cash","btc","basket")
PLAN = dict(version=1,windows={k:archive88.DATES[k] for k in WINDOWS},rules=list(RULES),
            controls=list(CONTROLS),capital=CAPITAL,fee=FEE,slippage=SLIP,stress=2,
            rank="Maximum minimum stressed return, then minimum normal return. Controls separate.",
            notes="Previously explored UTC windows. Reset to cash each window. Daily close DD. No promotion.")


def multipliers(scale):
    return (1+FEE*scale)*(1+SLIP*scale),(1-FEE*scale)*(1-SLIP*scale)


def result(curve,cost,buys):
    path = np.asarray(curve,dtype=float)
    if path[0]!=CAPITAL or not np.isfinite(path).all() or min(path)<=0 or cost<0:
        raise ValueError("Invalid equity path")
    return dict(net=float(path[-1]/CAPITAL-1),final=float(path[-1]),cost=float(cost),
                buys=int(buys),dd=float((1-path/np.maximum.accumulate(path)).max()))


def targets(opening,closing,plans,scale):
    """Solve post-cost target weights at opens. Liquidate on the last in-window close."""
    buy,sell = multipliers(scale)
    cash,cost,buys = CAPITAL,0.,0
    qty = np.zeros(len(opening.columns))
    curve = [cash]
    for t,prices,marks in zip(opening.index,opening.to_numpy(),closing.to_numpy(),strict=True):
        if t in plans:
            weights = np.array([plans[t].get(s,0.) for s in opening.columns])
            if (not set(plans[t]).issubset(opening.columns) or min(weights)<0 or
                    weights.sum()>1+1e-12 or not np.isfinite(weights).all()):
                raise ValueError("Invalid weights")
            held = qty*prices
            equity = cash+held.sum()
            after = equity
            for _ in range(20):
                change = after*weights-held
                drag = np.maximum(change,0).sum()*(buy-1)+np.maximum(-change,0).sum()*(1-sell)
                if abs(after-(equity-drag))<1e-9:
                    break
                after = equity-drag
            else:
                raise ArithmeticError("Rebalance did not converge")
            cost += drag
            buys += (change>1e-7).sum()
            qty = after*weights/prices
            cash = after*(1-weights.sum())
        curve.append(cash+qty@marks)
    fee = (qty@closing.to_numpy()[-1])*(1-sell)
    curve[-1] -= fee
    return result(curve,cost+fee,buys)


def schedules(close,dates):
    # Phase 29 acts on Mondays. Phase 67/68 rebalance every 14 days from panel start.
    mondays = dates[(dates//DAY)%7==4]
    votes = exposure29.policy(close[BTC],mondays).confirmed
    pair = phase68.allocations(close[[BTC,ETH]],dates.append(pd.Index([dates[-1]+DAY])))
    return {"29-confirmed":{t:({BTC:1.} if on else {}) for t,on in votes.items()},
            "67-rotation":pair["rotation"],"68-adaptive":pair["adaptive"],
            "cash":{},"btc":{dates[0]:{BTC:1.}},
            "basket":{dates[0]:{s:1/len(close.columns) for s in close.columns}}}


def planner_exit(p,path,at):
    stop = p["stop"]
    one,_,three = p["targets"]
    deadline = at+DURATIONS[p["style"]]
    if p["style"]=="day":
        offset = 7*60*MINUTE
        deadline = min(deadline,((at+offset)//DAY+1)*DAY-offset)
    for i,(o,h,l,c) in enumerate(path):
        sale = exit_price(dict(stop=stop,target=three),o,h,l,c,at+(i+1)*MINUTE,deadline)
        if sale:
            return i,float(sale[0]),sale[1]
        if h>=one:
            stop = max(stop,h-p["trail"])
    return len(path)-1,float(path[-1,3]),"boundary"


def planner_slots(frames,key,start,end,*,panels=None):
    slots = []
    for symbol in archive61.SYMBOLS:
        panel = archive88.read(symbol,key) if panels is None else panels[symbol]
        if (panel["start"],panel["end"])!=(start,end):
            raise ValueError("Mismatched plan dates")
        frame = frames[symbol]
        prices = frame.loc[start:end-1,["open","high","low","close"]].to_numpy()
        for item in panel["entries"]:
            p,t = item["plan"],item["at"]
            if not start<=p["created"]<t<min(end,p["expires"]) or t%MINUTE:
                raise ValueError("Invalid archived entry")
            if regime89.factors(frame,frames[BTC],symbol,p)["relative"]!="stronger":
                continue
            path = prices[(t-start)//MINUTE:]
            buy = path[0,0]
            if not accepts("cost",p,None,buy,None):
                raise ValueError("Entry gate mismatch")
            i,price,why = planner_exit(p,path,t)
            # Check archived outcomes only after replay, never use them to decide a trade.
            if why=="boundary":
                if item["status"]!="pending":
                    raise ValueError("Unexpected boundary")
            elif item["status"]!="closed" or not math.isclose(
                    profit(p,buy,price,1.),item["result"]["net"],abs_tol=1e-7):
                raise ValueError("Exit mismatch")
            slots.append((t,symbol,path[:i+1],price,p["units"],why))
    return sorted(slots,key=lambda v:v[:2])


def planner_book(slots,start,end,scale):
    buy,sell = multipliers(scale)
    changes = np.zeros((end-start)//MINUTE)
    active = {}
    cash,cost,buys,skipped = CAPITAL,0.,0,0
    for t,s,path,exit_price_raw,units,_ in slots:
        for name,(release,proceeds) in list(active.items()):
            if release<=t:
                cash += proceeds
                del active[name]
        budget = path[0,0]*units*buy
        if s in active or cash<budget:
            skipped += 1
            continue
        cash -= budget
        buys += 1
        proceeds = units*exit_price_raw*sell
        cost += units*(path[0,0]*(buy-1)+exit_price_raw*(1-sell))
        active[s] = (t+len(path)*MINUTE,proceeds)
        j = (t-start)//MINUTE
        changes[j:j+len(path)] += np.diff(np.r_[budget,path[:-1,3]*units,proceeds])
    curve = np.r_[CAPITAL,CAPITAL+changes.cumsum()[1439::1440]]
    if not math.isclose(curve[-1],cash+sum(x[1] for x in active.values()),abs_tol=1e-7):
        raise ArithmeticError("Unbalanced planner book")
    return dict(**result(curve,cost,buys),skipped=skipped)


def window(frames,close,key):
    start,end = [int(pd.Timestamp(d,tz="UTC").timestamp()*1000) for d in PLAN["windows"][key]]
    if end>LIMIT or start>=end:
        raise ValueError("Invalid period")
    dates = pd.RangeIndex(start,end,DAY)
    opening = pd.DataFrame({s:x.open.loc[dates] for s,x in frames.items()})
    closing = close.loc[dates]
    plans = schedules(close,dates)
    trades = prepare(frames,start,end)
    info = {(t,s):frames75.context(frames[s],frames[BTC],close[BTC],t) for t,s,_,_ in trades}
    if any(frames75.reason(x)=="missing" for x in info.values()):
        raise ValueError("Missing swing context")
    original = {k:frames75.policy(x,"original") for k,x in info.items()}
    policies = {"73-stop5":{k:(.25,"stop5") for k in info},"74-adaptive":original,"78-even":original}
    for stage in ("macro","full"):
        policies["75-"+stage] = {k:frames75.policy(x,stage) for k,x in info.items()}
    slots = planner_slots(frames,key,start,end)

    def play(scale):
        scores = {k:targets(opening,closing,v,scale) for k,v in plans.items()}
        for k,v in policies.items():
            run = replay(trades,v,start,end,"even" if k=="78-even" else "original",scale)
            scores[k] = result(run["curve"],run["cost"],len(run["log"]))
        scores["89-stronger"] = planner_book(slots,start,end,scale)
        return scores
    scores,stress = play(1),play(PLAN["stress"])
    for name,x in scores.items():
        x["stress"] = stress[name]["net"]
    return dict(start=start,end=end,scores=scores,slots=len(slots),
                boundary=sum(s[-1]=="boundary" for s in slots))


def ranking(panels):
    rows = []
    for k in RULES:
        vals = [panels[w]["scores"][k] for w in WINDOWS]
        rows.append(dict(name=k,positive=sum(x["net"]>0 for x in vals),
                         beats=sum(x["net"]>panels[w]["scores"]["btc"]["net"]
                                   for w,x in zip(WINDOWS,vals,strict=True)),
                         worst=min(x["net"] for x in vals),stress=min(x["stress"] for x in vals),
                         dd=max(x["dd"] for x in vals),buys=sum(x["buys"] for x in vals),
                         complete=all(x["buys"]>0 for x in vals)))
    return sorted(rows,key=lambda x:(not x["complete"],-x["stress"],-x["worst"],x["name"]))


def run():
    verify_cutoff()
    frames = {s:archive61.load(s) for s in archive61.SYMBOLS}
    first = int(archive61.MONTHS[0].timestamp()*1000)
    if any(not x.index.equals(pd.RangeIndex(first,LIMIT,MINUTE)) for x in frames.values()):
        raise ValueError("Incomplete archive")
    close = pd.DataFrame({s:x.close.groupby(x.index//DAY*DAY).last() for s,x in frames.items()})
    close = pd.concat([frames75.btc_history(frames[BTC]).loc[first-230*DAY:first-1].to_frame(BTC),close])
    panels = {}
    for key in WINDOWS:
        print("Replay",key,flush=True)
        panels[key] = window(frames,close,key)
    return dict(at=int(time()*1000),plan=PLAN,panels=panels,ranking=ranking(panels))


if __name__=="__main__":
    ROOT.mkdir(exist_ok=True,parents=True)
    with execution_lock(ROOT/"comparison"):
        protocol = ROOT/"protocol.json"
        if not protocol.exists():
            atomic(protocol,PLAN)
        if json.loads(protocol.read_text(encoding="utf8"))!=PLAN:
            raise ValueError("Protocol mismatch")
        report = run()
        atomic(ROOT/"report.json",report)
        for folder in ("public","dist"):
            path = ROOT.parents[1]/"web"/folder
            if path.is_dir():
                atomic(path/"study95.json",report)
        for row in report["ranking"]:
            print(row["name"],row["positive"],round(row["stress"]*100,2),row["buys"])
