"""Read-only paired comparisons. No strategy or broker imports for execution."""
from contextlib import closing
from datetime import date
import json
import math
import sqlite3
from statistics import fmean

import numpy as np

from . import impact34
from .archive45 import DAYS, ROOT, now_ms
from .contract38 import HOUR, load
from .edge_history import verify_cutoff, open_readonly
from .micro33 import inputs, DATA, DAY, MINUTE, SYMBOLS
from .scalp33 import measure
from .sources27 import rates

MISSING = (OSError, sqlite3.Error, ValueError, KeyError, TypeError, ArithmeticError)


def net(change, cost=.0015):
    return (1+change)*(1-cost)/(1+cost)-1


def compare(rows, key, weekly=False):
    pairs = [r for r in rows if r.get(key) is not None]
    if not pairs:
        return dict(key=key, n=0)
    kept = [r for r in pairs if r[key]]
    skipped = [r for r in pairs if not r[key]]
    def win(group):
        return fmean(r["net"] > 0 for r in group) if group else None
    def reversal(group):
        up = [r for r in group if r.get("up")]
        return [sum(r["gross"] < 0 for r in up), len(up)]
    base = fmean(r["net"] for r in pairs)
    result = dict(key=key, n=len(pairs), kept=len(kept), win=win(kept), denied=win(skipped),
                  base=base, filtered=sum(r["net"] for r in kept)/len(pairs),
                  delta=-sum(r["net"] for r in skipped)/len(pairs),
                  stress=-sum(r["stress"] for r in skipped)/len(pairs),
                  turns=reversal(kept), avoided=reversal(skipped), ci=None)
    if weekly and len(pairs) >= 40 and min(len(kept), len(skipped)) >= 5:
        # Resample contiguous calendar weeks, retaining gaps as missing.
        diffs = np.array([np.nan if r.get(key) is None else 0 if r[key] else -r["net"] for r in rows])
        starts = np.random.default_rng(45).integers(len(rows), size=(3000, math.ceil(len(rows)/4)))
        idx = ((starts[:,:,None]+np.arange(4)) % len(rows)).reshape(3000,-1)[:,:len(rows)]
        samples = diffs[idx]
        valid = samples[np.isfinite(samples).any(axis=1)]
        result["ci"] = np.quantile(np.nanmean(valid, axis=1), [.025,.975]).tolist()
    return result


def read(path):
    try:
        obj = json.loads(path.read_text())
        return obj if isinstance(obj, dict) else {}
    except MISSING:
        return {}


def settlements(series):
    result = {}
    for t, x in series.items():
        slot = t-t%(8*HOUR)
        if t-slot < 1000:
            result[slot] = None if slot in result else x
    return result


def weekly():
    verify_cutoff()
    bars = load("BTCUSDT")
    try:
        funding = settlements(rates())
    except MISSING:
        funding = {}
    fear = read(ROOT/"fear.json")
    rows = []
    for day in DAYS:
        t = (day-date(1970,1,1)).days*DAY
        entry = t+2*DAY
        change = float(bars.at[entry+7*DAY,"open"]/bars.at[entry,"open"]-1)
        row = dict(gross=change, net=net(change), stress=net(change,.00225),
                   up=bool(bars.at[t+DAY-HOUR,"close"] > bars.at[t-6*DAY,"open"]))
        index = fear.get(str(day))
        if type(index) is int and 0 <= index <= 100:
            row["fear"] = index < 75
        metrics = read(ROOT/f"{day}.json")
        for key in ("oi","ratio"):
            x = metrics.get(key)
            if type(x) in (float,int) and math.isfinite(x):
                if key == "oi" and x > -1:
                    row[key] = x > 0
                elif key == "ratio" and x > 0:
                    row[key] = x <= 1.5
        values = [funding.get(t+i*HOUR) for i in (0,8,16)]
        if all(x is not None and math.isfinite(x) for x in values):
            row["funding"] = sum(round(float(x)*1e8) for x in values) <= 30000
        rows.append(row)
    return [compare(rows,k,True) for k in ("fear","funding","oi","ratio")]


def micro(samples, at):
    rows = []
    # Decide at the signal, enter one observation later. No overlapping trades.
    for i in range(0,len(samples)-6,6):
        signal, entry, end = samples[i], samples[i+1], samples[i+6]
        if signal["segment"] != end["segment"]:
            continue
        outcome = measure(entry,end,1000)
        if not outcome:
            continue
        row = dict(net=outcome["net"]/10000,stress=outcome["stress"]/10000,
                   book=signal["book"] >= .2, spread=signal["spread"] <= 1)
        if signal["flow"] is not None:
            row["flow"] = signal["flow"] >= .2
        rows.append(row)
    latest = None
    if samples and 0 <= at-samples[-1]["at"] <= 90000:
        latest = {k:samples[-1][k] for k in ("at","book","spread","flow")}
    return dict(latest=latest, tests=[compare(rows,k) for k in ("flow","book","spread")])


def news(at):
    with closing(open_readonly(impact34.DB)) as db:
        times = [r[0] for r in db.execute(
            "SELECT DISTINCT seen FROM events WHERE kind='new' AND seen BETWEEN ? AND ? ORDER BY seen",
            (at-90*DAY,at))]
    selected = []
    for seen in times:
        if not selected or seen//MINUTE-selected[-1]//MINUTE >= 121:
            selected.append(seen)
    result = {}
    with closing(open_readonly(impact34.MARKET)) as db:
        for s in SYMBOLS:
            rows = []
            for seen in selected:
                before = impact34.window(db,s,(seen//MINUTE-60)*MINUTE,60,at)
                after = impact34.assess(db,seen,s,60,at)
                if before and after["status"] == "paired":
                    event, control = after["event"], after["control"]
                    rows.append(dict(before=net(before["change"]), after=net(event["change"]),
                                     prior=net(control["change"]),
                                     risk=event["amplitude"]-control["amplitude"]))
            result[s] = dict(n=len(rows), total=len(selected),
                             **{k:fmean(r[k] for r in rows) for k in rows[0]} if rows else {})
    return result


def report():
    at = now_ms()
    result = dict(at=at, weekly=[], markets={}, news={})
    for name, fn in [("weekly",weekly), ("news",lambda: news(at))]:
        try:
            result[name] = fn()
        except MISSING:
            pass
    for s in SYMBOLS:
        try:
            samples, _, _ = inputs(DATA,s,at)
            result["markets"][s] = micro(samples,at)
        except MISSING:
            result["markets"][s] = dict(latest=None, tests=[])
    return result
