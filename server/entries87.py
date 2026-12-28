"""Paired entry experiments on Phase 86's original historical decision clock."""
import pandas as pd

from .archive61 import load
from .replay86 import (STEP, MINUTE, WINDOWS, contexts, window, candidate, follow,
                       profit, summarize)

RULES = ("base","dip","reversal","aligned","retest","cost")


def accepts(rule,p,scan,price,closed):
    """closed starts at plan creation and excludes the current minute."""
    atr = p["atr"]
    if rule=="dip":
        return p["entry"]-.50*atr<=price<=p["entry"]-.35*atr
    if rule=="retest":
        # Break a pre-existing resistance on a completed five-minute close.
        # A later open must retest it from above and remain inside the frozen risk zone.
        return (len(closed)>=5 and (closed[4::5,3]>p["resistance"]).any()
                and p["resistance"]<=price<=p["resistance"]+.15*atr
                and price<p["targets"][0] and profit(p,price,p["targets"][1],1.)>=
                -1.25*profit(p,price,p["stop"],1.))
    if not p["zone"][0]<=price<=p["entry"]:
        return False
    if rule=="base":
        return True
    if rule=="reversal":
        return (len(closed)>=2 and closed[-2,3]<closed[-2,0]
                and closed[-1,3]>closed[-1,0] and closed[-1,3]>closed[-2,1])
    if rule=="aligned":
        return scan["higher"]
    if rule=="cost":
        return profit(p,price,p["targets"][1],1.5)>=-1.5*profit(p,price,p["stop"],1.5)
    raise ValueError("Unknown entry test")


def trial(rule,p,scans,prices,start,end):
    first = (p["created"]-start)//MINUTE
    plan = p.copy()
    def test(t,o,scan):
        if not accepts(rule,p,scan,o,prices[first:(t-start)//MINUTE]):
            return False
        if o>p["entry"]:
            # Never increase the original amount spent or loss at the frozen stop.
            factor = min(p["entry"]/o,p["risk"]/-profit(p,o,p["stop"],1.))
            plan["units"] = float(p["units"]*factor)
        return True
    return follow(plan,scans,prices,start,end,entry_test=None if rule=="base" else test)


def panel(frame,btc,start,end):
    frame = window(frame,start,end)
    prices = frame.loc[start:end-1,["open","high","low","close"]].to_numpy()
    scans = {t:dict(**candidate(c,t),atr=c["atr"],resistance=c["resistance"],
                    higher=c["tf"]["1h"] and c["tf"]["4h"])
             for t,c in contexts(frame,window(btc,start,end),start,end)}
    free = start
    records = []
    for t,p in scans.items():
        if t<free or not p["possible"]:
            continue
        outcomes = {}
        for rule in RULES:
            until,state,result = trial(rule,p,scans,prices,start,end)
            if rule=="base":
                free = max(until+MINUTE if state in ("cancel","expired") else until,t+STEP)
            outcomes[rule] = dict(state=state,result=result)
        records.append(dict(t=t,style=p["style"],outcomes=outcomes))
    base = summarize([x["outcomes"]["base"]["result"] for x in records
                      if x["outcomes"]["base"]["state"]=="closed"])
    return dict(start=start,end=end,base=base,records=records)


def run_symbol(symbol):
    frame = load(symbol)
    btc = frame if symbol=="BTCUSDT" else load("BTCUSDT")
    out = {}
    for key,dates in WINDOWS.items():
        print(symbol,key,flush=True)
        out[key] = panel(frame,btc,*(int(pd.Timestamp(d,tz="UTC").timestamp()*1000) for d in dates))
    return out
