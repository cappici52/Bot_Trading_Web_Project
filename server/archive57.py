"""Registered historical panels. No access to sealed dates or order services."""
import hashlib
import json

import httpx
import pandas as pd

from .archive56 import (BTC, DEV, TEST, PREVIOUS, DAY, END, SPLIT, START, ID as PRIOR_ID,
                        ROOT as PRIOR, atomic, execution_lock, get, parse, verify_cutoff)

ROOT = PRIOR.parent / "phase57"
EARLY = tuple(s+"USDT" for s in "ETH BNB XRP LTC BCH TRX NEO ETC ADA XLM LINK BAT".split())
NEW = tuple(s+"USDT" for s in """
ALICE AUDIO ATA BAND BEL C98 CELO CHZ COTI CTSI DENT DODO
FET GALA HOT ICP IOST MINA MTL ONT SAND STORJ RVN RIF
""".split())
WINDOWS = {
    "early": (EARLY, 1577836800000, START),
    "screen": (NEW, 1640995200000, SPLIT),
    "check": (NEW, SPLIT, END),
}
RULES = ("revert", "breakout")
STATES = ("any", "up", "flat", "down")
PLAN = dict(prior=PRIOR_ID, windows=WINDOWS, rules=RULES, states=STATES,
            regime="BTC Sunday 28d return strictly above +5%, within +/-5%, below -5%",
            gates="Phase56 on each window, unfiltered matched to regime, retain calendar cash weeks",
            tail=.05/48, version=1)
RAW = json.dumps(PLAN, sort_keys=True)
ID = hashlib.sha256(RAW.encode()).hexdigest()


def register():
    verify_cutoff()
    if len(set(NEW)) != 24 or set(NEW).intersection(DEV+TEST+PREVIOUS+EARLY):
        raise ValueError("Invalid expansion panel")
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
        for key, (assets, start, end) in WINDOWS.items():
            folder = ROOT/key
            folder.mkdir(exist_ok=True)
            first = start-71*DAY
            for symbol in (BTC, *assets):
                path = folder/(symbol+".json")
                if path.exists():
                    continue
                raw = get(client, "klines", symbol=symbol, interval="1d",
                          startTime=first, endTime=end-1, limit=1000)
                rows = [parse(r, first, end) for r in raw if float(r[7]) > 0]
                if not rows:
                    print(key, symbol, "unavailable", flush=True)
                    continue
                atomic(path, rows)
                print(key, symbol, len(rows), flush=True)


def history(key, symbol):
    assets, start, end = WINDOWS[key]
    if symbol not in (BTC, *assets):
        raise ValueError("Outside panel")
    rows = json.loads((ROOT/key/(symbol+".json")).read_text())
    frame = pd.DataFrame(rows, columns="t open high low close volume buy".split()).set_index("t")
    idx = frame.index
    if (frame.empty or not idx.is_unique or not idx.is_monotonic_increasing
            or idx.min() < start-71*DAY or idx.max() >= end or (idx % DAY).any()):
        raise ValueError("Invalid history")
    return frame


if __name__ == "__main__":
    download()
