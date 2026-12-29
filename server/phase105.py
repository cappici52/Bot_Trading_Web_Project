"""Three pre-specified 2R variants, exploratory analysis on the Phase 104 cohort."""
from concurrent.futures import ProcessPoolExecutor
from datetime import datetime, timezone
import json

from . import phase104
from .archive102 import TICKS
from .edge_history import verify_cutoff
from .meta_history import atomic, execution_lock, now_ms
from .phase101 import load, regimes
from .phase103 import RULE, summarize
from .plans100 import interval

ROOT=phase104.ROOT.parent/"phase105"
KINDS=("break","retest","btc")
PLAN=dict(version=1,parent=phase104.PLAN,kinds=list(KINDS),markets=RULE["markets"],
          costs=[1,1.5,2],family=5,blocks="7-day UTC",target=2)


def score(rows):
    return dict(summarize(rows),stress=sum(r["stress"] for r in rows)/len(rows) if rows else None,
                gross=sum(r["gross"] for r in rows)/len(rows) if rows else None)


def evidence(rows):
    ci=interval(rows,PLAN["family"])
    return dict(ci=ci,positive=bool(ci and ci[2]>0))


def analyze(pairs):
    groups={k:[] for k in KINDS}
    deltas={"retest":[],"btc":[]}
    for base,later in pairs:
        groups["break"].append(base)
        for k in deltas:
            kept=later if k=="retest" or base["market"] in PLAN["markets"] else None
            if kept is not None:
                groups[k].append(kept)
            deltas[k].append(dict(start=base["start"],net=(kept["net"] if kept else 0)-base["net"]))
    result={}
    for k,rows in groups.items():
        years={}
        markets={}
        for row in rows:
            year=str(datetime.fromtimestamp(row["start"]/1000,timezone.utc).year)
            years.setdefault(year,[]).append(row)
            markets.setdefault(row["market"],[]).append(row)
        item=dict(score(rows),**evidence(rows),
                  years={y:score(v) for y,v in sorted(years.items())},
                  markets={m:score(v) for m,v in sorted(markets.items())},
                  perOpportunity=sum(x["net"] for x in rows)/len(pairs) if pairs else None)
        if k in deltas:
            item["delta"]=dict(evidence(deltas[k]),mean=sum(x["net"] for x in deltas[k])/len(pairs) if pairs else None)
        result[k]=item
    return result


def replay(symbol):
    return symbol,phase104.replay(symbol,paired=True)[1]["pairs"]


def run():
    verify_cutoff()
    ROOT.mkdir(exist_ok=True,parents=True)
    with execution_lock(ROOT/"research"):
        path=ROOT/"protocol.json"
        if not path.exists():
            atomic(path,PLAN)
        if json.loads(path.read_text())!=PLAN:
            raise ValueError("Phase 105 protocol changed")
        market=regimes(load("BTCUSDT"))
        results={}
        pooled=[]
        with ProcessPoolExecutor(2,initializer=phase104.init,initargs=(market,)) as pool:
            for s,pairs in pool.map(replay,TICKS):
                results[s]=analyze(pairs)
                pooled.extend(pairs)
                print(s,len(pairs),flush=True)
        results["ALL"]=analyze(pooled)
        atomic(ROOT/"report.json",dict(plan=PLAN,symbols=results,at=now_ms()))


if __name__=="__main__":
    run()
