"""One frozen selection and one chronological confirmation per rule and horizon."""
import hashlib
import json
from contextlib import closing
from itertools import product

import numpy as np
import pandas as pd

from .edge_history import ROOT, LIMIT, frames, verify_cutoff
from .edge_regime import filtered, PARENT
from .edge_replay import replay, POLICIES
from .edge_rules import RULES, PERIODS
from .engine import now_ms
from .horizons import STYLES, SYMBOLS, DAY
from .meta_history import atomic
from .runtime import execution_lock
from .strategy_forward import open_readonly

TRIALS = len(PARENT)*len(RULES)*len(PERIODS)*len(POLICIES)


def simulate(markets,tables,c,lo,hi,noon=False):
    trades = [replay(b,tables[s],STYLES[c["role"]],c["rule"],c["policy"],lo,hi,noon).assign(symbol=s)
              for s,b in markets.items()]
    return pd.concat([t for t in trades if len(t)] or trades[:1],ignore_index=True).sort_values("exit")


def bootstrap(days, counts, returns):
    # Resample all symbols together. Circular week blocks preserve short clusters.
    rng = np.random.default_rng(1806)
    n = len(days)
    starts = rng.integers(n,size=(10000,(n+6)//7))
    def sums(x):
        prefix = np.r_[0.,np.cumsum(np.resize(x,n+7))]
        result = (prefix[starts+7]-prefix[starts]).sum(axis=1)
        if n%7:
            end = starts[:,-1]
            result -= prefix[end+7]-prefix[end+n%7]
        return result
    pnl = np.expm1(sums(np.log1p(days)))
    mean = sums(returns)/np.maximum(1,sums(counts))
    return dict(loss=float(np.mean(pnl<=0)),p5=float(np.quantile(pnl,.05)),
                low=float(np.quantile(mean,.025)),high=float(np.quantile(mean,.975)),
                adjusted=float(np.quantile(mean,.05/TRIALS)))


def metrics(t,lo,hi,detail=False):
    n = (hi-lo+DAY-1)//DAY
    daily = np.zeros(n)
    profit = loss = stress = dd = 0.
    for _,g in t.groupby("symbol"):
        # Equal independent sleeves. Sum of sleeve drawdowns bounds aggregate drawdown.
        size = 3*g["size"].to_numpy(float)
        wealth = np.cumprod(1+size*g.net.to_numpy(float))
        before = np.r_[1.,wealth[:-1]]
        worst = before*(1+size*g.adverse.to_numpy(float))
        dd += float((1-worst/np.maximum.accumulate(before)).max())
        delta = (wealth-before)/3
        profit += float(delta[delta>0].sum())
        loss -= float(delta[delta<0].sum())
        stress += float(np.prod(1+size*g.stress.to_numpy(float))-1)/3
        np.add.at(daily,(g.exit.to_numpy(int)-lo)//DAY,delta)
    equity = 1+np.r_[0.,daily.cumsum()]
    days = np.diff(equity)/equity[:-1]
    result = dict(n=len(t),net=profit-loss,stress=stress,dd=min(1.,dd),
                  pf=profit/loss if loss else None,win=float((t.net>0).mean()) if len(t) else None,
                  mean=float(t.net.mean()) if len(t) else None,
                  sharpe=float(days.mean()/days.std()*np.sqrt(365)) if days.std() else None)
    if detail and len(t):
        exits = (t.exit.to_numpy(int)-lo)//DAY
        result["mc"] = bootstrap(days,np.bincount(exits,minlength=n),
                                 np.bincount(exits,t.net.to_numpy(float),minlength=n))
        for key,values in [("asset",t.symbol),("state",t.state),("hour",(t["at"]//3600000+7)%24),("exit",t.reason)]:
            result[key] = {str(k):dict(n=len(g),mean=float(g.net.mean())) for k,g in t.groupby(values)}
    return result


def blockers(c,m):
    mc = m.get("mc",{})
    checks = dict(validation=c["valid"],sample=m["n"]>=100,pf=(m["pf"] or 0)>1.3,
                  sharpe=(m["sharpe"] or 0)>1,drawdown=m["dd"]<.10,
                  expectancy=(m["mean"] or 0)>0 and m["net"]>0,cost=m["stress"]>0,
                  interval=mc.get("low",0)>0,multiple=mc.get("adjusted",0)>0)
    return [k for k,v in checks.items() if not v]


def select(db):
    trials,chosen = [],[]
    for role,parent in PARENT.items():
        markets,higher = frames(db,role),frames(db,parent)
        start = max(int(b.index[0]) for b in markets.values())
        edges = [start+(LIMIT-start)*i//4 for i in range(4)]
        markets,higher = [{s:b[b.index<edges[-1]] for s,b in group.items()} for group in (markets,higher)]
        for period in PERIODS:
            tables = filtered(markets,higher,role,period)
            for rule,policy in product(RULES,POLICIES):
                c = dict(role=role,rule=rule,period=period,policy=policy,cut=edges[-1])
                folds = [metrics(simulate(markets,tables,c,a,b),a,b) for a,b in zip(edges,edges[1:])]
                score = sum(f["stress"] for f in folds)
                count = sum(f["n"] for f in folds)
                valid = count>=30 and score>0 and sum(f["stress"]>0 for f in folds)>=2
                trials.append(dict(**c,folds=folds,valid=valid,score=score,count=count))
            print("development",role,period,flush=True)
        for rule in RULES:
            group = [c for c in trials if c["role"]==role and c["rule"]==rule]
            chosen.append(max(group,key=lambda c:(c["valid"],c["count"]>=30,c["score"])))
    return dict(at=now_ms(),trials=trials,chosen=chosen)


def confirm(db,selection):
    rows = []
    for role,parent in PARENT.items():
        markets,higher = frames(db,role),frames(db,parent)
        for period in PERIODS:
            tables = filtered(markets,higher,role,period)
            for c in selection["chosen"]:
                if (c["role"],c["period"])!=(role,period):
                    continue
                lo = c["cut"]
                runs = [metrics(simulate(markets,tables,c,lo,LIMIT,noon),lo,LIMIT,not noon)
                        for noon in (False,True)]
                rows.append(dict(**c,test=runs[0],noon=runs[1],blocked=blockers(c,runs[0])))
        print("confirmation",role,flush=True)
    return dict(at=now_ms(),end=LIMIT,trials=len(selection["trials"]),rows=rows)


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def study(root=ROOT):
    verify_cutoff()
    plan,report = root/"selection.json",root/"results.json"
    with execution_lock(root/"study"),closing(open_readonly(root/"history.sqlite3")) as db:
        if report.exists() or (root/"sealed.json").exists():
            raise ValueError("Phase 18 confirmation already opened")
        if not plan.exists():
            atomic(plan,select(db))
        seal = dict(at=now_ms(),selection=digest(plan),archive=digest(root/"archive.json"))
        atomic(root/"sealed.json",seal)
        results = confirm(db,json.loads(plan.read_text()))
        atomic(report,dict(**results,seal=seal))
        print("passed",sum(not r["blocked"] for r in results["rows"]))


if __name__=="__main__":
    study()
