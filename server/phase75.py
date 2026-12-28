"""Historical multi-timeframe study on unchanged Phase 74 opportunities."""
import json
import pandas as pd

from . import archive61, archive73, archive74, archive75
from .archive75 import ROOT, PLAN
from .exits73 import prepare, simulate, CAPITAL, MINUTE, DAY
from .frames75 import STAGES, btc_history, context, reason, policy
from .phase73 import START, SPLIT, END, lower_bound, atomic, execution_lock

FILE = ROOT/"report.json"


def impact(rows):
    # Valued on the original ledger, not added to the filtered equity.
    removed = [x["prior"] for x in rows if x["prior"] is not None and x["result"] is None]
    return dict(n=len(removed),missed=sum(max(v,0) for v in removed),
                avoided=sum(max(-v,0) for v in removed))


def panel(frames,closes,start,end,*,macro_only=False):
    stages = STAGES[:2] if macro_only else STAGES
    candidate = stages[-1]
    trades = prepare(frames,start,end)
    if not trades:
        raise ValueError("No complete entries")
    observations = {(t,s):context(frames[s],frames["BTCUSDT"],closes,t) for t,s,_,_ in trades}
    scores,curves,fills = {},{},{}
    for stage in stages:
        picks = {k:policy(x,stage) for k,x in observations.items()}
        row = simulate(trades,stage,start,end,decisions=picks)
        stress = simulate(trades,stage,start,end,1.5,decisions=picks)
        log = row.pop("history")
        scores[stage] = dict(**row,stress=stress["net"],n=len(log),wins=sum(r["net"]>0 for r in log),
                             days=len({r["t"]//DAY for r in log}))
        curves[stage] = stress["curve"]
        fills[stage] = {(r["t"],r["symbol"]):r["pnl"] for r in log}
    rows = [dict(t=t,symbol=s,**x,why="accepted" if (t,s) in fills[candidate] else reason(x),
                 prior=fills["original"].get((t,s)),result=fills[candidate].get((t,s)))
            for (t,s),x in observations.items()]
    breakdown = {k:impact([r for r in rows if r["why"]==k]) for k in (*stages[1:],"missing")}
    coverage = min(len(f.loc[start:end-1])/((end-start)//MINUTE) for f in frames.values())
    lower = lower_bound((end-start)//DAY)
    cash = lower(curves[candidate],CAPITAL)
    edge = lower(curves[candidate],curves["original"])
    full = scores[candidate]
    checks = dict(count=full["n"]>=50,days=full["days"]>=20,dd=full["dd"]<=.30,
                  coverage=coverage>=.99 and all(r["why"]!="missing" for r in rows),
                  halves=min(full["halves"])>0,stress=full["stress"]>0,cash=cash>0,edge=edge>0)
    return dict(start=start,end=end,coverage=coverage,scores=scores,rows=rows,removed=impact(rows),
                breakdown=breakdown,cash=cash,edge=edge,failed=[k for k,v in checks.items() if not v])


def run():
    archive75.register()
    with execution_lock(ROOT/"study"):
        if not FILE.exists():
            frames = {s:archive61.load(s) for s in archive61.SYMBOLS}
            closes = btc_history(frames["BTCUSDT"])
            panels = dict(dev=panel(frames,closes,START,SPLIT),test=panel(frames,closes,SPLIT,END))
            del frames
            for archive in (archive73,archive74,archive75):
                for key,dates in archive.WINDOWS.items():
                    first,end = (int(pd.Timestamp(d,tz="UTC").timestamp()*1000) for d in dates)
                    frames = {s:archive.load(key,s) for s in archive61.SYMBOLS}
                    panels[key] = panel(frames,closes,first+2*DAY,end)
            atomic(FILE,dict(plan=PLAN,panels=panels,
                             passed=all(not panels[k]["failed"] for k in ("dev","test"))))
        data = json.loads(FILE.read_text(encoding="utf8"))
        if data["plan"]!=PLAN or data["passed"]!=all(not data["panels"][k]["failed"] for k in ("dev","test")):
            raise ValueError("Invalid report")
        return data


if __name__=="__main__":
    data = run()
    public = ROOT.parents[1]/"web"/"public"
    public.mkdir(exist_ok=True,parents=True)
    atomic(public/"study75.json",data)
    for k,p in data["panels"].items():
        print(k,round(p["coverage"],5),p["failed"])
        for stage,r in p["scores"].items():
            print(stage,r["n"],round(r["final"],2),*(round(r[a]*100,2) for a in ("net","dd","stress")))
