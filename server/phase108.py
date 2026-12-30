"""Offline expanding-window research with an asset-disjoint final evaluation."""
from concurrent.futures import ProcessPoolExecutor
from datetime import datetime, timezone
import json
import math

import numpy as np

from . import paths108
from .archive108 import FINAL, PLAN, ROOT, TICKS, register
from .meta_history import atomic, execution_lock, now_ms
from .paths108 import BEGIN, END
from .phase107 import correlations, simulate
from .plans100 import DAY, M

DEV=[s for s in TICKS if s not in FINAL]
VARIANTS=PLAN["variants"]
RISK=PLAN["portfolio"]["risks"][-1]
CAPITAL=PLAN["capital"]
HOLD=int(datetime.fromisoformat(PLAN["finalStart"]).replace(tzinfo=timezone.utc).timestamp()*1000)
PUBLIC=ROOT.parents[1]/"web"/"public"/"study108.json"


def jan(year):
    return int(datetime(year,1,1,tzinfo=timezone.utc).timestamp()*1000)


def load(symbols):
    daily={}
    rows=[]
    coverage={}
    for s in symbols:
        with np.load(ROOT/(s+".npz"),allow_pickle=False) as archive:
            data=json.loads(str(archive["meta"]))
            if data["symbol"]!=s or data["plan"]!=PLAN:
                raise ValueError("Unregistered inputs")
            daily[s]=data["daily"]
            coverage[s]={k:data[k] for k in ("start","end","minutes")}
            for i,t in enumerate(data["rows"]):
                rows.append(dict(t,symbol=s,marks=archive[str(i)]))
    return sorted(rows,key=lambda r:(r["start"],r["symbol"])),correlations(daily,cache=2048),coverage


def subset(rows,kind,begin,end):
    # Purge a full maximum holding horizon at every right boundary.
    return [r for r in rows if begin<=r["start"]<end-3*DAY and r["end"]<=end and
            (r["kind"]==kind or (kind=="btc" and r["kind"]=="retest" and
                                 r["market"] in PLAN["portfolio"]["source"]["markets"]))]


def evaluate(rows,corr,begin,end,scale=1,*,on_fill=None):
    days=np.arange(begin+DAY,end+1,DAY,dtype=np.int64)
    balances=np.full(len(days),float(CAPITAL))
    def capture(first,nav):
        valid=days>=first
        balances[valid]=nav[np.minimum((days[valid]-first)//M,len(nav)-1)]
    base=simulate(rows,corr,RISK,True,scale,trace=capture,on_fill=on_fill) if rows else None
    returns=balances/np.r_[CAPITAL,balances[:-1]]-1
    annual={}
    if rows:
        first=datetime.fromtimestamp(min(r["start"] for r in rows)/1000,timezone.utc).year
        for year in range(first,datetime.fromtimestamp((end-1)/1000,timezone.utc).year+1):
            values=returns[(days>jan(year))&(days<=jan(year+1))]
            annual[str(year)]=float(np.prod(1+values)-1)
    total=balances[-1]/CAPITAL-1
    dd=base["drawdown"] if base else 0.
    n=base["counts"]["taken"] if base else 0
    negative=sum(v<0 for v in annual.values())/max(1,len(annual))
    return dict(n=n,wins=base["counts"].get("wins",0) if base else 0,net=float(total),dd=dd,annual=annual,
                score=float(total-dd-.1*negative) if n>=PLAN["minimum"] else None),returns


def rank(rows,corr,end):
    results=[]
    for kind in VARIANTS:
        stats,_=evaluate(subset(rows,kind,BEGIN,end),corr,BEGIN,end)
        results.append(dict(kind=kind,**stats))
    return sorted(results,key=lambda r:r["score"] if r["score"] is not None else -math.inf,reverse=True)


def bootstrap(returns):
    # Sample contiguous seven-day blocks of observed portfolio returns. No prices generated.
    if len(returns)<7:
        return None
    rng=np.random.default_rng(PLAN["seed"])
    windows=np.lib.stride_tricks.sliding_window_view(returns,7)
    totals=[]
    drawdowns=[]
    for _ in range(PLAN["draws"]//100):
        sample=windows[rng.integers(len(windows),size=(100,math.ceil(len(returns)/7)))]
        growth=np.cumprod(1+sample.reshape(100,-1)[:,:len(returns)],axis=1)
        totals.extend(growth[:,-1]-1)
        peak=np.maximum(1,np.maximum.accumulate(growth,axis=1))
        drawdowns.extend(np.max(1-growth/peak,axis=1))
    return dict(quantiles=np.quantile(totals,[.05,.5,.95]).tolist(),
                losing=float(np.mean(np.array(totals)<0)),dd95=float(np.quantile(drawdowns,.95)))


def walk(rows,corr):
    folds=[]
    daily=[]
    for year in PLAN["folds"]:
        print("Window",year,flush=True)
        begin,end=jan(year),min(END,jan(year+1))
        winner=rank(rows,corr,begin)[0]
        kind=winner["kind"] if winner["score"] is not None else None
        held=subset(rows,kind,begin,end) if kind else []
        result,returns=evaluate(held,corr,begin,end)
        folds.append(dict(year=year,kind=kind,train=winner["n"] if kind else 0,**result))
        daily.extend(returns)
    return dict(folds=folds,linked=float(np.prod(1+np.array(daily))-1),mc=bootstrap(np.array(daily)))


def sensitivity(rows,corr,begin,end):
    return [dict(scale=k,**evaluate(rows,corr,begin,end,k)[0]) for k in PLAN["scales"]]


def develop():
    rows,corr,coverage=load(DEV)
    if not rows:
        raise ValueError("No development trades")
    print("Development cohort verified",flush=True)
    selection=rank(rows,corr,HOLD)
    if not selection or selection[0]["score"] is None:
        raise ValueError("Insufficient history")
    chosen=selection[0]["kind"]
    print("Ranking selected on pre-holdout history",flush=True)
    methods=rank(rows,corr,END)
    for method in methods:
        print("Stress",method["kind"],flush=True)
        sample=subset(rows,method["kind"],BEGIN,END)
        method["stress"]=sensitivity(sample,corr,BEGIN,END)
        method["regimes"]={m:evaluate([r for r in sample if r["market"]==m],corr,BEGIN,END)[0]
                           for m in ("down","range","up","strong","volatile")}
    result=dict(winner=chosen,ranking=selection,methods=methods,walk=walk(rows,corr),
                first=rows[0]["start"],coverage=coverage,plan=PLAN)
    atomic(ROOT/"development.json",result)
    return result


def final_test(dev):
    path=ROOT/"final.json"
    lock=ROOT/"selection.json"
    selection=dict(plan=PLAN,ranking=dev["ranking"],winner=dev["winner"])
    if not lock.exists():
        with lock.open("x") as f:
            json.dump(selection,f,allow_nan=False)
    if json.loads(lock.read_text())!=selection:
        raise ValueError("Final selection already locked")
    if path.exists():
        saved=json.loads(path.read_text())
        if saved["selection"]!=selection:
            raise ValueError("Final results locked")
        return saved
    if not all((ROOT/(s+".ready")).exists() for s in FINAL):
        raise ValueError("Complete final archives before evaluation")
    states=paths108.regimes(paths108.load("BTCUSDT"))
    with ProcessPoolExecutor(2,initializer=paths108.init,initargs=(states,)) as pool:
        for s in pool.map(paths108.prepare,FINAL):
            print(s,"verified",flush=True)
    rows,corr,coverage=load(FINAL)
    sample=subset(rows,dev["winner"],HOLD,END)
    results=sensitivity(sample,corr,HOLD,END)
    saved=dict(selection=selection,coverage=coverage,results=results,
               assets=sorted({r["symbol"] for r in sample}),at=now_ms())
    with path.open("x") as f:
        json.dump(saved,f,allow_nan=False)
    return saved


def run():
    register()
    with execution_lock(ROOT/"evaluation"):
        path=ROOT/"development.json"
        dev=json.loads(path.read_text()) if path.exists() else develop()
        if dev["plan"]!=PLAN:
            raise ValueError("Development protocol changed")
        final=final_test(dev)
        PUBLIC.parent.mkdir(exist_ok=True,parents=True)
        atomic(PUBLIC,dict(dev,final=final,at=now_ms()))


if __name__=="__main__":
    run()
