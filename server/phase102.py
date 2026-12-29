"""Extended Phase 101 replay, with BNB attribution on the unchanged date split."""
from collections import defaultdict
from concurrent.futures import ProcessPoolExecutor
import json
import math

import numpy as np

from . import archive101
from .archive102 import ROOT, PLAN, TICKS, location, register
from .meta_history import atomic, execution_lock, now_ms
from .phase101 import analyze, load, regimes, SPLIT
from .plans100 import DAY

BREAKOUT="1d/BREAKOUT"


def average(values):
    return sum(values)/len(values) if values else None


def section(rows):
    net=[r["net"] for r in rows]
    gains=[v for v in net if v>0]
    losses=[v for v in net if v<=0]
    return dict(n=len(rows),wins=len(gains),net=average(net),winner=average(gains),
                loser=average(losses),gross=average([r["gross"] for r in rows]),
                cost=average([r["gross"]-r["net"] for r in rows]),
                tp=[sum(r["hit"]>=i for r in rows) for i in (1,2,3)],
                withoutBest=average(sorted(net)[:-1]),median=float(np.median(net)) if net else None)


def attribution(old,new,field):
    result=[]
    for name in sorted({r[field] for r in old+new}):
        parts=[]
        for sample in (old,new):
            rows=[r["net"] for r in sample if r[field]==name]
            parts.append(dict(n=len(rows),mean=average(rows),contribution=sum(rows)/len(sample)))
        result.append(dict(name=name,earlier=parts[0],recent=parts[1],
                           delta=parts[1]["contribution"]-parts[0]["contribution"]))
    return sorted(result,key=lambda x:x["delta"])


def explain(rows):
    old=[r for r in rows if r["end"]<=SPLIT]
    new=[r for r in rows if r["start"]>=SPLIT]
    if not old or not new:
        raise ValueError("Both BNB periods are required")
    rng=np.random.default_rng(102)
    def bootstrap(sample):
        groups=defaultdict(list)
        for row in sample:
            groups[row["start"]//(7*DAY)].append(row["net"])
        totals,sizes=np.array([(sum(v),len(v)) for v in groups.values()]).T
        selected=rng.integers(len(groups),size=(50000,len(groups)))
        return totals[selected].sum(axis=1)/sizes[selected].sum(axis=1)
    ci=np.quantile(bootstrap(new)-bootstrap(old),[.025,.975]).tolist()
    return dict(earlier=section(old),recent=section(new),crossing=len(rows)-len(old)-len(new),
                ci=ci,exits=attribution(old,new,"reason"),regimes=attribution(old,new,"market"))


def replay(symbol):
    retained={} if symbol=="BNBUSDT" else None
    data=load(symbol,location)
    result=analyze(data,_market,TICKS[symbol],plan=PLAN,retain=retained)
    if retained is not None:
        result["diagnostic"]=explain(retained[BREAKOUT])
        prior=archive101.ROOT/"report.json"
        if prior.exists():
            old=json.loads(prior.read_text())["symbols"][symbol]["rows"][BREAKOUT]
            current=result["rows"][BREAKOUT]
            for key in ("earlier","recent"):
                if old[key]["n"]!=current[key]["n"] or not math.isclose(old[key]["mean"],current[key]["mean"]):
                    raise ValueError("BNB replay differs from Phase 101")
    atomic(ROOT/(symbol+".json"),dict(plan=PLAN,result=result))
    return symbol


def init(market):
    global _market
    _market=market


def run():
    register()
    with execution_lock(ROOT/"research"):
        market=regimes(load("BTCUSDT"))
        ready=[s for s in TICKS if all(location(s,m).exists() for m in archive101.MONTHS)]
        missing=[]
        for s in ready:
            path=ROOT/(s+".json")
            if not path.exists() or json.loads(path.read_text())["plan"]!=PLAN:
                missing.append(s)
        with ProcessPoolExecutor(2,initializer=init,initargs=(market,)) as pool:
            for s in pool.map(replay,sorted(missing,key=lambda s:s!="BNBUSDT")):
                print(s,flush=True)
        if len(ready)!=len(TICKS):
            print("Archive incomplete. Re-run after download. No combined report published.")
            return
        results={s:json.loads((ROOT/(s+".json")).read_text())["result"] for s in ready}
        atomic(ROOT/"report.json",dict(plan=PLAN,at=now_ms(),symbols=results))


if __name__=="__main__":
    run()
