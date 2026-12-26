"""Phase 31.5. Retrospective diagnostics only, isolated from approval and trading."""
from collections import defaultdict
from hashlib import sha256
import math
import numpy as np
import pandas as pd
from .rules31 import COST, RULES, TERM, signals, size
from .study31 import CUTS, REPORT, replay
from .swing31 import EXPLORE, BLIND, DAY, ROOT, panel, liquid
from .sources27 import atomic, execution_lock, read

OUTPUT = ROOT.parent/"phase31_5"/"diagnostics.json"
VERSION = 1


def regime(btc):
    offset = btc/btc.rolling(50).mean()-1
    return pd.Series(np.select([offset>.05,offset<-.05],["up","down"],default="range"),
                     index=btc.index).where(offset.notna())


def wider(entry,atr,equity,cash):
    p = size(entry,atr*4/3,equity,cash)
    if p:
        p["target"] = entry+3*atr
    return p


def summarize(rows):
    gross = math.fsum(r["units"]*(r["price"]-r["entry"]) for r in rows)
    cost = math.fsum(r["units"]*(r["price"]+r["entry"])*COST for r in rows)
    return dict(n=len(rows),wins=sum(int(r["profit"]>0) for r in rows),
                gross=gross,cost=cost,net=gross-cost,
                erased=sum(int(r["price"]>r["entry"] and r["profit"]<=0) for r in rows))


def reconcile(baseline,curve,folds,costs,rows):
    summary = summarize(rows)
    pairs = [(baseline["cost"],costs),(costs,summary["cost"]),
             (summary["net"],curve[-1]-10000),(baseline["net"]*10000,summary["net"]),
             (baseline["dd"],max(1-curve/np.maximum.accumulate(curve)))]
    if (baseline["n"]!=len(rows) or baseline["wins"]!=summary["wins"]
            or not np.allclose(folds,baseline["folds"],atol=1e-10,rtol=0)
            or any(not math.isclose(a,b,abs_tol=1e-8,rel_tol=1e-10) for a,b in pairs)):
        raise ValueError("Replay differs from saved Phase 31 results")
    return summary


def attribution(x,states,rows,rule):
    groups = {key:defaultdict(list) for key in ("market","symbols","exits","extension")}
    recovery = dict(stops=0,observed=0,recovered=0,target=0)
    ema = x["close"].ewm(span=20,adjust=False).mean()
    for r in rows:
        s,start,end = r["symbol"],r["start"],r["end"]
        signal = start-DAY
        state = states.loc[signal]
        if pd.isna(state):
            raise ValueError("Missing regime")
        groups["market"][state].append(r)
        groups["symbols"][s].append(r)
        extension = (x["close"].at[signal,s]-ema.at[signal,s])/((r["entry"]-r["stop"])/1.5)
        groups["extension"]["extended" if extension>=2 else "other"].append(r)
        reason = r["reason"]
        if reason=="gap":
            reason = "stop" if r["price"]<=r["stop"] else "target"
        groups["exits"][reason].append(r)
        if reason=="stop":
            recovery["stops"] += 1
            # Subsequent full bars only. Never inspect a later fold for this trade.
            expiry = start+(TERM[rule]-1)*DAY
            if expiry>end:
                recovery["observed"] += 1
                recovery["recovered"] += int(x["close"].loc[end+DAY:expiry,s].max()>=r["entry"])
                recovery["target"] += int(x["high"].loc[end+DAY:expiry,s].max()>=r["target"])
    result = {k:{name:summarize(items) for name,items in g.items()} for k,g in groups.items()}
    winners = sorted((v["net"] for v in result["symbols"].values() if v["net"]>0),reverse=True)
    result["top3"] = sum(winners[:3])/sum(winners) if winners else None
    return dict(result,recovery=recovery)


def interval(delta):
    # Paired circular blocks preserve clustered trade days and joint portfolio exposure.
    rng = np.random.default_rng(315)
    n = len(delta)
    starts = rng.integers(n,size=(5000,(n+13)//14))
    cumulative = np.r_[0.,np.cumsum(np.r_[delta,delta[:14]])]
    lengths = np.minimum(14,n-np.arange(starts.shape[1])*14)
    means = (cumulative[starts+lengths]-cumulative[starts]).sum(axis=1)/n
    return [float(q) for q in np.quantile(means,[.025,.975])]


def scenarios(x,atr,mask,rule,states,curve):
    delayed = mask.shift(fill_value=False) & liquid(x["volume"])
    for cut in CUTS[:-1]:
        delayed.loc[cut-DAY] = False
    options = dict(wider=(mask,wider),delay=(delayed,size),
                   skipDown=(mask.mul(states.ne("down"),axis=0),size))
    result = {}
    for key,(picks,sizer) in options.items():
        alt,p,folds,_,_ = replay(x,atr,picks,rule,COST,sizer=sizer)
        delta = np.diff(alt)/alt[:-1]-np.diff(curve)/curve[:-1]
        result[key] = dict(n=len(p),net=alt[-1]/10000-1,change=(alt[-1]-curve[-1])/10000,
                           dd=float(max(1-alt/np.maximum.accumulate(alt))),
                           folds=folds,mean=float(delta.mean()),ci=interval(delta))
    return result


def diagnose(x,states,base):
    atr,masks = signals(x)
    results = {}
    for k in RULES:
        curve,_,folds,costs,rows = replay(x,atr,masks[k],k,COST,all_trades=True)
        total = reconcile(base[k],curve,folds,costs,rows)
        results[k] = dict(total=total,**attribution(x,states,rows,k),
                          scenarios=scenarios(x,atr,masks[k],k,states,curve))
    return results


def run():
    OUTPUT.parent.mkdir(parents=True,exist_ok=True)
    with execution_lock(OUTPUT.parent/"audit"):
        digest = sha256(REPORT.read_bytes()).hexdigest()
        previous = read(OUTPUT)
        if previous and previous.get("source")==digest and previous.get("version")==VERSION:
            return previous
        baseline = read(REPORT)
        if tuple(baseline["cuts"])!=CUTS:
            raise ValueError("Unexpected evaluation schedule")
        dev = panel(EXPLORE)
        states = regime(dev["close"]["BTCUSDT"])
        result = dict(version=VERSION,source=digest,
                      dev=diagnose(dev,states,baseline["dev"]["rows"]),
                      repeat=diagnose(panel(BLIND),states,baseline["repeat"]["rows"]))
        atomic(OUTPUT,result)
        return result


if __name__=="__main__":
    report = run()
    for key in ("dev","repeat"):
        for rule,row in report[key].items():
            print(key,rule,row["total"],row["recovery"])
