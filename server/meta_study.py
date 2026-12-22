"""Phase 17 research. Frozen time partitions and an append-only holdout reservation."""
import json
import sqlite3
import time
from contextlib import closing

import numpy as np
import pandas as pd

from .engine import now_ms
from .horizons import DAY, STYLES, SYMBOLS
from .meta_dataset import POLICIES
from .meta_events import take
from .meta_history import ROOT, atomic
from .meta_models import FAMILIES, benchmark, calibrated, matrix
from .runtime import execution_lock
from .strategy_forward import open_readonly

QUANTILES = (.5,.75,.9)
ATTEMPTS = (len(FAMILIES)+1)*len(QUANTILES)
# Keep new evaluation periods before the reserved Phase 16 v1 test slices.
CUTOFF = {"D":"2026-11-01","E":"2026-07-01"}


def block_bounds(events, lo, hi, style):
    # No training target may touch the following validation or test inputs.
    return events.loc[(events["at"]>=lo)&(events["at"]<hi-(style.bars+1)*style.step)]


def windows(data,lo,cut,stop,style):
    a = lo+int(.70*(cut-lo))
    b = lo+int(.82*(cut-lo))
    return [block_bounds(data,i,j,style) for i,j in [(lo,a),(a,b),(b,cut),(cut,stop)]]


def stats(trades, start, end):
    n = len(trades)
    ret = trades.net.to_numpy(float)
    paid = ret*trades["size"].to_numpy(float)
    curve = np.r_[1.,1.+np.cumsum(paid)]
    dd = 100*float((1-curve/np.maximum.accumulate(curve)).max())
    days = int((end-start+DAY-1)//DAY)
    locations = ((trades.exit-start)//DAY).to_numpy(int)
    daily = np.bincount(locations,weights=paid,minlength=days)
    stress = trades.stress.to_numpy(float)*trades["size"].to_numpy(float)
    sd = daily.std(ddof=1) if days>=2 else 0
    loss = -ret[ret<0].sum()
    return dict(count=n,win=float(100*(ret>0).mean()) if n else None,
                mean=float(100*ret.mean()) if n else None,net=float(100*paid.sum()),
                pf=float(ret[ret>0].sum()/loss) if loss else None,
                costs=float(100*stress.sum()),dd=dd,
                sharpe=float(np.sqrt(365)*daily.mean()/sd) if sd>0 else None),daily


def confidence(trades,delta,attempts):
    if len(trades)<30 or len(delta)<21:
        return None,None
    rng = np.random.default_rng(1717)
    means,edges = [],[]
    profits = trades.net.to_numpy(float)
    for values,out,width in [(profits,means,max(3,round(len(profits)**(1/3)))),(delta,edges,7)]:
        for _ in range(40):
            starts = rng.integers(0,len(values),(250,(len(values)+width-1)//width))
            indices = ((starts[:,:,None]+np.arange(width))%len(values)).reshape(250,-1)[:,:len(values)]
            out.extend(values[indices].mean(axis=1))
    return (100*np.quantile(means,[.025,.975])).tolist(),float(100*np.quantile(edges,.025/attempts))


def fit(parts,cols,hardware,root):
    train,stop,cal,future = parts
    if hardware is None:
        x,y = matrix(train,cols)
        from sklearn.preprocessing import StandardScaler
        scale = StandardScaler().fit(x)
        sx,sy = matrix(stop,cols)
        hardware = benchmark(root,scale.transform(x),y,(scale.transform(sx),sy))
    started = time.perf_counter()
    predict,top,devices = calibrated(train,stop,cal,cols,hardware)
    estimates = predict(cal)
    limits = {k:np.quantile(p,QUANTILES) for k,p in estimates.items()}
    # Historical gain/loss scale from calibration only. Never fit thresholds on test.
    gain = float(cal.loc[cal.net>0,"net"].mean())
    loss = -float(cal.loc[cal.net<=0,"net"].mean())
    info = dict(top=top,devices=devices,training=len(train),seconds=time.perf_counter()-started,
                breakeven=loss/(gain+loss))
    return predict(future),limits,info


def validation(data,lo,step,style,cols,root,hardware):
    trial = {}
    for fold in range(5,8):
        cut = lo+fold*step
        parts = windows(data,lo,cut,cut+step,style)
        pred,limits,info = fit(parts,cols,hardware,root)
        view = parts[-1]
        for family,probs in pred.items():
            for j,q in enumerate(QUANTILES):
                mask = probs>=limits[family][j]
                selected = take(view,mask)
                result,_ = stats(selected,cut,cut+step)
                trial.setdefault((family,j),[]).append(result)
    rows = []
    for (family,j),folds in trial.items():
        rows.append(dict(family=family,q=QUANTILES[j],j=j,folds=folds,
                         trades=sum(d["count"] for d in folds),stress=sum(d["costs"] for d in folds),
                         green=sum(d["net"]>0 for d in folds)))
    rows.sort(key=lambda v:(v["trades"]>=30,v["green"]>=2,v["stress"]),reverse=True)
    return rows


def reserve(db,role,start,end):
    db.execute("CREATE TABLE IF NOT EXISTS tests(role TEXT,start INTEGER,end INTEGER,attempts INTEGER,created INTEGER)")
    with db:
        if db.execute("SELECT 1 FROM tests WHERE role=? AND start<? AND end>?",(role,end,start)).fetchone():
            raise ValueError("Test already reserved")
        db.execute("INSERT INTO tests VALUES(?,?,?,?,?)",(role,start,end,ATTEMPTS,now_ms()))
    return max(5*ATTEMPTS,db.execute("SELECT sum(attempts) FROM tests").fetchone()[0])


def report_test(parts,col,hardware,root,start,end,chosen,attempts):
    pred,limits,info = fit(parts,col,hardware,root)
    view = parts[-1]
    family,j = chosen["family"],chosen["j"]
    probability = pred[family]
    threshold = float(limits[family][j])
    mask = probability>=threshold
    trades = take(view,mask)
    base,reference = stats(take(view),start,end)
    result,daily = stats(trades,start,end)
    ci,edge = confidence(trades,daily-reference,attempts)
    actual = view.net.to_numpy()>0
    bins = []
    for left in np.arange(0,1,.1):
        subset = (probability>=left)&(probability<left+.1)
        if subset.any():
            bins.append([int(subset.sum()),float(probability[subset].mean()),float(actual[subset].mean())])
    raw = dict(accuracy=float(100*((probability>=.5)==actual).mean()),
               brier=float(np.mean((probability-actual)**2)),positive=float(100*actual.mean()),
               baseline_brier=float(np.mean(((parts[2].net>0).mean()-actual)**2)),bins=bins)
    checks = dict(trades=len(trades)>=100,profit=(result["pf"] or 0)>1.3,
                  sharpe=(result["sharpe"] or 0)>1,drawdown=result["dd"]<10,
                  expectancy=bool(ci and ci[0]>0),costs=result["costs"]>0,
                  base=bool(edge is not None and edge>0),calibration=raw["brier"]<raw["baseline_brier"],
                  validation=chosen["stress"]>0 and chosen["green"]>=2,
                  precision=attempts<=250)
    groups = {}
    for label,key in (("regime",trades.regime),("hour",(trades["at"]//3600000+7)%24),
                      ("asset",trades.symbol)):
        groups[label] = {str(k):dict(count=len(v),mean=float(100*v.net.mean())) for k,v in trades.groupby(key)}
    reasons = trades.loc[trades.net<=0,"reason"].value_counts().to_dict()
    return dict(**info,threshold=threshold,base=base,result=result,ci=ci,edge=edge,checks=checks,
                qualified=all(checks.values()),classification=raw,groups=groups,reasons=reasons,
                start=start,end=end,eligible=len(view),trials=attempts)


def study(root=ROOT):
    with execution_lock(root/"study"), closing(open_readonly(root/"events.sqlite3")) as db, \
            closing(sqlite3.connect(root/"sealed.sqlite3")) as ledger:
        manifest,raw = db.execute("SELECT manifest,columns FROM config").fetchone()
        cols = json.loads(raw)
        end = pd.Timestamp(json.loads(manifest)["end"],tz="UTC")
        for role in "EDCBA":
            style = STYLES[role]
            stop = min(end,pd.Timestamp(CUTOFF.get(role,str(end.date())),tz="UTC"))
            hi = int(stop.timestamp()*1000)
            path = root/f"report-{role}-{hi}.json"
            if path.exists():
                continue
            data = pd.concat([pd.read_sql_query(f'SELECT * FROM {role}{s} WHERE at<?',db,params=(hi,))
                              for s in SYMBOLS],ignore_index=True).sort_values("at",kind="stable")
            lo = int(data["at"].min())//DAY*DAY
            width = (hi-lo)//(10*DAY)*DAY
            start = lo+8*width
            ledger.execute("CREATE TABLE IF NOT EXISTS tests(role TEXT,start INTEGER,end INTEGER,attempts INTEGER,created INTEGER)")
            if ledger.execute("SELECT 1 FROM tests WHERE role=? AND start<? AND end>?",(role,hi,start)).fetchone():
                print(role,"overlapping holdout locked",flush=True)
                continue
            history = block_bounds(data,lo,start,style)
            hardware = json.loads((root/"hardware.json").read_text()) if (root/"hardware.json").exists() else None
            choices = validation(history,lo,width,style,cols,root,hardware)
            if hardware is None:
                hardware = json.loads((root/"hardware.json").read_text())
            # Compare risk alternatives on development periods only.
            policies = {}
            active = history[history["at"]>=lo+5*width]
            for policy in POLICIES:
                matched = active.copy()
                if policy!="fixed":
                    for key in ("net","exit","stress","size","reason"):
                        matched[key] = active[policy+"_"+key]
                policies[policy],_ = stats(take(matched),lo+5*width,start)
            frozen = dict(role=role,choices=choices,policies=policies,hardware=hardware)
            atomic(root/f"selection-{role}-{hi}.json",frozen)
            attempts = reserve(ledger,role,start,hi)
            parts = windows(data,lo,start,hi,style)
            report = report_test(parts,cols,hardware,root,start,hi,choices[0],attempts)
            atomic(path,dict(**frozen,**report,completed=now_ms()))
            print(role,choices[0]["family"],report["result"],report["checks"],flush=True)


if __name__=="__main__":
    study()
