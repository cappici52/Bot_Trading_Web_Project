"""Exploratory paired daily breakout diagnostics, never an execution source."""
from collections import defaultdict
from concurrent.futures import ProcessPoolExecutor
import json

import pandas as pd

from .archive102 import TICKS, location
from .backtest100 import candles, run_frame
from .edge_history import verify_cutoff
from .meta_history import atomic, execution_lock, now_ms
from .phase101 import START, segments, load, regimes
from .phase103 import ROOT as PRIOR, RULE, decide, summarize, WINDOW
from .plans100 import M, DAY, advance, outcome, levels, metrics

ROOT=PRIOR.parent/"phase104"
FACTORS=("volume","buy","wick","btc","decay")
PLAN=dict(version=1,baseline=RULE,retest="same day, reclaim on later closed 5m",exits=[1,2,"trail24"])
LENGTH=4320


def retest(a,index,level,risk):
    # A failed break invalidates the setup. No entry at the confirming close.
    for j in range(index,(index//1440+1)*1440-5,5):
        bar=a[j:j+5]
        low=bar[:,2].min()
        if low<=level-risk:
            return None
        if low<=level<bar[-1,3] and bar[-1,3]>bar[0,0]:
            return j+5 if abs(a[j+5,0]*1.0001-level)<=risk*.5 else None
    return None


def simulate(a,index,level,risk,begin,market,target=None,horizon=LENGTH):
    price=float(a[index,0])
    p=dict(side=1,level=level,risk=risk,stop=level-risk,hit=0,entered=begin+index*M,
           fill=price,spread=price*.0002,market=market)
    for i in range(index,index+horizon):
        o,h,l,c=a[i]
        last=i+1==index+horizon
        if target:
            why="sl" if l<=p["stop"] else "target" if h>=level+target*risk else "time" if last else None
        else:
            why=advance(p,h,l,c,last)
        if why:
            value=(min(o,p["stop"]) if why in ("sl","trail") else
                   level+(target or 3)*risk if why in ("target","tp3") else c)
            return outcome(p,float(value),float(value)*.0002,begin+(i+1)*M,why)


def replay(symbol,*,paired=False,portfolio=False):
    frame=load(symbol,location)
    days=frame.groupby(frame.index//DAY*DAY).agg(dict(high="max",low="min",close="last",volume="sum",buy="sum"))
    groups=defaultdict(list)
    prior=[]
    tick=TICKS[symbol]
    for begin,end in segments(frame):
        if end<=START or end-begin<61*DAY:
            continue
        first=max(0,(START-begin)//M)
        a=frame.loc[begin:end-1,["open","high","low","close"]].to_numpy(dtype=float)
        market=_btc.reindex(pd.RangeIndex(begin,end,60*M),fill_value="missing").to_numpy()
        _,rows=run_frame(a,market,first,"1d",tick,start=begin+first*M,kinds=["BREAKOUT"],raw=True)
        daily=candles(a,1440)
        for row in rows["BREAKOUT"]:
            cut=row["start"]//DAY*DAY
            closed=[r["net"] for r in prior if r["end"]<=cut]
            prior.append(row)
            if len(closed)<WINDOW:
                continue
            d=days.loc[cut-DAY]
            decision=decide(row["market"],days.loc[cut-21*DAY:cut-DAY,"volume"].tolist(),
                            d.buy,d.high,d.low,d.close,closed)
            groups["base"].append(row)
            reasons=set(decision["reasons"])
            if not reasons:
                groups["all"].append(row)
            for key in FACTORS:
                if key not in reasons and "missing" not in reasons:
                    groups[key].append(row)
                if not reasons-{key}:
                    groups["omit_"+key].append(row)
            index=(row["start"]-begin)//M
            day=index//1440
            # Require equal full follow-up even for early exits.
            if index+LENGTH>len(a):
                continue
            _,h,l,c=daily[day-60:day].T
            _,_,level,risk=next(x for x in levels("1d",tick,*metrics(h,l,c)) if x[0]=="BREAKOUT")
            groups["exitBase"].append(row)
            for k in (1,2):
                groups[f"fixed{k}"].append(simulate(a,index,level,risk,begin,row["market"],k))
            groups["trail24"].append(simulate(a,index,level,risk,begin,row["market"],horizon=1440))
            if (day+1)*1440+LENGTH>len(a):
                continue
            groups["opportunity"].append(row)
            later=retest(a,index,level,risk)
            if paired:
                groups["pairs"].append((groups["fixed2"][-1],
                    simulate(a,later,level,risk,begin,row["market"],2) if later is not None else None))
            if portfolio and paired and later is not None and row["market"] in RULE["markets"]:
                trade=groups["pairs"][-1][1]
                stop=(level-risk)
                marks=a[later:(trade["end"]-begin)//M,3].copy()
                groups["paths"].append(dict(trade,symbol=symbol,entry=float(a[later,0]),stop=stop,marks=marks))
            if later is not None:
                groups["matched"].append(row)
                groups["retest"].append(simulate(a,later,level,risk,begin,row["market"]))
    if portfolio:
        daily_close=frame.close.loc[frame.index%DAY==DAY-M]
        daily_close.index=daily_close.index+M
        return symbol,groups["paths"],daily_close
    return symbol,dict(groups)


def report(groups):
    base=groups["base"]
    wins=sum(r["net"]>0 for r in base)
    return dict(scores={k:summarize(v) for k,v in groups.items()},
                profiles={k:dict(winners=sum(r["net"]>0 for r in groups.get(k,[])),wins=wins,
                                 others=sum(r["net"]<=0 for r in groups.get(k,[])),losses=len(base)-wins)
                          for k in FACTORS})


def init(market):
    global _btc
    _btc=market


def run():
    verify_cutoff()
    ROOT.mkdir(exist_ok=True,parents=True)
    with execution_lock(ROOT/"research"):
        path=ROOT/"protocol.json"
        if not path.exists():
            atomic(path,PLAN)
        if json.loads(path.read_text())!=PLAN:
            raise ValueError("Phase 104 rule changed")
        market=regimes(load("BTCUSDT"))
        results={}
        pooled=defaultdict(list)
        with ProcessPoolExecutor(2,initializer=init,initargs=(market,)) as pool:
            for s,groups in pool.map(replay,TICKS):
                results[s]=report(groups)
                for key,rows in groups.items():
                    pooled[key].extend(rows)
                print(s,len(groups["base"]),flush=True)
        results["ALL"]=report(pooled)
        atomic(ROOT/"report.json",dict(plan=PLAN,symbols=results,at=now_ms()))


if __name__=="__main__":
    run()
