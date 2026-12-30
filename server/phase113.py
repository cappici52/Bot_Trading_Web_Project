"""Cross-asset transfer on a separate, fixed universe using Phase 112 models."""
from collections import Counter
import json

import numpy as np

from .archive113 import ROOT, TICKS, register
from .inputs112 import frozen
from .inputs113 import START
from .meta_history import atomic, execution_lock
from .phase107 import correlations
from .phase108 import jan
from .phase109 import END, DAY, PUBLIC, select
from .phase110 import paired
from .phase111 import summary
from .phase112 import accept, checks, concentration, replay, SCALES


def load_inputs():
    rows, closes, coverage = [], {}, {}
    for s, tick in TICKS.items():
        with np.load(ROOT/(s+".npz"), allow_pickle=False) as z:
            meta = json.loads(str(z["meta"]))
            if meta["symbol"] != s or meta["tick"] != tick:
                raise ValueError("Unexpected inputs")
            closes[s] = meta.pop("daily")
            entries = meta.pop("rows")
            if meta["raw"] != len(entries)+meta["unavailable"]:
                raise ValueError("Signal count mismatch")
            for i, r in enumerate(entries):
                if r["symbol"] != s or not START <= r["start"] < r["end"] <= END:
                    raise ValueError("Unexpected event")
                rows.append(dict(r, marks=z[str(i)]))
            coverage[s] = dict(meta, signals=len(entries))
    if not rows:
        raise ValueError("No historical signals available")
    return rows, correlations(closes, cache=1024), coverage


def split(rows, models):
    folds, years, rejected = [], [], []
    for year in range(2023, 2026):
        begin, end = jan(year), min(END, jan(year+1))
        base = select(rows, 0, begin, end)
        kept = []
        model = models[str(year)]
        for row in base:
            (kept if accept(model, row) else rejected).append(row)
        years.append(dict(year=year, threshold=model["cutoff"], signals=len(base), kept=len(kept)))
        folds.append((begin, end, base, kept))
    return folds, years, rejected


def gaps(events, begin, end):
    # Count whole calendar days without a close, including the boundaries.
    days = sorted({(r["end"]-1)//DAY for r in events})
    edges = [begin//DAY-1, *days, end//DAY]
    return dict(activeDays=len(days), longestIdle=max(b-a-1 for a, b in zip(edges, edges[1:])))


def study(plan):
    rows, corr, coverage = load_inputs()
    folds, years, rejected = split(rows, frozen()["models"])
    kept = [r for _, _, _, group in folds for r in group]
    if len(kept)+len(rejected) != len(rows):
        raise ValueError("Invalid fold coverage")
    results = []
    for scale in SCALES:
        base, a, baseline = replay(folds, corr, scale, False)
        filtered, b, events = replay(folds, corr, scale, True)
        results.append(dict(scale=scale, base=base, filtered=filtered))
        if scale == 1:
            ci = paired(a, b)
            # Descriptive only. The five locked Phase 112 checks stay unchanged.
            cash_ci = paired(np.zeros(len(b)), b)
            coins = concentration(events, "symbol", TICKS)
            months = concentration(events, "month")
            frequency = dict(base=gaps(baseline, START, END), filtered=gaps(events, START, END))
            counts = Counter(r["symbol"] for r in kept)
            for s in TICKS:
                coverage[s]["kept"] = counts[s]
            for item in years:
                y = str(item["year"])
                item["fills"] = sum(r["month"].startswith(y) for r in events)
    return dict(version=1, plan=plan, results=results, years=years, ci=ci, cashCI=cash_ci,
                coins=coins, months=months,
                signals=len(rows), kept=len(kept), passed=summary(kept), rejected=summary(rejected),
                coverage=coverage, frequency=frequency, days=(END-START)//DAY,
                checks=checks(results, ci, coins["share"], months["share"]))


def run():
    plan = register()
    with execution_lock(ROOT/"research"):
        path = ROOT/"report.json"
        if path.exists():
            result = json.loads(path.read_text())
            if result["plan"] != plan:
                raise ValueError("Locked study changed")
        else:
            result = study(plan)
            atomic(path, result)
        atomic(PUBLIC.with_name("study113.json"), result)
        print(result["checks"])


if __name__ == "__main__":
    run()
