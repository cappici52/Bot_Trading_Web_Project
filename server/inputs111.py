"""Extract pre-entry features from verified local minute archives."""
from concurrent.futures import ProcessPoolExecutor
from functools import lru_cache

import numpy as np
import pandas as pd

from .archive61 import checked
from .archive108 import location
from .meta_history import atomic, execution_lock
from .phase109 import DEV, ROOT, FIRST, END, DAY, inputs, select
from .plans100 import M

CACHE = ROOT.parent / "phase111"


def candle(frame, at):
    # Require one full day before the confirming five-minute bar.
    prior = frame.loc[at-DAY-5*M:at-M]
    if not np.array_equal(prior.index, np.arange(at-DAY-5*M, at, M)):
        return None
    bar, history = prior.iloc[-5:], prior.iloc[:-5]
    high, low = bar.high.max(), bar.low.min()
    resistance, support = history.high.max(), history.low.min()
    close = bar.close.iloc[-1]
    volume = history.volume.sum()
    if high <= low or volume <= 0:
        return None
    return dict(body=(close-bar.open.iloc[0])/(high-low),
                wick=(high-max(close, bar.open.iloc[0]))/(high-low),
                volume=bar.volume.sum()*288/volume,
                support=close/support-1, resistance=resistance/close-1)


def extract(job, destination=CACHE):
    symbol, times = job

    @lru_cache(maxsize=2)
    def month(date):
        path = location(symbol, date)
        return checked(path, date) if path.exists() else pd.DataFrame()

    output = {}
    for at in sorted(times):
        first, last = [pd.Timestamp(t, unit="ms", tz="UTC").normalize().replace(day=1)
                       for t in (at-DAY-5*M, at-M)]
        frame = month(first) if first == last else pd.concat([month(first), month(last)])
        output[str(at)] = candle(frame, at) if not frame.empty else None
    atomic(destination / (symbol+".json"), output)
    return symbol


def run():
    CACHE.mkdir(exist_ok=True, parents=True)
    with execution_lock(CACHE / "inputs"):
        _, rows, _ = inputs(DEV)
        sample = select(rows, 0, FIRST, END)
        jobs = [(s, {r["start"] for r in sample if r["symbol"] == s}) for s in DEV]
        with ProcessPoolExecutor(3) as pool:
            for symbol in pool.map(extract, jobs):
                print(symbol, flush=True)


if __name__ == "__main__":
    run()
