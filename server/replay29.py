import numpy as np
import pandas as pd
from .history29 import DAY,WEEK
from .exposure29 import CANDIDATES, policy
from .cost27 import FEE, rebalance
from .study27 import measure


def episodes(path,start):
    peak = low = 0
    events = []
    def record(end):
        dd = 1-path[low]/path[peak]
        if dd>=.10:
            events.append(dict(peak=start+max(0,peak-1)*DAY,trough=start+max(0,low-1)*DAY,
                               recovery=end,dd=float(dd)))
    for i,value in enumerate(path[1:],1):
        if value>=path[peak]:
            record(start+(i-1)*DAY)
            peak = low = i
        elif value<path[low]:
            low = i
    record(None)
    return sorted(events,key=lambda e:-e["dd"])


def audit(prices,weights,start):
    marks = [1.]
    cash,units = 1.,0.
    entry = None
    losses = []
    for i,price in enumerate(prices[:,0]):
        t = start+i*DAY
        end = i==len(prices)-1
        target = np.zeros(1) if end else weights[i//7] if i%7==0 else None
        if target is not None:
            if target[0]>0 and entry is None:
                entry = (t,cash)
            values,cash,_,_ = rebalance(np.array([price*units]),cash,target,FEE)
            units = values[0]/price
            if target[0]==0 and entry:
                net = cash/entry[1]-1
                if net<0:
                    losses.append(dict(start=entry[0],end=t,net=float(net),
                                       whip=not end and t-entry[0]<=2*WEEK))
                entry = None
        marks.append(cash+units*price)
    return marks,losses


def evaluate(x,start,end):
    dates = pd.Index(range(start,end,WEEK))
    rules = policy(x.close,dates)
    prices = x.loc[start:end,["open"]].to_numpy()
    n = len(dates)
    if len(prices)!=n*7+1 or not x.index.equals(pd.RangeIndex(x.index[0],end+DAY,DAY)):
        raise ValueError("Incomplete dates")
    blocks = np.random.default_rng(29).integers(n-3,size=(10000,(n+3)//4))
    idx = (blocks[:,:,None]+np.arange(4)).reshape(10000,-1)[:,:n]
    rows = {}
    for key in ("hold","cash","trend",*CANDIDATES):
        if key in ("hold","cash"):
            targets = [np.array([float(key=="hold")])]+[None]*(n-1)
            exposure = np.full(n,float(key=="hold"))
        else:
            exposure = rules[key].to_numpy(dtype=float)
            targets = exposure[:,None]
        r = measure(prices,targets)
        marks,losses = audit(prices,targets,start)
        events = episodes(marks,start)
        if not np.isclose(marks[-1],1+r["total"]) or (events and not np.isclose(events[0]["dd"],r["dd"])):
            raise ValueError("Portfolio reconciliation failed")
        returns = r.pop("weekly")
        if key=="hold":
            benchmark = returns
        weekly = returns[idx]
        equity = np.cumprod(1+weekly,axis=1)
        terminal = equity[:,-1]-1
        dd = np.max(1-equity/np.maximum.accumulate(np.maximum(1,equity),axis=1),axis=1)
        lower = float(np.quantile((returns-benchmark)[idx].mean(1),.025/len(CANDIDATES)))
        states = {}
        for s in ("up","range","down"):
            v = returns[rules.regime.to_numpy()==s]
            states[s] = dict(n=len(v),total=float(np.prod(1+v)-1) if len(v) else None)
        shock = float((1+r["stress"])*(1-.30*exposure.max())-1)
        r.update(events=events,losses=losses,whips=sum(l["whip"] for l in losses),
                 exposure=float(exposure.mean()),weeks=int((exposure>0).sum()),targets=exposure.tolist(),
                 states=states,shock=shock,lower=lower,loss=float((terminal<0).mean()),
                 dd95=float(np.quantile(dd,.95)),p5=float(np.quantile(terminal,.05)))
        if key in CANDIDATES:
            h = rows["hold"]
            r["checks"] = dict(net=r["total"]>0,stress=r["stress"]>0,beat=r["total"]>h["total"],
                               dd=r["dd"]<=.7*h["dd"],interval=lower>0,shock=shock> -1)
        rows[key] = r
    return dict(start=start,end=end,rows=rows,n=n)
