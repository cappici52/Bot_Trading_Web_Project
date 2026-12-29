"""Daily breakout filter. Reused replay is exploratory, prospective results stay separate."""
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
import json
import math

from .archive102 import ROOT as OLD, TICKS, location
from .edge_history import verify_cutoff
from .meta_history import atomic, execution_lock, now_ms
from .phase101 import analyze, load, regimes
from .plans100 import DAY, stats

ROOT=OLD.parent/"phase103"
KEY="1d/BREAKOUT"
RULE=dict(version=1,window=20,minVolume=1.,minBuy=.5,minClose=.75,markets=["range","up","strong"],
          key=KEY,ticks=TICKS,frames={"1d":["BREAKOUT"]},family=20)
WINDOW=RULE["window"]


def decide(market,volumes,buy,high,low,close,closed):
    if (len(volumes)!=21 or market=="missing" or buy is None or
            not all(math.isfinite(x) and x>=0 for x in [*volumes,buy,high,low,close]) or
            not 0<low<=close<=high or high==low or not 0<volumes[-1] or
            buy>volumes[-1] or sum(volumes[:-1])<=0):
        return dict(reasons=["missing"],allowed=False)
    ratio=volumes[-1]*20/sum(volumes[:-1])
    share=buy/volumes[-1]
    strength=(close-low)/(high-low)
    recent=closed[-WINDOW:]
    mean=sum(recent)/len(recent) if recent else None
    reasons=[]
    if market not in RULE["markets"]:
        reasons.append("btc")
    if ratio<RULE["minVolume"]:
        reasons.append("volume")
    if share<=RULE["minBuy"]:
        reasons.append("buy")
    if strength<RULE["minClose"]:
        reasons.append("wick")
    if len(recent)<WINDOW:
        reasons.append("warmup")
    elif mean<=0:
        reasons.append("decay")
    return dict(reasons=reasons,allowed=not reasons,market=market,volume=ratio,buy=share,
                strength=strength,n=len(recent),mean=mean)


def summarize(rows):
    n=len(rows)
    return dict(n=n,wins=sum(x["net"]>0 for x in rows),
                net=sum(x["net"] for x in rows)/n if n else None,
                stopped=sum(x["reason"]=="sl" for x in rows),
                double=sum(x["double"] for x in rows)/n if n else None)


def compare(rows,days):
    prior=[]
    base=[]
    kept=[]
    blocks=Counter()
    for row in sorted(rows,key=lambda r:r["start"]):
        cut=row["start"]//DAY*DAY
        values=[r["net"] for r in prior if r["end"]<=cut]
        prior.append(row)
        if len(values)<WINDOW:
            continue
        base.append(row)
        d=days.loc[cut-DAY]
        volumes=days.loc[cut-21*DAY:cut-DAY,"volume"].tolist()
        decision=decide(row["market"],volumes,float(d.buy),float(d.high),float(d.low),float(d.close),values)
        blocks.update(decision["reasons"])
        if decision["allowed"]:
            kept.append(row)
    score=stats(kept,{},100,family=RULE["family"])
    return dict(total=len(rows),base=summarize(base),kept=summarize(kept),blocked=dict(blocks),
                qualified=score["qualified"],ci=score.get("ci"))


def replay(symbol):
    frame=load(symbol,location)
    paths={}
    analyze(frame,_market,TICKS[symbol],plan=RULE,retain=paths)
    days=frame.groupby(frame.index//DAY*DAY).agg(dict(high="max",low="min",close="last",volume="sum",buy="sum"))
    return symbol,compare(paths[KEY],days)


def init(market):
    global _market
    _market=market


def run():
    verify_cutoff()
    ROOT.mkdir(exist_ok=True,parents=True)
    with execution_lock(ROOT/"research"):
        path=ROOT/"protocol.json"
        if not path.exists():
            atomic(path,RULE)
        if json.loads(path.read_text())!=RULE:
            raise ValueError("Phase 103 rule changed")
        market=regimes(load("BTCUSDT"))
        with ProcessPoolExecutor(2,initializer=init,initargs=(market,)) as pool:
            results=dict(pool.map(replay,TICKS))
        atomic(ROOT/"report.json",dict(rule=RULE,symbols=results,at=now_ms()))
        for s,r in results.items():
            print(s,r["total"],r["base"],r["kept"])


if __name__=="__main__":
    run()
