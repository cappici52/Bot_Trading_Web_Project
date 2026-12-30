"""Locked historical transfer check. No search, order submission or promotion."""
from datetime import datetime, timezone
import hashlib
import json
import math

import numpy as np

from .archive108 import FINAL
from .freeze112 import FOLDER, RULES, SCALES
from .inputs112 import frozen
from .meta_history import atomic, execution_lock
from .phase108 import HOLD, CAPITAL, jan, load, evaluate
from .phase109 import DEV, PUBLIC, FIRST, END, inputs, select
from .phase110 import paired
from .phase111 import prepare, drawdown


def accept(model, row):
    x = (np.asarray(row["x"])-model["mean"])/model["sd"]
    logit = float(x @ model["coef"]) + model["intercept"]
    p = model["cutoff"]
    if not math.isfinite(logit) or not 0 < p < 1:
        raise ValueError("Invalid frozen score")
    return logit >= math.log(p/(1-p))


def concentration(events, key, labels=()):
    groups = {k: dict(n=0, net=0.) for k in labels}
    for event in events:
        g = groups.setdefault(event[key], dict(n=0, net=0.))
        g["n"] += 1
        g["net"] += event["pnl"]
    positives = [g["net"] for g in groups.values() if g["net"] > 0]
    return dict(groups=groups, share=max(positives)/sum(positives) if positives else None)


def streak(events):
    count = longest = 0
    loss = worst = 0.
    for event in sorted(events, key=lambda e: (e["end"], e["symbol"])):
        if event["pnl"] < 0:
            count += 1
            loss += event["pnl"]
            longest = max(longest, count)
            worst = min(worst, loss)
        else:
            count = loss = 0
    return dict(longest=longest, worst=worst)


def replay(folds, corr, scale, filtered):
    events, returns = [], []
    growth = 1.
    annual = []
    for begin, end, base, kept in folds:
        def capture(row, units, pnl):
            month = datetime.fromtimestamp((row["end"]-1)/1000, timezone.utc).strftime("%Y-%m")
            events.append(dict(symbol=row["symbol"], end=row["end"], month=month,
                               pnl=float(pnl*growth)))

        stats, daily = evaluate(kept if filtered else base, corr, begin, end, scale, on_fill=capture)
        returns.extend(daily)
        growth *= 1+stats["net"]
        annual.append(stats["net"])
    net = growth-1
    if not math.isclose(math.fsum(e["pnl"] for e in events), net*CAPITAL, abs_tol=1e-6):
        raise ValueError("Unreconciled portfolio")
    result = dict(n=len(events), wins=sum(e["pnl"] > 0 for e in events), net=net,
                  dd=drawdown(returns), annual=annual, **streak(events))
    return result, returns, events


def checks(results, ci, coins, months):
    return dict(minimum=results[0]["filtered"]["n"] >= RULES["minTrades"],
                double=next(r for r in results if r["scale"] == 2)["filtered"]["net"] > 0,
                advantage=ci[0] > 0,
                coins=coins is not None and coins <= RULES["maxShare"],
                months=months is not None and months <= RULES["maxShare"])


def study(models, cross):
    if cross:
        rows, corr, _ = load(FINAL)
        raw = select(rows, 0, HOLD, END)
        complete = prepare(raw, FINAL, FOLDER, FOLDER)
    else:
        _, rows, corr = inputs(DEV)
        raw = select(rows, 0, FIRST, END)
        complete = prepare(raw)
    if len(raw) != len(complete):
        raise ValueError("Missing entry features")
    folds = []
    for year in range(2024 if cross else 2023, 2026):
        begin = max(jan(year), HOLD) if cross else jan(year)
        end = min(jan(year+1), END)
        base = select(complete, 0, begin, end)
        kept = [r for r in base if accept(models[str(year)], r)]
        folds.append((begin, end, base, kept))
    results = []
    for scale in SCALES:
        baseline, a, _ = replay(folds, corr, scale, False)
        filtered, b, events = replay(folds, corr, scale, True)
        results.append(dict(scale=scale, base=baseline, filtered=filtered))
        if scale == 1:
            ci = paired(a, b)
            coins = concentration(events, "symbol", FINAL if cross else DEV)
            months = concentration(events, "month")
    return dict(results=results, ci=ci, coins=coins, months=months,
                signals=sum(len(f[2]) for f in folds), kept=sum(len(f[3]) for f in folds),
                checks=checks(results, ci, coins["share"], months["share"]))


def run():
    lock = frozen()
    signature = hashlib.sha256(json.dumps(lock, sort_keys=True).encode()).hexdigest()
    path = FOLDER/"report.json"
    with execution_lock(FOLDER/"research"):
        if path.exists():
            report = json.loads(path.read_text())
            if report["signature"] != signature:
                raise ValueError("Frozen model changed")
        else:
            dev = study(lock["models"], False)
            prior = json.loads(PUBLIC.with_name("study111.json").read_text())["totals"]["0"]["pair"]
            for ref, key in zip(prior, ("base", "filtered")):
                actual = dev["results"][0][key]
                if actual["n"] != ref["n"] or not math.isclose(actual["net"], ref["net"], abs_tol=1e-9):
                    raise ValueError("Phase 111 replay mismatch")
            report = dict(version=1, signature=signature, dev=dev, cross=study(lock["models"], True))
            atomic(path, report)
        atomic(PUBLIC.with_name("study112.json"), report)
        print(report["cross"]["checks"])


if __name__ == "__main__":
    run()
