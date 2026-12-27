"""Fixed historical cross-asset experiment. Public Binance daily bars only."""
import hashlib
import json

import httpx
import pandas as pd

from .archive56 import DEV, PREVIOUS, TEST, BTC, DAY, END, SPLIT, get, parse, daily
from .archive57 import (EARLY, NEW, history as cached, verify_cutoff, atomic, execution_lock)
from .samples58 import ROOT as PRIOR, ID as SOURCE

ROOT = PRIOR.parent/"phase59"
OLD = tuple(s+"USDT" for s in "ETH BNB XRP LTC TRX ETC".split())
HELD = tuple(s+"USDT" for s in """
ARB OP APT SUI SEI INJ TIA WLD LDO IMX AXS GRT ENS MASK
DYDX FLOW FXS GMT MAGIC ID BLUR JOE PENDLE RDNT
""".split())
FIRST = 1546300800000
VALID = 1672531200000
POOL = DEV+NEW
PLAN = dict(source=SOURCE, version=1, old=OLD, early=EARLY, pool=POOL, held=HELD,
            dates=[FIRST, VALID, SPLIT, END], embargo=7,
            models=["standardized logistic C=.25", "boost 60 depth 2 rate .05 min leaf 25 seed 59"],
            thresholds=[.4, .45, .5, .55, .6],
            selection="max validation compounded net, >=30 entries on >=5 weeks, otherwise skip all",
            weighting="equal total weight per active training week",
            evaluation="Phase56 gates vs all reversion entries, one-sided .05/4, exploratory only")
RAW = json.dumps(PLAN, sort_keys=True)
ID = hashlib.sha256(RAW.encode()).hexdigest()


def register():
    verify_cutoff()
    if len(set(HELD)) != 24 or set(HELD).intersection(POOL+PREVIOUS+TEST+OLD+EARLY):
        raise ValueError("Invalid held panel")
    ROOT.mkdir(parents=True, exist_ok=True)
    path = ROOT/"protocol.json"
    if not path.exists():
        with path.open("x", encoding="utf8") as out:
            out.write(RAW)
    if path.read_text(encoding="utf8") != RAW:
        raise ValueError("Protocol changed")


def download():
    register()
    with execution_lock(ROOT/"download"), httpx.Client(timeout=30) as client:
        for assets, start, end in [((BTC, *OLD), FIRST, 1577836800000), (HELD, SPLIT, END)]:
            first = start-71*DAY
            for symbol in assets:
                path = ROOT/(symbol+".json")
                if path.exists():
                    continue
                raw = get(client, "klines", symbol=symbol, interval="1d",
                          startTime=first, endTime=end-1, limit=1000)
                rows = [parse(r, first, end) for r in raw if float(r[7]) > 0]
                if not rows:
                    raise ValueError("Unavailable "+symbol)
                atomic(path, rows)
                print(symbol, len(rows), flush=True)


def read(symbol, start, end):
    rows = json.loads((ROOT/(symbol+".json")).read_text())
    frame = pd.DataFrame(rows, columns="t open high low close volume buy".split()).set_index("t")
    idx = frame.index
    if (frame.empty or not idx.is_unique or not idx.is_monotonic_increasing
            or idx.min() < start-71*DAY or idx.max() >= end or (idx % DAY).any()):
        raise ValueError("Invalid archive")
    return frame


def development(symbol):
    parts = []
    if symbol in (BTC, *OLD):
        parts.append(read(symbol, FIRST, 1577836800000))
    if symbol in (BTC, *EARLY):
        early = cached("early", symbol)
        parts.append(early.loc[1577836800000:1609459199999])
    if symbol in DEV:
        parts.append(daily(symbol).loc[:SPLIT-1])
    elif symbol in NEW:
        parts.append(cached("screen", symbol))
    return pd.concat(parts, verify_integrity=True)


if __name__ == "__main__":
    download()
