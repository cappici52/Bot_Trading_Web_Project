"""Offline comparison of Phase 56 rules across markets. No model selection or orders."""
import json
import numpy as np

from .archive57 import (ROOT, ID, RAW, RULES, STATES, WINDOWS, BTC, register,
                        history, atomic, execution_lock)
from .signals56 import signals, outcomes, schedule
from .regimes57 import regimes, compare

FILE = ROOT/"results.json"


def panel(key):
    assets, start, end = WINDOWS[key]
    times = schedule(start, end)
    btc = history(key, BTC)
    states = regimes(btc, times)
    masks = {k: [] for k in ("all", *RULES)}
    normal, stress = [], []
    for symbol in assets:
        frame = history(key, symbol)
        flags = signals(frame, btc, times)
        valid, returns = outcomes(frame, times)
        for k in masks:
            masks[k].append(flags[k] & valid)
        normal.append(returns["normal"])
        stress.append(returns["stress"])
    rows = compare(states, {k: np.column_stack(m) for k, m in masks.items()},
                   np.column_stack(normal), np.column_stack(stress))
    return dict(assets=assets, rows=rows)


def passed(panels):
    return [[state, rule] for state in STATES for rule in RULES
            if all(not panels[k]["rows"][state]["scores"][rule]["failed"] for k in WINDOWS)]


def report():
    data = json.loads(FILE.read_text(encoding="utf8"))
    if (ROOT/"protocol.json").read_text(encoding="utf8") != RAW or data["id"] != ID:
        raise ValueError("Protocol mismatch")
    if data["passed"] != passed(data["panels"]):
        raise ValueError("Inconsistent results")
    return data


def run():
    register()
    with execution_lock(ROOT/"study"):
        if not FILE.exists():
            panels = {key: panel(key) for key in WINDOWS}
            atomic(FILE, dict(id=ID, panels=panels, passed=passed(panels)))
        return report()


if __name__ == "__main__":
    data = run()
    print("Passed:", data["passed"])
    for key, p in data["panels"].items():
        for state, row in p["rows"].items():
            print(key, state, row["weeks"], round(row["coverage"], 3), round(100*row["base"], 2))
            for rule, r in row["scores"].items():
                print(rule, r["n"], r["active"], r["wins"],
                      *(round(r[k]*100, 2) for k in ("net", "stress", "dd")), r["failed"])
