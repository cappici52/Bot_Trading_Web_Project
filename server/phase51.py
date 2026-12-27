"""Fixed historical evaluation. No paper or live order path."""
import hashlib
import json
from .archive51 import ROOT, DESIGN, MODES, BTC, EXTRA, register, verify_cutoff, execution_lock
from .panel51 import SYMBOLS, panel, dates
from .score51 import evaluate, failures, TAIL
from .meta_history import atomic

FILE = ROOT/"transfer.json"
FINGERPRINT = hashlib.sha256(json.dumps(DESIGN,sort_keys=True).encode()).hexdigest()


def qualify(panels):
    if [p["symbol"] for p in panels]!=list((*SYMBOLS,*EXTRA)):
        raise ValueError("Incomplete cohort")
    passed = set(MODES)
    for p in panels:
        extra = p["symbol"] in EXTRA
        if (p["extra"]!=extra or p["total"]!=len(dates(extra)) or not 0<p["n"]<=p["total"]
                or set(p["methods"])!=set(MODES)):
            raise ValueError("Invalid panel")
        for key,row in p["methods"].items():
            errors = failures(row,p["own"],p["n"]/p["total"],extra,row["bounds"])
            if row["failures"]!=errors:
                raise ValueError("Invalid decision")
            if errors:
                passed.discard(key)
    return sorted(passed)


def report():
    data = json.loads(FILE.read_text())
    if data["protocol"]!=FINGERPRINT or data["eligible"]!=qualify(data["panels"]):
        raise ValueError("Invalid report")
    return data


def run():
    verify_cutoff()
    register()
    with execution_lock(ROOT/"replay"):
        if FILE.exists():
            return report()
        panels = []
        for extra,names in ((False,SYMBOLS),(True,EXTRA)):
            reference = panel(BTC,extra)
            for symbol in names:
                rows = reference if symbol==BTC else panel(symbol,extra)
                panels.append(evaluate(symbol,rows,reference,extra))
        atomic(FILE,dict(protocol=FINGERPRINT,panels=panels,tail=TAIL,eligible=qualify(panels)))
        return report()


if __name__=="__main__":
    print("Eligible for separate paper review",run()["eligible"])
