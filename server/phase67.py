"""Offline BTC/ETH selection with matched target exposure. No planner or order writes."""
import json

import numpy as np
import pandas as pd

from . import archive61, rotation65 as base
from .phase65 import assess, bounds
from .meta_history import atomic
from .runtime import execution_lock

ROOT = base.ROOT.parent / "phase67"
BTC, ETH = base.BTC, "ETHUSDT"
PAIR = (BTC, ETH)
PLAN = dict(version=1, parent=base.ID, trend=50, momentum=30, hold=14, delay=2,
            weight=.25, rule="BTC above SMA50, strongest positive 30d return, ties BTC",
            controls="same schedule and exposure split equally, permanent split, BTC hold, cash",
            checks="positive halves and stress, DD <=30%, beat both splits under both costs, "
                   "positive stressed lower bounds vs both splits and cash, Phase65 tail")


def history(symbol):
    old = base.daily(symbol)[["open", "close"]]
    minute = archive61.load(symbol)
    groups = minute.groupby(minute.index // base.DAY * base.DAY)
    recent = groups.agg({"open": "first", "close": "last"})
    if not groups.size().eq(1440).all():
        raise ValueError("Missing intraday history")
    return pd.concat([old.loc[:recent.index[0]-1], recent], verify_integrity=True)


def allocations(close, dates):
    trend = close[BTC] > close[BTC].rolling(PLAN["trend"]).mean()
    strength = close.pct_change(PLAN["momentum"], fill_method=None)
    signals = strength.assign(trend=trend).shift(PLAN["delay"])
    w = PLAN["weight"]
    split = {s: w/2 for s in PAIR}
    plans = {"rotation": {}, "matched": {}, "constant": {},
             "btc": {dates[0]: {BTC: 1.}}, "cash": {dates[0]: {}}}
    for t in dates[:-1:PLAN["hold"]]:
        row = signals.loc[t]
        if row.isna().any():
            raise ValueError("Signal unavailable")
        winner = max(PAIR, key=lambda s: row[s])
        active = row.trend and row[winner] > 0
        plans["rotation"][t] = {winner: w} if active else {}
        plans["matched"][t] = split if active else {}
        plans["constant"][t] = split
    return plans


def panel(frames, key, *, strategy="rotation", allocate=allocations,
          controls=("matched", "constant", "cash")):
    start, end = [int(pd.Timestamp(v, tz="UTC").timestamp()*1000)
                  for v in base.WINDOWS[key][:2]]
    idx = pd.RangeIndex(start-52*base.DAY, end+base.DAY, base.DAY)
    data = {s: frames[s].reindex(idx) for s in PAIR}
    if any(not np.isfinite(x.values).all() or (x <= 0).any().any() for x in data.values()):
        raise ValueError("Missing or invalid prices")
    prices, close = [pd.DataFrame({s: data[s][col] for s in PAIR}) for col in ("open", "close")]
    prices = prices.loc[start:]
    rows, stress = {}, {}
    for name, plans in allocate(close, prices.index).items():
        row, stress[name] = assess(prices, plans)
        for h in row["history"]:
            h["weights"] = plans[h["at"]]
        rows[name] = row
    lower = bounds(len(prices)-1)
    r = rows[strategy]
    edges = {k: lower(stress[strategy], stress[k]) for k in controls}
    checks = dict(halves=min(r["first"], r["second"]) > 0, stress=r["stress"] > 0,
                  drawdown=r["drawdown"] <= .30,
                  returns=all(r[v] > rows[k][v] for v in ("net", "stress") for k in controls),
                  evidence=min(edges.values()) > 0)
    return dict(start=start, end=end, rows=rows, edges=edges,
                failed=[k for k, ok in checks.items() if not ok])


def run():
    base.verify_cutoff()
    ROOT.mkdir(exist_ok=True, parents=True)
    with execution_lock(ROOT/"study"):
        path = ROOT/"protocol.json"
        if not path.exists():
            atomic(path, PLAN)
        if json.loads(path.read_text(encoding="utf8")) != PLAN:
            raise ValueError("Protocol mismatch")
        frames = {s: history(s) for s in PAIR}
        result = {key: panel(frames, key) for key in ("dev", "test")}
        result["passed"] = all(not x["failed"] for x in result.values())
        result["plan"] = PLAN
        atomic(ROOT/"results.json", result)
        public = ROOT.parents[1]/"web"/"public"
        public.mkdir(exist_ok=True)
        atomic(public/"rotation67.json", result)
        return result


if __name__ == "__main__":
    result = run()
    for key in ("dev", "test"):
        p = result[key]
        print(key, p["failed"], p["edges"])
        for k, row in p["rows"].items():
            print(k, *(round(row[m]*100, 2) for m in ("net", "stress", "drawdown")))
