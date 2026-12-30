"""Build verified offline paths independently as the monthly archives finish."""
from concurrent.futures import ProcessPoolExecutor
import json
import sys
import time

import numpy as np
import pandas as pd

from .archive61 import checked
from .archive113 import ROOT, TICKS, MONTHS, location, register
from .inputs111 import candle
from .meta_history import execution_lock
from .paths108 import paths, regimes, load
from .phase109 import ROOT as SOURCE, DAY, END, select
from .phase108 import jan
from .phase111 import context, FIELDS
from .plans100 import M

START = jan(2023)


def init(states):
    global _states
    _states = states


def build(symbol):
    missing = json.loads((ROOT/(symbol+".ready")).read_text())
    months = [m for m in MONTHS if m.strftime("%Y-%m") not in missing]
    calendar = pd.RangeIndex(jan(2022)+DAY, END+1, DAY)
    btc = pd.read_csv(SOURCE/"BTCUSDT.csv", index_col=0).close.reindex(calendar)
    data = dict(symbol=symbol, tick=TICKS[symbol], missing=missing, days=0,
                first=None, last=None, raw=0, unavailable=0, daily={}, rows=[])
    arrays = {}
    if months:
        frame = pd.concat([checked(location(symbol, m), m) for m in months], verify_integrity=True)
        # Daily index records when the close first becomes available.
        days = frame.close.groupby((frame.index//DAY+1)*DAY).agg(["last", "size"])
        close = days.loc[days["size"] == 1440, "last"]
        daily = context(close.reindex(calendar), btc)
        dates = close.loc[(close.index > START) & (close.index <= END)]
        if len(dates):
            data.update(days=len(dates), first=int(dates.index.min()-DAY), last=int(dates.index.max()-DAY))
        data["daily"] = {str(i): float(v) for i, v in close.items()}
        events = paths(frame, TICKS[symbol], _states)
        for year in range(2023, 2026):
            for row in select(events, 0, jan(year), min(END, jan(year+1))):
                data["raw"] += 1
                at = row["start"]
                cut = at//DAY*DAY
                bar = candle(frame, at)
                if not bar or cut not in daily.index:
                    data["unavailable"] += 1
                    continue
                features = dict(bar, **daily.loc[cut].to_dict())
                arrays[str(len(data["rows"]))] = row.pop("marks")
                data["rows"].append(dict(row, symbol=symbol, x=[features[k] for k in FIELDS]))
    tmp = ROOT/(symbol+".tmp.npz")
    np.savez_compressed(tmp, **arrays, meta=json.dumps(data, allow_nan=False))
    tmp.replace(ROOT/(symbol+".npz"))
    return symbol


def run(wait=False):
    register()
    with execution_lock(ROOT/"inputs"):
        states = regimes(load("BTCUSDT"))
        with ProcessPoolExecutor(2, initializer=init, initargs=(states,)) as pool:
            while True:
                todo = [s for s in TICKS if not (ROOT/(s+".npz")).exists()]
                if not todo:
                    return
                ready = [s for s in todo if (ROOT/(s+".ready")).exists()]
                if not ready:
                    if not wait:
                        raise ValueError("Finish server.archive113 first")
                    time.sleep(8)
                    continue
                for s in pool.map(build, ready):
                    print(s, flush=True)


if __name__ == "__main__":
    run("--wait" in sys.argv)
