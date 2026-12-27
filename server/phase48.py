"""Phase 48. Local historical exit comparison only."""
import json
import math
import numpy as np

from .contract38 import TEST, END, HOUR, load
from .edge_history import ROOT as HISTORY, verify_cutoff
from .meta_history import atomic
from .phase46 import historical_flow
from .phase47 import SPLIT
from .rules46 import DAY, trial
from .rules47 import simulate as reference
from .rules48 import MODES, PERIOD, TRENDS, compare

FILE = HISTORY.parent/"phase48"/"exits.json"


def prepare(frame):
    prior = frame.close.shift(1)
    true_range = np.maximum(frame.high,prior)-np.minimum(frame.low,prior)
    atr = true_range.where(frame.index.to_series().diff()==HOUR).rolling(PERIOD).mean()
    return {int(t):(float(o),float(h),float(l),float(a))
            for t,o,h,l,a in frame.assign(atr=atr)[["open","high","low","atr"]].itertuples(name=None)
            if math.isfinite(a) and a>0}


def sample(t,bars,flow,hours):
    row = trial(bars,flow,t)
    if row is None:
        return None
    try:
        # Last signal hour opens at 10 UTC. Entry at noon skips the 11 UTC bar.
        last = t-2*HOUR
        for days in TRENDS:
            row[f"trend{days}"] = bars[last][1] > bars[last-days*DAY][1]
        row.update(open=bars[t][0], end=bars[t+DAY][0], atr=hours[last][3],
                   hours=[hours[h] for h in range(t,t+DAY,HOUR)])
    except KeyError:
        return None
    return row


def historical_panels():
    verify_cutoff()
    frame = load("BTCUSDT")
    bars = {int(t):(float(o),float(c)) for t,o,c in frame[["open","close"]].itertuples(name=None)}
    flow = historical_flow()
    hours = prepare(frame)
    for name,start,end in [("early",TEST,SPLIT),("late",SPLIT,END)]:
        rows = [sample(t,bars,flow,hours) for t in range(start+12*HOUR,end-DAY,DAY)]
        yield name,start+12*HOUR,rows


def replay():
    results = {}
    for name,_,rows in historical_panels():
        panel = compare(rows)
        for key,old in (("passive","passive"),("trend7","trend")):
            baseline,_ = reference(rows,old)
            for metric in ("trades","costs","net","stress","dd"):
                if not math.isclose(baseline[metric],panel["stats"][key][metric],abs_tol=1e-10):
                    raise ValueError(f"Reference mismatch {key} {metric}")
        results[name] = panel
    FILE.parent.mkdir(exist_ok=True,parents=True)
    atomic(FILE,results)
    return results


def report():
    data = json.loads(FILE.read_text())
    for name in ("early","late"):
        if set(data[name]["stats"])!=set(MODES) or not data[name]["n"]:
            raise ValueError("Incomplete replay")
    return data


if __name__=="__main__":
    replay()
