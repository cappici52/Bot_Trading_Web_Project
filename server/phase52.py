"""One-shot retrospective stability report. No connection to a paper account."""
import json
import math
import pandas as pd

from .archive52 import ROOT, HOLDOUT, MONTHS, DESIGN, ID, register, verify_cutoff, execution_lock
from .panel51 import BTC, EXTRA, SYMBOLS, HOUR, DAY, hourly, inputs, prepare, sample, dates
from .phase51 import report as prior_report
from .risk52 import assess, evaluate, volatility
from .rules48 import simulate
from .meta_history import atomic

FILE = ROOT/"stability.json"
NAMES = (*SYMBOLS,*EXTRA,*HOLDOUT)


def calendar(symbol):
    if symbol not in HOLDOUT:
        return dates(symbol in EXTRA)
    a,b = (int(pd.Timestamp(DESIGN[k],tz="UTC").timestamp()*1000) for k in ("start","end"))
    return range(a+12*HOUR,b-DAY,DAY)


def observations(symbol,extra,*,features=None):
    if symbol in HOLDOUT:
        frame,flow = hourly(symbol,ROOT,MONTHS)
    else:
        frame,flow = inputs(symbol,extra)
    bars = {int(t):(float(o),float(c)) for t,o,c in frame[["open","close"]].itertuples(name=None)}
    hours = prepare(frame)
    times = dates(extra) if symbol==BTC else calendar(symbol)
    result = {}
    for t in times:
        row = sample(t,bars,flow,hours)
        if row is not None:
            row["vol"] = volatility(bars,t,HOUR)
            if features is not None:
                row.update(features(frame,t))
            result[t] = row
    return result


def qualify(panels):
    if [p["symbol"] for p in panels]!=list(NAMES):
        raise ValueError("Unexpected cohort")
    passed = True
    for p in panels:
        symbol = p["symbol"]
        times = calendar(symbol)
        if (p["total"]!=len(times) or p["start"]!=times[0] or not 0<p["n"]<=len(times)
                or p["validation"]!=(symbol in HOLDOUT)):
            raise ValueError("Mismatched panel")
        if p["validation"]:
            errors = assess(p["base"],p["scaled"],p["hold"],p["n"]/p["total"],p["bounds"])
            if p["failures"]!=errors:
                raise ValueError("Invalid decision")
            if errors:
                passed = False
    return passed


def report():
    data = json.loads(FILE.read_text())
    if data["id"]!=ID or data["passed"]!=qualify(data["panels"]):
        raise ValueError("Invalid stability report")
    return data


def run():
    verify_cutoff()
    register()
    with execution_lock(ROOT/"study"):
        if FILE.exists():
            return report()
        prior = {p["symbol"]:p for p in prior_report()["panels"]}
        references = {extra:observations(BTC,extra) for extra in (False,True)}
        panels = []
        for symbol in NAMES:
            extra = symbol in EXTRA
            validation = symbol in HOLDOUT
            data = references[False] if symbol==BTC else observations(symbol,extra)
            times = calendar(symbol)
            rows = [data.get(t) if t in references[extra] else None for t in times]
            hold,coin = simulate(rows,"passive")
            result = evaluate(rows,hold,coin,validation)
            if not validation:
                baseline = prior[symbol]
                if (result["n"]!=baseline["n"] or any(not math.isclose(result["base"][k],
                        baseline["methods"]["dynamic"][k],abs_tol=1e-10) for k in ("net","stress","dd"))):
                    raise ValueError("Phase 51 baseline changed")
            panels.append(dict(symbol=symbol,start=times[0],validation=validation,**result))
        atomic(FILE,dict(id=ID,passed=qualify(panels),panels=panels))
        return report()


if __name__=="__main__":
    print("Stability check passed",run()["passed"])
