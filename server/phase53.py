"""Offline comparison on the exact eight Phase 52 panels."""
import hashlib
import json
import math
from .phase52 import (ROOT as PRIOR, BTC, EXTRA, NAMES, observations, calendar,
                      execution_lock, verify_cutoff, atomic, report as previous)
from .reentry53 import DESIGN, MODES, compare, failures, features

ROOT = PRIOR.parent/"phase53"
FILE = ROOT/"reentry.json"
ID = hashlib.sha256(json.dumps(DESIGN,sort_keys=True).encode()).hexdigest()


def passed(panels):
    if [p["symbol"] for p in panels]!=list(NAMES):
        raise ValueError("Incomplete cohort")
    ok = True
    for p in panels:
        times = calendar(p["symbol"])
        methods = p["methods"]
        if (p["total"]!=len(times) or p["start"]!=times[0] or not 0<p["n"]<=len(times)
                or set(methods)!=set(MODES)):
            raise ValueError("Incomplete replay")
        for mode in MODES[1:]:
            errors = failures(methods["base"],methods[mode],p["n"]/p["total"])
            if errors!=methods[mode]["failures"]:
                raise ValueError("Decision mismatch")
            if mode=="confirmed" and errors:
                ok = False
    return ok


def report():
    data = json.loads(FILE.read_text())
    if data["id"]!=ID or data["passed"]!=passed(data["panels"]):
        raise ValueError("Invalid report")
    return data


def run():
    verify_cutoff()
    ROOT.mkdir(exist_ok=True,parents=True)
    with execution_lock(ROOT/"study"):
        if FILE.exists():
            return report()
        prior = {p["symbol"]:p for p in previous()["panels"]}
        reference = {e:observations(BTC,e,features=features) for e in (False,True)}
        panels = []
        for symbol in NAMES:
            extra = symbol in EXTRA
            data = reference[False] if symbol==BTC else observations(symbol,extra,features=features)
            times = calendar(symbol)
            result = compare([data.get(t) if t in reference[extra] else None for t in times])
            base = result["methods"]["base"]
            old = prior[symbol]
            if result["n"]!=old["n"] or any(not math.isclose(base[k],old["scaled"][k],abs_tol=1e-9)
                    for k in ("net","stress","costs","dd","without")):
                raise ValueError("Phase 52 baseline changed "+symbol)
            panels.append(dict(symbol=symbol,start=times[0],**result))
        atomic(FILE,dict(id=ID,panels=panels,passed=passed(panels)))
        return report()


if __name__=="__main__":
    print("Passed across all assets",run()["passed"])
