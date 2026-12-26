"""Fixed-rule chronological replay, no training, tuning or access to later windows."""
import numpy as np
from .swing31 import ROOT, EXPLORE, BLIND, FIRST, END, DAY, panel
from .rules31 import RULES, COST, TERM, size, signals, exit_price
from .sources27 import atomic, read, execution_lock

REPORT = ROOT/"study.json"
CUTS = (FIRST,1672531200000,1704067200000,END+DAY)


def replay(x,atr,mask,rule,fee,*,all_trades=False,sizer=size):
    o,h,l,c = (x[k].to_numpy() for k in ("open","high","low","close"))
    dates = x["open"].index
    order = x["volume"].rolling(30).median().to_numpy()
    picks,vol = mask.to_numpy(),atr.to_numpy()
    cash = 10000.
    curve,profits,folds,examples = [cash],[],[],[]
    costs = 0.
    for start,end in zip(CUTS,CUTS[1:]):
        base = cash
        positions = {}
        for i in range(dates.searchsorted(start),dates.searchsorted(end)):
            equity = cash+sum(p["units"]*c[i-1,j] for j,p in positions.items())
            # Signals and priority are frozen before the next open.
            for j in sorted(np.flatnonzero(picks[i-1]),key=lambda j:-order[i-1,j]):
                if len(positions)>=4 or dates[i]+TERM[rule]*DAY>end:
                    break
                if j in positions:
                    continue
                p = sizer(o[i,j],vol[i-1,j],equity,cash*(1+COST)/(1+fee))
                if not p:
                    continue
                notional = p["entry"]*p["units"]
                cash -= notional*(1+fee)
                costs += notional*fee
                positions[j] = dict(**p,i=i)
            for j,p in list(positions.items()):
                sale = exit_price(p,o[i,j],h[i,j],l[i,j],c[i,j],i-p["i"]+1,TERM[rule])
                if sale:
                    price,reason = sale
                    cash += price*p["units"]*(1-fee)
                    costs += price*p["units"]*fee
                    profit = p["units"]*(price*(1-fee)-p["entry"]*(1+fee))
                    profits.append(profit)
                    examples.append(dict(symbol=x["close"].columns[j],start=int(dates[p["i"]]),
                                         end=int(dates[i]),price=price,reason=reason,profit=profit,**p))
                    del positions[j]
            curve.append(cash+sum(p["units"]*c[i,j] for j,p in positions.items()))
        if positions:
            raise ValueError("Position crosses fold")
        folds.append(cash/base-1)
    return np.array(curve),np.array(profits),folds,costs,examples if all_trades else examples[-3:]


def lower(returns):
    # Joint portfolio block bootstrap, adjusted across four pre-specified rules.
    n = len(returns)
    rng = np.random.default_rng(31)
    sums = np.convolve(returns,np.ones(14),mode="valid")
    draws = rng.integers(len(sums),size=(10000,n//14))
    return float(np.quantile(sums[draws].mean(axis=1)/14,.025/len(RULES)))


def compare(x):
    atr,masks = signals(x)
    out = {}
    for k in RULES:
        curve,p,folds,costs,examples = replay(x,atr,masks[k],k,COST)
        stressed = replay(x,atr,masks[k],k,COST*1.5)[0][-1]/10000-1
        r = np.diff(curve)/curve[:-1]
        net = curve[-1]/10000-1
        dd = float(max(1-curve/np.maximum.accumulate(curve)))
        bound = lower(r)
        gain,loss = p[p>0].sum(),-p[p<0].sum()
        checks = dict(count=len(p)>=300,profit=net>0,stress=stressed>0,
                      folds=min(folds)>0,dd=dd<=.12,pf=gain>0 and gain>=1.5*loss,lower=bound>0)
        out[k] = dict(n=len(p),net=net,dd=dd,stress=stressed,cost=costs,folds=folds,
                      wins=int((p>0).sum()),pf=gain/loss if loss else None,lower=bound,
                      sharpe=float(r.mean()/r.std()*np.sqrt(365)) if r.std() else 0.,
                      checks={name:bool(v) for name,v in checks.items()},examples=examples)
    return dict(rows=out,rank=sorted(out,key=lambda k:out[k]["sharpe"],reverse=True))


def run():
    ROOT.mkdir(exist_ok=True,parents=True)
    with execution_lock(ROOT/"study"):
        if REPORT.exists():
            return read(REPORT)
        dev = compare(panel(EXPLORE))
        repeat = compare(panel(BLIND))
        passed = [k for k in RULES if all(all(d["rows"][k]["checks"].values()) for d in (dev,repeat))]
        result = dict(dev=dev,repeat=repeat,passed=passed,cuts=CUTS)
        atomic(REPORT,result)
        return result


if __name__=="__main__":
    d = run()
    for key in ("dev","repeat"):
        for k in d[key]["rank"]:
            x = d[key]["rows"][k]
            print(key,k,x["n"],round(x["net"]*100,2),round(x["stress"]*100,2),round(x["dd"]*100,2))
    print("Eligible",d["passed"])
