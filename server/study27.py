"""Research only. No live portfolio, execution, or model selection."""
import numpy as np
from .sources27 import ROOT, EXPLORE, BLIND, FIRST, END, download, rates, bars, atomic, read, execution_lock
from .rank27 import inputs, DATES, RULES
from .cost27 import portfolio, FEE, audit

REPORT = ROOT/"study.json"


def lower(excess):
    # Paired moving blocks of four consecutive weeks.
    n = len(excess)
    rng = np.random.default_rng(27)
    starts = rng.integers(n-3,size=(10000,(n+3)//4))
    idx = (starts[:,:,None]+np.arange(4)).reshape(10000,-1)[:,:n]
    return float(np.quantile(excess[idx].mean(1),.025/len(RULES)))


def measure(p,w):
    normal = portfolio(p,w,FEE)
    normal["stress"] = portfolio(p,w,FEE*1.5)["total"]
    normal["gross"] = portfolio(p,w,0)["total"]
    return normal


def compare(names,funding):
    prices,weights,ic = inputs(names,funding)
    n = len(names)
    p = prices.to_numpy()
    hold = [None]*(len(DATES)-1)
    btc = bars("BTCUSDT").loc[FIRST:END,["open"]].to_numpy()
    rows = dict(equal=measure(p,[np.ones(n)/n]+hold),btc=measure(btc,[np.ones(1)]+hold),
                cash=measure(p,[None]*len(DATES)))
    for rule,w in weights.items():
        if w is None:
            continue
        row = measure(p,w.to_numpy())
        row["active"] = int((w.sum(axis=1)>0).sum())
        excess = row["weekly"]-rows["equal"]["weekly"]
        row["lower"] = lower(excess)
        row["checks"] = dict(net=row["total"]>0,stress=row["stress"]>0,dd=row["dd"]<=.12,
                             equal=row["total"]>rows["equal"]["total"],btc=row["total"]>rows["btc"]["total"],
                             interval=row["lower"]>0)
        rows[rule] = row
    for row in rows.values():
        del row["weekly"]
    return dict(symbols=list(names),ic=ic,rows=rows)


def run():
    ROOT.mkdir(exist_ok=True,parents=True)
    with execution_lock(ROOT/"study"):
        if REPORT.exists():
            return read(REPORT)
        download()
        funding = rates()
        dev = compare(EXPLORE,funding)
        atomic(ROOT/"development.json",dev)
        blind = compare(BLIND,funding)
        passed = [k for k in RULES if all(k in panel["rows"] and all(panel["rows"][k]["checks"].values())
                                            for panel in (dev,blind))]
        result = dict(dev=dev,blind=blind,passed=passed,audit=audit(),funding=len(funding),
                      dates=DATES.tolist()+[END])
        atomic(REPORT,result)
        return result


if __name__=="__main__":
    r = run()
    print("Research candidates",r["passed"])
    for key in ("dev","blind"):
        print(key,r[key]["ic"])
        for k,v in r[key]["rows"].items():
            print(k,*[round(v.get(m,0)*100,3) for m in ("gross","total","stress","dd","lower")])
