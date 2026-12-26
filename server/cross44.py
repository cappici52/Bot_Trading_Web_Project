"""Cross-engine audit of saved Phase 43 results using only public historical candles."""
import json
import os
import subprocess
import numpy as np

from .ledger44 import ROOT
from .phase43 import POLICIES,replay
from .regime43 import plan,source,BTC
from .protocol42 import ROOT as ARCHIVE,DAY
from .confirm19 import read

TOLERANCE = 1e-5


def bars(prices):
    start,end = int(prices.index[0]),int(prices.index[-1])
    results = {}
    for symbol in prices:
        raw = read(ARCHIVE/f"{start-210*DAY}-{end}-{symbol}.json")
        records = [r for r in raw if start<=r[0]<=end]
        if ([r[0] for r in records]!=list(prices.index) or
                not np.array_equal([r[1] for r in records],prices[symbol])):
            raise ValueError("Inconsistent underlying prices")
        results[symbol] = records
    return results


def instructions(prices,events,policy):
    result = {}
    for e in events:
        weights = e["weights"]
        if policy=="cash":
            weights = {}
        elif policy=="trend":
            weights = {BTC:1.} if e["trend"]>0 else {}
        elif policy=="btc":
            weights = {BTC:1.}
        elif policy=="basket":
            weights = dict.fromkeys(prices,1/len(prices.columns))
        result[int(prices.index.get_loc(e["at"]))] = [weights.get(s,0.) for s in prices]
    result[len(prices)-1] = [0.]*len(prices.columns)
    return result


def external(candles,jobs):
    python = ROOT/"env"/("Scripts/python.exe" if os.name=="nt" else "bin/python")
    script = ROOT.parents[1]/"research"/"backtrader44.py"
    result = subprocess.check_output([str(python),"-I",str(script)],text=True,timeout=300,
                                     input=json.dumps(dict(bars=candles,jobs=jobs),allow_nan=False))
    payload = json.loads(result)
    if payload["version"]!="1.9.78.123":
        raise ValueError("Unpinned engine")
    return payload["results"]


def compare(saved,run=external):
    prices,c,v,eth = source(saved["key"])
    events = saved["history"]
    weekly = plan(prices.index,c,v,eth)
    if len(events)!=len(weekly):
        raise ValueError("Schedule mismatch")
    changed = 0
    for current,old in zip(weekly,events):
        t = current["at"]
        # Physically remove all data not available at the decision cutoff.
        cut = t-2*DAY
        prefix = plan([t,t+DAY],c.loc[:cut],v.loc[:cut],eth.loc[:cut])[0]
        if current!=prefix or any(old[k]!=x for k,x in current.items()):
            changed += 1
    jobs,expected = [],[]
    for key in POLICIES:
        targets = instructions(prices,events,key)
        cached = next(x for x in saved["rows"] if x["key"]==key)
        for rate in (.0015,.00225):
            curve,row,_ = replay(prices,weekly,key,rate)
            gap = abs(row["net"]-cached["net" if rate==.0015 else "stress"])*10000
            if rate==.0015:
                gap = max(gap,abs(row["cost"]-cached["cost"]),abs(row["dd"]-cached["dd"])*10000)
            jobs.append(dict(targets=targets,rate=rate))
            expected.append((key,rate,curve,row["cost"],gap))
    checks = []
    for (key,rate,curve,fees,gap),actual in zip(expected,run(bars(prices),jobs),strict=True):
        observed = np.asarray(actual["curve"])
        if observed.shape!=curve.shape or not np.isfinite(observed).all():
            raise ValueError("Incomplete external equity series")
        diff = float(np.max(np.abs(curve-observed)))
        fee_diff = abs(fees-actual["fees"])
        checks.append(dict(key=key,rate=rate,marks=len(curve),error=diff,feeError=fee_diff,
                           savedError=gap,fills=actual["fills"],ok=bool(max(diff,fee_diff,gap)<=TOLERANCE)))
    return dict(weeks=len(events),changed=changed,checks=checks)
