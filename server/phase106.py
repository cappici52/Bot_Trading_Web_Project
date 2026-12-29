"""Read-only diagnostics for the fixed Phase 105 Retest + BTC arm."""
from collections import defaultdict
from concurrent.futures import ProcessPoolExecutor
from datetime import datetime, timezone
import json
import math

from . import phase104, phase105
from .archive102 import TICKS
from .edge_history import verify_cutoff
from .meta_history import atomic, execution_lock, now_ms
from .phase101 import load, regimes

ROOT=phase105.ROOT.parent/"phase106"
PLAN=dict(version=1,source=phase105.PLAN,arm="btc",order=["end","symbol","start"])


def mean(values):
    return math.fsum(values)/len(values) if values else None


def risk(rows):
    ordered=sorted(rows,key=lambda r:(r["end"],r["symbol"],r["start"]))
    values=[r["net"] for r in ordered]
    streak=longest=0
    for x in values:
        streak=streak+1 if x<0 else 0
        longest=max(longest,streak)
    ranked=sorted(values,reverse=True)
    return dict(n=len(rows),net=mean(values),longest=longest,
                without={str(k):mean(ranked[k:]) for k in (1,5,10,20)},
                removeToZero=next((i for i in range(len(ranked)+1)
                                   if math.fsum(ranked[i:])<=0),len(ranked)))


def period(rows):
    markets=defaultdict(list)
    for r in rows:
        markets[r["market"]].append(r["net"])
    return dict(n=len(rows),net=mean([r["net"] for r in rows]),
                gross=mean([r["gross"] for r in rows]),wins=sum(r["net"]>0 for r in rows),
                contribution={m:math.fsum(markets[m])/len(rows) for m in PLAN["source"]["markets"]})


def diagnose(rows):
    years=defaultdict(list)
    coins=defaultdict(list)
    for r in rows:
        dt=datetime.fromtimestamp(r["start"]/1000,timezone.utc)
        years[str(dt.year)].append(r)
        if dt.month<=7:
            years[f"{dt.year} H7"].append(r)
        coins[r["symbol"]].append(r)
    return dict(overall=risk(rows),years={k:period(v) for k,v in sorted(years.items())},
                coins={k:dict(risk(v),contribution=math.fsum(r["net"] for r in v)/len(rows))
                       for k,v in sorted(coins.items(),key=lambda item:-sum(r["net"] for r in item[1]))})


def run():
    verify_cutoff()
    ROOT.mkdir(exist_ok=True,parents=True)
    with execution_lock(ROOT/"research"):
        prior=json.loads((phase105.ROOT/"report.json").read_text())
        if prior["plan"]!=PLAN["source"]:
            raise ValueError("Unexpected Phase 105 protocol")
        market=regimes(load("BTCUSDT"))
        rows=[]
        with ProcessPoolExecutor(2,initializer=phase104.init,initargs=(market,)) as pool:
            for symbol,pairs in pool.map(phase105.replay,TICKS):
                selected=[dict(later,symbol=symbol) for base,later in pairs
                          if later is not None and base["market"] in PLAN["source"]["markets"]]
                ref=prior["symbols"][symbol]["btc"]
                if any(ref[k]!=v for k,v in phase105.score(selected).items()):
                    raise ValueError("Replay differs from Phase 105: "+symbol)
                rows.extend(selected)
                print(symbol,len(selected),flush=True)
        atomic(ROOT/"report.json",dict(plan=PLAN,at=now_ms(),audit=diagnose(rows)))


def report():
    try:
        data=json.loads((ROOT/"report.json").read_text())
        if data["plan"]==PLAN:
            return data["audit"]
    except (OSError,KeyError,TypeError,ValueError):
        return None


if __name__=="__main__":
    run()
