import httpx
import pandas as pd
from .history28 import ROOT as PRIOR, DAY, FIRST, END, BEGIN, STOP, atomic, read, get, parse, load
from .meta_history import now_ms

ROOT = PRIOR.parent/"phase29"
WEEK = DAY*7
TRANSFER = int(pd.Timestamp("2020-01-06",tz="UTC").timestamp()*1000)


def schedule(at,base=ROOT.parent):
    prior = [(read(base/f"phase{k}"/"protocol.json") or {}).get("release",0) for k in (19,23)]
    long = read(base/"phase15.review.json") or {}
    boundary = max(at,*prior,long.get("started",0)+90*DAY)
    start = (boundary//DAY+7-(boundary//DAY+3)%7)*DAY
    return dict(registered=at,start=start,end=start+26*WEEK,release=start+26*WEEK+DAY)


def fetch(symbol,start,end,path=None):
    if symbol not in ("BTCUSDT","BTCUSDC"):
        raise ValueError("Unsupported")
    if path and path.exists():
        rows = read(path)
    else:
        rows = []
        with httpx.Client(timeout=25) as client:
            for lo in range(start,end+DAY,1000*DAY):
                hi = min(lo+1000*DAY,end+DAY)
                batch = get(client,"klines",symbol=symbol,interval="1d",startTime=lo,endTime=hi-1,limit=1000)
                rows.extend(parse(r,lo,hi) for r in batch)
    frame = pd.DataFrame(rows,columns="t open high low close volume buy".split()).set_index("t")
    if not frame.index.equals(pd.RangeIndex(start,end+DAY,DAY)):
        raise ValueError("Missing bars "+symbol)
    if path and not path.exists():
        atomic(path,rows)
    return frame


def history(key,plan,at):
    if key=="transfer":
        return fetch("BTCUSDC",TRANSFER-221*DAY,FIRST,ROOT/"transfer.json"),TRANSFER,FIRST
    if key=="future":
        if at<plan["release"] or now_ms()<plan["release"]:
            raise ValueError("Embargo")
        return fetch("BTCUSDT",plan["start"]-221*DAY,plan["end"],ROOT/"future.json"),plan["start"],plan["end"]
    if key not in ("early","dev"):
        raise ValueError("Unknown panel")
    early = key=="early"
    start,end = (BEGIN,STOP) if early else (FIRST,END)
    return load("BTCUSDT",early),start,end


if __name__=="__main__":
    ROOT.mkdir(exist_ok=True,parents=True)
    print(len(history("transfer",{},0)[0]))
