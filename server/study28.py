import numpy as np
import pandas as pd
from .history28 import ROOT, FIRST, END, BEGIN, STOP, DAY, ASSETS, load, atomic, read
from .study27 import measure, execution_lock

RESULT = ROOT/"comparison.json"


def decisions(close,dates):
    # Saturday closes are known a day before Monday execution.
    slow = close.rolling(200).mean()
    rising = slow>slow.shift(20)
    safe = close.pct_change(fill_method=None).rolling(20).std()<=.04
    trend = close>slow
    rebound = (close<=.95*close.rolling(20).mean()) & (close>close.shift(7))
    if slow.shift(20).loc[dates-2*DAY].isna().any():
        raise ValueError("Insufficient warm-up")
    return pd.DataFrame(dict(trend=trend,pause=trend & safe,
                             switch=safe & ((rising & trend)|(~rising & rebound)))).loc[dates-2*DAY]


def evaluate(x,start,end):
    dates = pd.Index(range(start,end,7*DAY))
    p = x.loc[start:end,["open"]].to_numpy()
    rules = decisions(x.close,dates)
    n = len(dates)
    rows = dict(hold=measure(p,[np.ones(1)]+[None]*(n-1)),cash=measure(p,[None]*n))
    h = rows["hold"]
    blocks = np.random.default_rng(28).integers(0,n-3,(10000,(n+3)//4))
    idx = (blocks[:,:,None]+np.arange(4)).reshape(10000,-1)[:,:n]
    for k in rules:
        w = rules[[k]].to_numpy(dtype=float)
        r = measure(p,w)
        diff = r["weekly"]-h["weekly"]
        lower = float(np.quantile(diff[idx].mean(1),.025/6))
        r.update(lower=lower,weeks=int(w.sum()),checks=dict(
            net=r["total"]>0,stress=r["stress"]>0,beat=r["total"]>h["total"],
            dd=r["dd"]<=.7*h["dd"],interval=lower>0))
        rows[k] = r
    for r in rows.values():
        del r["weekly"]
    return dict(start=start,end=end,n=n,rows=rows)


def run():
    with execution_lock(ROOT/"research"):
        if RESULT.exists():
            return read(RESULT)
        result = {}
        for early,key in [(False,"dev"),(True,"early")]:
            start,end = (BEGIN,STOP) if early else (FIRST,END)
            result[key] = {s:evaluate(load(s,early),start,end) for s in ASSETS}
            if not early:
                atomic(ROOT/"development.json",result)
        result["passed"] = [m for m in ("trend","pause","switch") if all(
            all(result[k]["BTCUSDT"]["rows"][m]["checks"].values()) for k in ("dev","early"))]
        atomic(RESULT,result)
        return result


if __name__=="__main__":
    r = run()
    print(r["passed"])
    for k in ("dev","early"):
        for s,v in r[k].items():
            print(k,s,[(m,round(x["total"]*100,2),round(x["dd"]*100,2)) for m,x in v["rows"].items()])
