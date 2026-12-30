"""Finite-cash spot portfolio replay on the frozen Phase 105 observation cohort."""
from collections import Counter
from functools import lru_cache
import json
import math

import numpy as np
import pandas as pd

from .meta_history import atomic, execution_lock, now_ms
from .paths107 import ROOT, PLAN
from .plans100 import DAY, M


def correlations(closes,cache=256):
    # Index is the availability time of the last closed UTC day.
    frame=pd.DataFrame(closes)
    frame.index=frame.index.astype("int64")
    @lru_cache(maxsize=cache)
    def at(cut):
        window=frame.reindex(range(cut-PLAN["days"]*DAY,cut+DAY,DAY))
        return window.pct_change(fill_method=None).corr(min_periods=PLAN["days"])
    return at


def correlated_room(symbol,positions,matrix,limit):
    # Missing history is treated as linked. Protect every affected neighbourhood.
    def linked(s,t):
        v=matrix.at[s,t]
        return s==t or not math.isfinite(v) or v>=PLAN["correlation"]
    return min(limit-sum(p["risk"] for s,p in positions.items() if linked(anchor,s))
               for anchor in [symbol,*positions] if linked(anchor,symbol))


def factor(side,scale):
    return (1+side*.0001*scale)*(1+side*.0005*scale)*(1+side*.001*scale)


def simulate(trades,corr,risk,guarded,scale=1,*,trace=None,on_fill=None):
    capital=PLAN["capital"]
    cash=capital
    buy,sell=factor(1,scale),factor(-1,scale)
    positions={}
    stats=Counter()
    first=min(t["start"] for t in trades)
    last=max(t["end"] for t in trades)
    changes=np.zeros((last-first)//M+1)
    min_cash=cash
    max_open=0
    peak_risk=0
    for row in sorted(trades,key=lambda t:(t["start"],t["symbol"])):
        at,s=row["start"],row["symbol"]
        for k,p in list(positions.items()):
            if p["end"]<=at:
                cash+=p["proceeds"]
                del positions[k]
        if s in positions:
            stats["overlap"]+=1
            continue
        def value(p):
            elapsed=(at-p["start"])//M
            mark=p["marks"][elapsed-1] if elapsed else p["entry"]
            return p["units"]*mark*sell
        equity=cash+sum(value(p) for p in positions.values())
        reserved=sum(p["risk"] for p in positions.values())
        loss=row["entry"]*buy-row["stop"]*sell
        if not 0<loss<row["entry"]*buy:
            raise ValueError("Invalid stop")
        budget=equity*risk
        if guarded:
            total=equity*PLAN["total"]-reserved
            cluster=correlated_room(s,positions,corr(at//DAY*DAY),equity*PLAN["cluster"])
            if min(total,cluster)<budget:
                stats["clusterLimit" if cluster<total else "totalLimit"]+=1
            budget=min(budget,total,cluster)
        units=min(max(0,budget)/loss,min(cash,equity*PLAN["allocation"])/(row["entry"]*buy))
        if units*row["entry"]<PLAN["minOrder"]:
            stats["skipped"]+=1
            continue
        debit=units*row["entry"]*buy
        if scale in (1,2):
            net=row["net" if scale==1 else "double"]
        else:
            net=(1+row["gross"])*sell-buy
        pnl=units*row["entry"]*net
        cash=max(0,cash-debit)
        min_cash=min(cash,min_cash)
        stats["taken"]+=1
        stats["wins"]+=int(pnl>0)
        positions[s]=dict(row,units=units,risk=units*loss,proceeds=debit+pnl)
        max_open=max(max_open,len(positions))
        peak_risk=max(peak_risk,(reserved+units*loss)/equity)
        # Mark at each minute close. The exit minute uses actual modeled proceeds.
        path=row["marks"]*units*sell-debit
        if not len(path) or len(path)*M!=row["end"]-at:
            raise ValueError("Incomplete holding path")
        path[-1]=pnl
        if on_fill is not None:
            on_fill(row, units, pnl)
        offset=(at-first)//M+1
        changes[offset:offset+len(path)]+=np.diff(path,prepend=0.)
    nav=capital+changes.cumsum()
    final=cash+sum(p["proceeds"] for p in positions.values())
    if not math.isclose(nav[-1],final,abs_tol=1e-6):
        raise ValueError("Cash reconciliation failed")
    if trace is not None:
        trace(first,nav)
    dd=1-nav/np.maximum.accumulate(nav)
    return dict(risk=risk,guarded=guarded,scale=scale,final=final,profit=final-capital,
                drawdown=float(dd.max()),peakRisk=peak_risk,minCash=min_cash,maxOpen=max_open,
                counts=dict(stats))


def run():
    with execution_lock(ROOT/"portfolio"):
        with np.load(ROOT/"paths.npz",allow_pickle=False) as archive:
            data=json.loads(str(archive["meta"]))
            if data["plan"]!=PLAN:
                raise ValueError("Rebuild paths with server.paths107")
            trades=[dict(t,marks=archive[str(i)]) for i,t in enumerate(data["trades"])]
        corr=correlations(data["daily"])
        rows=[simulate(trades,corr,r,g,scale) for r in PLAN["risks"]
              for g in (False,True) for scale in (1,2)]
        last=max(t["start"] for t in trades)//DAY*DAY
        matrix=corr(last)
        pairs=sorted((dict(a=a,b=b,r=float(matrix.at[a,b])) for a in matrix for b in matrix
                      if a<b and math.isfinite(matrix.at[a,b])),key=lambda p:-p["r"])
        result=dict(at=now_ms(),plan=PLAN,rows=rows,n=len(trades),cut=last,pairs=pairs,
                    losses=[dict(risk=r,drawdowns=[1-(1-r)**i for i in (10,14,20,30)])
                            for r in PLAN["risks"]])
        atomic(ROOT/"report.json",result)
        public=ROOT.parents[1]/"web"/"public"
        public.mkdir(exist_ok=True,parents=True)
        atomic(public/"study107.json",result)
        for row in rows:
            print(row)


if __name__=="__main__":
    run()
