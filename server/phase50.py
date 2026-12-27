"""Phase 50 offline report. No order or prospective portfolio access."""
import json
from .edge_history import ROOT as HISTORY
from .meta_history import atomic
from .phase48 import historical_panels
from .rules50 import BAND, CAPITAL, STEP, TARGETS, compare

FILE = HISTORY.parent/"phase50"/"dynamic.json"
RULES = dict(capital=CAPITAL,targets=TARGETS,step=STEP,band=BAND)


def replay():
    data = dict(rules=RULES)
    for name,start,rows in historical_panels():
        data[name] = dict(start=start,**compare(rows))
    FILE.parent.mkdir(exist_ok=True,parents=True)
    atomic(FILE,data)
    return data


def report():
    data = json.loads(FILE.read_text())
    if data["rules"]!=RULES:
        raise ValueError("Unknown policy")
    for name in ("early","late"):
        p = data[name]
        if (set(p["stats"])!={"dynamic","100","70","cash"} or set(p["groups"])!=set(TARGETS)
                or set(p["paths"])!={"100","70","cash"} or not 0<p["n"]<=p["total"]
                or sum(x is not None for x in p["series"])!=p["n"]
                or any(len(v)!=p["total"] for v in [p["series"],*p["paths"].values()])):
            raise ValueError("Incomplete dynamic report")
    return data


if __name__=="__main__":
    replay()
