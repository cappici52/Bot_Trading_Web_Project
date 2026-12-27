"""Offline matched replay. Reads only the historical Phase 38 and 17/18 inputs."""
import json
from datetime import date
from .contract38 import TEST, END, HOUR, load
from .edge_history import ROOT as HISTORY, verify_cutoff
from .meta_history import atomic
from .phase46 import historical_flow
from .rules46 import DAY, trial
from .rules47 import MODES, compare

FILE = HISTORY.parent/"phase47"/"holding.json"
SPLIT = (date(2024,7,1)-date(1970,1,1)).days*DAY


def replay():
    verify_cutoff()
    frame = load("BTCUSDT")
    bars = {int(t):(float(o),float(c)) for t,o,c in frame[["open","close"]].itertuples(name=None)}
    flow = historical_flow()
    result = {}
    for name,start,end in [("early",TEST,SPLIT),("late",SPLIT,END)]:
        times = range(start+12*HOUR,end-DAY,DAY)
        result[name] = compare([trial(bars,flow,t) for t in times])
    FILE.parent.mkdir(exist_ok=True,parents=True)
    atomic(FILE,result)
    return result


def report():
    data = json.loads(FILE.read_text())
    for name in ("early","late"):
        if set(data[name]["stats"]) != set(MODES) or not data[name]["n"]:
            raise ValueError("Incomplete replay")
    return data


if __name__ == "__main__":
    replay()
