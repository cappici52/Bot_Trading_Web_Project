"""Shared capital swing exit comparison. Historical research only."""
import json
from collections import Counter

import numpy as np
import pandas as pd

from . import archive73
from .exits73 import RULES, TERM, CAPITAL, WEIGHT, prepare, simulate
from .phase72 import START, SPLIT, END, DAY, archive61, atomic, execution_lock
from .patterns71 import net

ROOT = archive73.ROOT
FILE = ROOT/"results.json"
PLAN = dict(version=1, windows=archive73.WINDOWS, dates=[START,SPLIT,END],
            assets=list(archive61.SYMBOLS), rule="Phase72 pullback-volume, fixed 7d slots per symbol",
            exits=list(RULES), details="3%/5% stop or 3 hourly ATR14; TP10; SL5/TP10; 5% trail immediately or after +5% with SL5",
            capital=CAPITAL, weight=WEIGHT, cost="0.1% fee + 0.05% slip each side, stress x1.5",
            selection="highest development stressed portfolio return excluding hold; ties in order",
            gates="dev and test: 50 trades, 20 dates, halves and stress positive, "
                  "DD<=30%, paired stressed daily log growth lower bounds vs cash and hold, "
                  "14d circular blocks 20000 draws .05/28; extra quarters diagnostic")
PLAN = json.loads(json.dumps(PLAN))


def lower_bound(days, *, comparisons=28):
    start = np.random.default_rng(73).integers(days,size=(20000,(days+13)//14))
    width = np.minimum(14,days-np.arange(start.shape[1])*14)
    def lower(daily,ref):
        if len(daily)!=days+1 or (not np.isscalar(ref) and len(ref)!=len(daily)):
            raise ValueError("Daily observations do not match study length")
        changes = np.diff(np.log(np.asarray(daily)/ref))
        sums = np.r_[0.,np.tile(changes,2).cumsum()]
        draws = (sums[start+width]-sums[start]).sum(axis=1)
        return float(np.expm1(np.quantile(draws,.05/comparisons)))
    return lower


def mean(values):
    return float(np.mean(values)) if values else None


def attribution(log,frames):
    result = {}
    for s in frames:
        rows = [v for v in log if v["symbol"]==s]
        returns = [r["net"] for r in rows]
        peers = []
        for r in rows:
            t = r["t"]
            paired = [net(f.open.at[t+TERM]/f.open.at[t]-1)
                      for k,f in frames.items() if k!=s and t in f.index and t+TERM in f.index]
            if len(paired)==len(frames)-1 and paired:
                peers.append(float(np.mean(paired)))
        result[s] = dict(n=len(rows),wins=sum(v>0 for v in returns),avg=mean(returns),
                         win=mean([v for v in returns if v>0]),loss=mean([v for v in returns if v<0]),
                         pnl=sum(r["pnl"] for r in rows),peers=mean(peers) if len(peers)==len(rows) else None,
                         low=mean([r["low"] for r in rows]),high=mean([r["high"] for r in rows]))
    return result


def panel(frames,start,end):
    trades = prepare(frames,start,end)
    if not trades:
        raise ValueError("No eligible entries")
    lower = lower_bound((end-start)//DAY)
    scores = {}
    dates = len({t//DAY for t,_,_,_ in trades})
    for rule in RULES:
        row = simulate(trades,rule,start,end)
        stress = simulate(trades,rule,start,end,1.5)
        if rule=="hold":
            base = stress["curve"]
        cash = lower(stress["curve"],CAPITAL)
        edge = lower(stress["curve"],base)
        checks = dict(count=len(trades)>=50,dates=dates>=20,halves=min(row["halves"])>0,
                      stress=stress["net"]>0,dd=row["dd"]<=.30,cash=cash>0,edge=edge>0)
        log = row["history"]
        row.update(stress=stress["net"],cash=cash,edge=edge,wins=sum(r["net"]>0 for r in log),
                   reasons=dict(Counter(r["why"] for r in log)),assets=attribution(log,frames),
                   failed=[k for k,ok in checks.items() if not ok and (rule!="hold" or k!="edge")])
        scores[rule]=row
    btc = frames["BTCUSDT"].open.loc[start:end-1]
    coverage = {s:float(len(f.loc[start:end-1])/((end-start)//60000)) for s,f in frames.items()}
    return dict(start=start,end=end,btc=float(btc.iloc[-1]/btc.iloc[0]-1),
                coverage=coverage,n=len(trades),dates=dates,scores=scores)


def select(dev):
    return max(RULES[1:],key=lambda k:dev["scores"][k]["stress"])


def passed(dev,test):
    return [k for k in RULES[1:] if all(not p["scores"][k]["failed"] for p in (dev,test))]


def run():
    archive61.verify_cutoff()
    ROOT.mkdir(exist_ok=True,parents=True)
    with execution_lock(ROOT/"study"):
        protocol = ROOT/"protocol.json"
        if not protocol.exists():
            atomic(protocol,PLAN)
        if json.loads(protocol.read_text(encoding="utf8"))!=PLAN:
            raise ValueError("Protocol mismatch")
        if not FILE.exists():
            frames = {s:archive61.load(s) for s in archive61.SYMBOLS}
            dev = panel(frames,START,SPLIT)
            pick = select(dev)
            frozen = ROOT/"selection.json"
            if not frozen.exists():
                atomic(frozen,dict(dev=dev,pick=pick))
            if json.loads(frozen.read_text(encoding="utf8"))!=dict(dev=dev,pick=pick):
                raise ValueError("Development changed")
            test = panel(frames,SPLIT,END)
            del frames
            panels = dict(dev=dev,test=test)
            for key,window in archive73.WINDOWS.items():
                first,end = (int(pd.Timestamp(d,tz="UTC").timestamp()*1000) for d in window)
                frames = {s:archive73.load(key,s) for s in archive61.SYMBOLS}
                panels[key] = panel(frames,first+2*DAY,end)
            atomic(FILE,dict(plan=PLAN,pick=pick,passed=passed(dev,test),panels=panels))
        data = json.loads(FILE.read_text(encoding="utf8"))
        panels = data["panels"]
        if (data["plan"]!=PLAN or data["pick"]!=select(panels["dev"])
                or data["passed"]!=passed(panels["dev"],panels["test"])):
            raise ValueError("Inconsistent report")
        return data


if __name__=="__main__":
    data = run()
    public = ROOT.parents[1]/"web"/"public"
    public.mkdir(exist_ok=True,parents=True)
    atomic(public/"study73.json",data)
    print(data["pick"],data["passed"])
    for key,v in data["panels"].items():
        print(key,v["n"],v["coverage"],v["btc"])
        for k,r in v["scores"].items():
            print(k,*(round(r[m]*100,2) for m in ("net","stress","dd")),r["failed"])
