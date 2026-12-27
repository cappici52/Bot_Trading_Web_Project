"""One-shot weekly strategy screen. Only cached reports are available to the web."""
import json
import numpy as np
from .archive56 import (ROOT, DEV, TEST, BTC, RULES, START, SPLIT, END, ID, RAW,
                        register, execution_lock, history, atomic)
from .signals56 import signals, outcomes, schedule

FILE = ROOT/"results.json"


def compound(r):
    return float(np.prod(1+r)-1)


def blocks(n):
    starts = np.random.default_rng(56).integers(n, size=(10000, (n+3)//4))
    return ((starts[:, :, None]+np.arange(4)) % n).reshape(len(starts), -1)[:, :n]


def score(take, normal, stress, base, stressed_base, idx, coverage, *, tail=.05/24):
    r = np.where(take, normal, 0).mean(1)
    s = np.where(take, stress, 0).mean(1)
    wealth = np.r_[1., np.cumprod(1+r)]
    dd = float(max(1-wealth/np.maximum.accumulate(wealth)))
    first, second = map(compound, np.array_split(r, 2))
    lower, edge = (float(np.quantile(x[idx].mean(1), tail)) for x in (r, r-base))
    n = int(take.sum())
    net, costly = compound(r), compound(s)
    gates = dict(data=coverage >= .9, count=n >= 50, halves=min(first, second)>0,
                 stress=costly>0, benchmark=net>compound(base) and costly>compound(stressed_base),
                 drawdown=dd<=.30, cashCI=lower>0, edgeCI=edge>0)
    return dict(n=n, wins=int((normal[take]>0).sum()), net=net, stress=costly, dd=dd,
                first=first, second=second, lower=lower, edge=edge,
                failed=[k for k, ok in gates.items() if not ok])


def panel(held):
    assets, times = (TEST, schedule(SPLIT, END)) if held else (DEV, schedule(START, SPLIT))
    ref = history(BTC, held)
    masks = {key: [] for key in ("all", *RULES)}
    normal, stress = [], []
    for symbol in assets:
        frame = history(symbol, held)
        if frame.empty or not frame.index.is_monotonic_increasing or not frame.index.is_unique:
            raise ValueError("Missing or unordered history")
        flags = signals(frame, ref, times)
        valid, returns = outcomes(frame, times)
        for key in masks:
            masks[key].append(flags[key] & valid)
        normal.append(returns["normal"])
        stress.append(returns["stress"])
    normal, stress = np.column_stack(normal), np.column_stack(stress)
    eligible = np.column_stack(masks["all"])
    coverage = float(eligible.mean())
    base, costly = (np.where(eligible, x, 0).mean(1) for x in (normal, stress))
    idx = blocks(len(times))
    scores = {k: score(np.column_stack(m), normal, stress, base, costly, idx, coverage)
              for k, m in masks.items()}
    scores["all"]["failed"] = []
    return dict(assets=assets, weeks=len(times), coverage=coverage, scores=scores)


def candidates(dev, test):
    return [k for k in RULES if not dev["scores"][k]["failed"] and not test["scores"][k]["failed"]]


def report():
    data = json.loads(FILE.read_text(encoding="utf8"))
    if (ROOT/"protocol.json").read_text(encoding="utf8") != RAW or data["id"] != ID:
        raise ValueError("Protocol mismatch")
    if data["passed"] != candidates(data["dev"], data["test"]):
        raise ValueError("Inconsistent screen")
    return data


def run():
    register()
    with execution_lock(ROOT/"study"):
        if not FILE.exists():
            dev = panel(False)
            test = panel(True)
            atomic(FILE, dict(id=ID, dev=dev, test=test, passed=candidates(dev, test)))
        return report()


if __name__ == "__main__":
    result = run()
    print("Passed both:", result["passed"])
    for name in ("dev", "test"):
        p = result[name]
        print(name, p["weeks"], p["coverage"])
        for key, row in p["scores"].items():
            print(key, row["n"], *(round(row[k]*100, 2) for k in ("net", "stress", "dd")), row["failed"])
