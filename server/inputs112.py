"""Prepare only the Phase 108 cross-asset window after the development fit is locked."""
from concurrent.futures import ProcessPoolExecutor
import json

import pandas as pd

from .archive108 import FINAL, MONTHS, location
from .freeze112 import FOLDER, protocol
from .inputs109 import daily
from .inputs111 import extract
from .meta_history import execution_lock
from .phase108 import HOLD, load
from .phase109 import END, DAY, select


def frozen():
    lock = json.loads((FOLDER/"frozen.json").read_text())
    if lock["plan"] != protocol():
        raise ValueError("Changed protocol")
    return lock


def prepare_one(job):
    symbol, times = job
    if symbol not in FINAL:
        raise ValueError("Unknown test symbol")
    frames = [daily(location(symbol, m), m) for m in MONTHS
              if HOLD-62*DAY <= m.value//1_000_000 < END and location(symbol, m).exists()]
    data = pd.concat(frames, verify_integrity=True)
    extract((symbol, times), FOLDER)
    data.to_csv(FOLDER/(symbol+".csv"))
    return symbol


def run():
    frozen()
    with execution_lock(FOLDER/"research"):
        rows, _, _ = load(FINAL)
        sample = select(rows, 0, HOLD, END)
        jobs = [(s, {r["start"] for r in sample if r["symbol"] == s}) for s in FINAL]
        with ProcessPoolExecutor(3) as pool:
            for symbol in pool.map(prepare_one, jobs):
                print(symbol, flush=True)


if __name__ == "__main__":
    run()
