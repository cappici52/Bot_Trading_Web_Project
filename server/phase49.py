"""Historical BTC allocation report. No network calls or prospective data."""
import json
from .edge_history import ROOT as HISTORY
from .meta_history import atomic
from .phase48 import historical_panels
from .rules49 import CAPITAL, PRIMARY, WEIGHTS, compare

FILE = HISTORY.parent/"phase49"/"allocation.json"


def replay():
    data = dict(capital=CAPITAL,primary=PRIMARY,weights=list(WEIGHTS))
    for name,start,rows in historical_panels():
        data[name] = dict(start=start,**compare(rows))
    FILE.parent.mkdir(exist_ok=True,parents=True)
    atomic(FILE,data)
    return data


def report():
    data = json.loads(FILE.read_text())
    if data["capital"]!=CAPITAL or data["weights"]!=list(WEIGHTS) or data["primary"]!=PRIMARY:
        raise ValueError("Unknown allocation study")
    keys = {str(w) for w in WEIGHTS} | {"cash"}
    for name in ("early","late"):
        panel = data[name]
        if not 0<panel["n"]<=panel["total"] or set(panel["stats"])!=keys or set(panel["paths"])!=keys:
            raise ValueError("Incomplete allocations")
        if any(len(path)!=panel["total"] for path in panel["paths"].values()):
            raise ValueError("Incomplete paths")
    return data


if __name__=="__main__":
    replay()
