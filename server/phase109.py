"""Daily point-in-time ranking, no current feeds, orders or Phase 108 final symbols."""
from collections import Counter
import json

import numpy as np
import pandas as pd

from .archive109 import ROOT, PLAN, DEV, EXTRA, register
from .archive108 import ROOT as PREVIOUS, FINAL
from .meta_history import atomic, execution_lock, now_ms
from .phase107 import correlations
from .phase108 import BEGIN, END, DAY, jan, subset, evaluate

PUBLIC=ROOT.parents[1]/"web"/"public"/"study109.json"
SIZES=PLAN["sizes"]
FIRST=jan(2022)


def features(frame,btc):
    c=frame.close
    returns=c.pct_change(fill_method=None)
    vol=returns.rolling(20).std()
    volume=frame.volume.rolling(20).median()
    impact=(returns.abs()/frame.volume.replace(0,np.nan)).rolling(20).mean()
    excess=c/c.shift(30)-btc/btc.shift(30)
    trend=((c>frame.close4).astype(int)+(c>c.shift()).astype(int)+(c>c.shift(7)).astype(int))/3
    valid=(c.rolling(60).count()==60)&(btc.rolling(31).count()==31)&frame.close4.notna()
    valid&=volume.ge(PLAN["minVolume"])&vol.between(*PLAN["vol"])&impact.notna()
    return pd.DataFrame(dict(volume=volume,impact=impact,relative=excess,trend=trend,
                             vol=vol),index=c.index).loc[valid].copy()


def rank(frames):
    # Availability time is the midnight immediately following a completed day.
    calendar=pd.RangeIndex(BEGIN+DAY,END+1,DAY)
    btc=frames["BTCUSDT"].close.reindex(calendar)
    pieces=[]
    for symbol,frame in frames.items():
        if symbol in FINAL:
            raise ValueError("Final coin excluded")
        pieces.append(features(frame.reindex(calendar),btc).assign(symbol=symbol))
    x=pd.concat(pieces).rename_axis("cut").reset_index()
    group=x.groupby("cut")
    w=PLAN["weights"]
    x["score"]=100*(w["volume"]*group.volume.rank(pct=True)
                    +w["liquidity"]*group.impact.rank(pct=True,ascending=False)
                    +w["relative"]*(.5+x.relative/.4).clip(0,1)
                    +w["trend"]*x.trend
                    +w["volatility"]*(1-(x.vol-.03).abs()/.05).clip(0,1))
    x=x.sort_values(["cut","score","symbol"],ascending=[True,False,True])
    x["position"]=x.groupby("cut").cumcount()+1
    return x


def inputs(symbols):
    frames={}
    rows=[]
    daily={}
    for s in symbols:
        if s not in DEV and s not in EXTRA:
            raise ValueError("Unregistered symbol")
        frames[s]=pd.read_csv(ROOT/(s+".csv"),index_col=0)
        folder=ROOT if s in EXTRA else PREVIOUS
        with np.load(folder/(s+".npz"),allow_pickle=False) as z:
            meta=json.loads(str(z["meta"]))
            expected=PLAN if s in EXTRA else PLAN["source"]
            if meta["plan"]!=expected or s!=meta["symbol"]:
                raise ValueError("Unregistered inputs")
            daily[s]=meta["daily"]
            for i,t in enumerate(meta["rows"]):
                if t["kind"]=="retest":
                    rows.append(dict(t,symbol=s,marks=z[str(i)]))
    order=rank(frames)
    lookup=order.set_index(["cut","symbol"]).position.to_dict()
    for row in rows:
        row["rank"]=lookup.get((row["start"]//DAY*DAY,row["symbol"]))
    return order,rows,correlations(daily,cache=2048)


def select(rows,n,begin,end):
    return [r for r in subset(rows,"btc",begin,end)
            if n==0 or (r["rank"] is not None and r["rank"]<=n)]


def choose(rows,corr,cut):
    trained=[]
    for n in SIZES:
        sample=select(rows,n,BEGIN,cut)
        result,_=evaluate(sample,corr,BEGIN,cut)
        if result["n"]>=PLAN["minTrain"] and result["score"] is not None:
            trained.append((result["score"],n,result["n"]))
    return max(trained,default=(None,None,0))


def walk(rows,corr):
    folds=[]
    curves={0:[],1:[],2:[]}
    for year in range(2022,2026):
        begin,end=jan(year),min(jan(year+1),END)
        _,n,train=choose(rows,corr,begin)
        base,baseline=evaluate(select(rows,0,begin,end),corr,begin,end)
        result,daily=evaluate(select(rows,n,begin,end) if n else [],corr,begin,end)
        curves[0].extend(baseline)
        curves[1].extend(daily)
        curves[2].extend(baseline if n else np.zeros_like(baseline))
        folds.append(dict(year=year,size=n,train=train,base=base["net"],**result))
    def linked(values):
        nav=np.cumprod(1+np.array(values))
        return dict(net=float(nav[-1]-1),dd=float(np.max(1-nav/np.maximum(1,np.maximum.accumulate(nav)))))
    return dict(folds=folds,base=linked(curves[0]),activeBase=linked(curves[2]),adaptive=linked(curves[1]))


def study(symbols,full):
    order,rows,corr=inputs(symbols)
    results=[]
    for n in [0,*SIZES]:
        sample=select(rows,n,FIRST,END)
        result,_=evaluate(sample,corr,FIRST,END)
        stress,_=evaluate(sample,corr,FIRST,END,2)
        counts=Counter(r["symbol"] for r in sample if r["symbol"] in EXTRA)
        results.append(dict(size=n,double=stress["net"],signals=len(sample),extra=dict(counts),**result))
        print(len(symbols),n,result["n"],flush=True)
    extra={}
    for s in EXTRA:
        matched=order[(order.symbol==s)&(order.cut>=FIRST)&(order.cut<END)]
        if s in symbols:
            extra[s]=dict(first=int(matched.cut.min()) if len(matched) else None,
                          last=int(matched.cut.max()) if len(matched) else None,eligible=len(matched),top20=int((matched.position<=20).sum()))
    result=dict(results=results,extra=extra)
    if full:
        result["walk"]=walk(rows,corr)
        snapshots={}
        for cut,g in order[(order.position<=20)&(order.cut>=FIRST)&(order.cut<END)].groupby("cut"):
            snapshots[str(int(cut))]=[[r.symbol,round(r.score,2),round(r.volume),round(r.relative,5),
                                       round(r.vol,5),round(r.trend*3),round(r.impact*1e6,7)]
                                      for r in g.itertuples()]
        result["days"]=snapshots
    return result


def run():
    register()
    with execution_lock(ROOT/"research"):
        base=study(DEV,True)
        extended=study([*DEV,*EXTRA],False)
        output=dict(version=1,at=now_ms(),plan=PLAN,base=base,extended=extended)
        atomic(ROOT/"report.json",output)
        PUBLIC.parent.mkdir(exist_ok=True,parents=True)
        atomic(PUBLIC,output)


if __name__=="__main__":
    run()
