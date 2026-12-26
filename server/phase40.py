"""Paired historical exit study. Future outcomes are never used for entry decisions."""
from collections import Counter
import json
import time
import numpy as np

from .contract38 import HOUR, TEST, END, SYMBOLS
from .edge_history import verify_cutoff
from .exits40 import ROOT, REPORT, STAKE, COST, ENTRIES, EXITS, market, matched
from .meta_history import atomic
from .runtime import execution_lock

CAPITAL = STAKE*len(SYMBOLS)
WEEK = 168*HOUR
WEEKS = (END-TEST+WEEK-1)//WEEK


def intervals(times, values):
    # Resample entry weeks jointly across coins. Four-week circular blocks preserve clusters.
    weeks = (np.asarray(times,dtype=int)-TEST)//WEEK
    if len(times)<50 or len(set(weeks))<20:
        return None
    daily = np.zeros((WEEKS,values.shape[1]+1))
    np.add.at(daily[:,0],weeks,1)
    np.add.at(daily[:,1:],weeks,values)
    rng = np.random.default_rng(40)
    starts = rng.integers(WEEKS,size=(5000,(WEEKS+3)//4))
    samples = (starts[:,:,None]+np.arange(4)).reshape(len(starts),-1)[:,:WEEKS]%WEEKS
    totals = daily[samples].sum(axis=1)
    if not (totals[:,0]>0).all():
        return None
    return np.percentile(totals[:,1:]/totals[:,:1],[2.5,97.5],axis=0).T.tolist()


def drawdown(curve):
    equity = np.r_[CAPITAL,curve]
    return float((1-equity/np.maximum.accumulate(equity)).max())


def ledger(frame, trades, key):
    close = frame.close.to_numpy()
    increments = np.zeros(len(close))
    net, costs, times, reasons = [], [], [], []
    cash = STAKE
    for i,entry,qty,exits in trades:
        j,price,reason = exits[key]
        fee = qty*(entry+price)*COST
        pnl = qty*(price-entry)-fee
        if qty*entry*(1+1.5*COST)>cash:
            raise ValueError("Insufficient reserved capital")
        cash += pnl-.5*fee
        if i<j:
            increments[i] += qty*(close[i]-entry)-qty*entry*COST
            increments[i+1:j] += qty*np.diff(close[i:j])
            increments[j] += qty*(price-close[j-1])-qty*price*COST
        else:
            increments[j] += pnl
        times.append(int(frame.index[i]))
        reasons.append(reason)
        costs.append(fee)
        net.append(pnl)
    curve = STAKE+np.cumsum(increments)
    if not np.isclose(curve[-1]-STAKE,sum(net)):
        raise ValueError("Ledger reconciliation failed")
    return curve,net,costs,times,reasons


def summary(markets,source):
    book = {s:matched(frame,source) for s,frame in markets.items()}
    rows, results = [], {}
    for key in EXITS:
        pieces = [ledger(markets[s],trades,key) for s,trades in book.items()]
        curve = sum(p[0] for p in pieces)
        net,fees,times,reasons = ([v for p in pieces for v in p[k]] for k in range(1,5))
        n = len(net)
        returns = np.array(net)
        results[key] = returns
        wins,losses = returns[returns>0],returns[returns<0]
        rows.append(dict(key=key, count=n, wins=len(wins), costs=sum(fees),
                         net=sum(net), stress=sum(net)-.5*sum(fees), dd=drawdown(curve),
                         mean=float(returns.mean()) if n else None,
                         avgWin=float(wins.mean()) if len(wins) else None,
                         avgLoss=float(losses.mean()) if len(losses) else None,
                         withoutTop3=sum(net)-sum(sorted(wins)[-3:]) if len(wins)>=3 else None,
                         reasons=dict(Counter(reasons)),
                         assets={s:p[0][-1]-STAKE for s,p in zip(book,pieces)}))
    base = results["wideFixed"]
    trial = results["tightTrail"]
    delta = trial-base
    ci = intervals(times,np.column_stack((trial,delta)))
    return dict(key=source,rows=rows,ci=ci,delta=float(delta.mean()) if len(delta) else None,
                weeks=len(set((t-TEST)//WEEK for t in times)))


def build():
    ROOT.mkdir(parents=True,exist_ok=True)
    with execution_lock(ROOT/"study"):
        if REPORT.exists():
            return json.loads(REPORT.read_text(encoding="utf8"))
        verify_cutoff()
        markets = {s:market(s) for s in SYMBOLS}
        curve = sum(STAKE*frame.close.to_numpy()/frame.open.iloc[0]/(1+COST) for frame in markets.values())
        curve[-1] *= 1-COST
        result = dict(version=1,start=TEST,end=END,at=time.time_ns()//1000000,
                      hold=dict(net=curve[-1]-CAPITAL,dd=drawdown(curve)),
                      groups=[summary(markets,s) for s in ENTRIES])
        atomic(REPORT,result)
        return result


if __name__=="__main__":
    data = build()
    for group in data["groups"]:
        print(group["key"],group["ci"])
        for row in group["rows"]:
            print(row["key"],row["count"],row["wins"],round(row["net"],2),
                  round(row["stress"],2),round(row["dd"],4),row["withoutTop3"])
