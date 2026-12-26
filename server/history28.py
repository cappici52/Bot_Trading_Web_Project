"""Research history only. Earlier test precedes Phase 13 and later protected windows."""
import pandas as pd
import httpx
from .sources27 import ROOT as PRIOR, EXPLORE, DAY, parse, get, atomic, read, FIRST, END, verify_cutoff

ROOT = PRIOR.parent/"phase28"
ASSETS = ("BTCUSDT","ETHUSDT")
WARM, BEGIN, STOP = [int(pd.Timestamp(d,tz="UTC").timestamp()*1000)
                     for d in ("2018-02-09","2018-09-24","2020-10-26")]


def load(symbol,early):
    if symbol not in ASSETS or symbol not in EXPLORE:
        raise ValueError("Outside panel")
    verify_cutoff()
    start,end = (WARM,STOP) if early else (FIRST-221*DAY,END)
    path = ROOT/(symbol+("-early" if early else "-dev221")+".json")
    if path.exists():
        x = pd.DataFrame(read(path),columns="t open high low close volume buy".split()).set_index("t")
    else:
        rows = []
        ROOT.mkdir(parents=True,exist_ok=True)
        with httpx.Client(timeout=25) as c:
            for lo in range(start,end+DAY,1000*DAY):
                hi = min(end+DAY,lo+1000*DAY)
                batch = get(c,"klines",symbol=symbol,interval="1d",startTime=lo,endTime=hi-1,limit=1000)
                rows.extend(parse(r,lo,hi) for r in batch)
        x = pd.DataFrame(rows,columns="t open high low close volume buy".split()).set_index("t")
        if x.index.equals(pd.RangeIndex(start,end+DAY,DAY)):
            atomic(path,rows)
    if not x.index.equals(pd.RangeIndex(start,end+DAY,DAY)):
        raise ValueError("Incomplete daily coverage "+symbol)
    return x


if __name__=="__main__":
    for early in (False,True):
        for s in ASSETS:
            print(s,early,len(load(s,early)))
