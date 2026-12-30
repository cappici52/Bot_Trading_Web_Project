"""Expanding-window entry screen. Research only, never used for execution."""
import json

import numpy as np
import pandas as pd
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

from .inputs111 import CACHE
from .meta_history import atomic, execution_lock
from .phase108 import jan, evaluate
from .phase109 import DEV, ROOT, PUBLIC, FIRST, END, DAY, inputs, select
from .phase110 import paired

FIELDS = ("volume", "body", "wick", "support", "resistance", "trend", "vol", "btc")
MARGIN = .05
SIZES = (0, 3, 5)


def context(close, btc):
    # Each daily index is the time the preceding UTC day became available.
    ret = close.pct_change(fill_method=None)
    return pd.DataFrame(dict(trend=close/close.shift(7)-1, vol=ret.rolling(20).std(),
                             btc=btc/btc.shift(1)-1)).dropna()


def prepare(rows, symbols=DEV, cache=CACHE, folder=ROOT):
    calendar = pd.RangeIndex(FIRST-30*DAY, END, DAY)

    def closes(symbol):
        source = ROOT if symbol == "BTCUSDT" else folder
        return pd.read_csv(source/(symbol+".csv"), index_col=0).close.reindex(calendar)

    btc = closes("BTCUSDT")
    result = []
    for symbol in symbols:
        bars = json.loads((cache/(symbol+".json")).read_text())
        daily = context(closes(symbol), btc).to_dict("index")
        for row in rows:
            if row["symbol"] != symbol:
                continue
            at = row["start"]
            bar, day = bars[str(at)], daily.get(at//DAY*DAY)
            if bar and day:
                features = {**bar, **day}
                result.append(dict(row, x=[features[k] for k in FIELDS]))
    return result


def fit_screen(train):
    y = np.array([r["net"] > 0 for r in train])
    if len(train) < 100 or len(set(y)) < 2:
        raise ValueError("Insufficient data for entry study")
    model = make_pipeline(StandardScaler(), LogisticRegression(C=.1, max_iter=1000))
    model.fit([r["x"] for r in train], y)
    return model, float(y.mean()) + MARGIN


def screen(train, test):
    model, threshold = fit_screen(train)
    scores = model.predict_proba([r["x"] for r in test])[:, 1]
    return threshold, [dict(r, keep=bool(p >= threshold)) for r, p in zip(test, scores)]


def summary(rows):
    return dict(n=len(rows), wins=sum(int(r["net"] > 0) for r in rows),
                mean=float(np.mean([r["net"] for r in rows])) if rows else None)


def diagnostics(rows):
    features = {}
    for i, name in enumerate(FIELDS):
        def median(win):
            values = [r["x"][i] for r in rows if (r["net"] > 0) == win]
            return float(np.median(values)) if values else None
        features[name] = [median(True), median(False)]
    return dict(features=features, kept=summary([r for r in rows if r["keep"]]),
                rejected=summary([r for r in rows if not r["keep"]]))


def drawdown(returns):
    nav = np.cumprod(1 + np.asarray(returns))
    return float(np.max(1-nav/np.maximum(1, np.maximum.accumulate(nav))))


def replay(sample, corr, begin, end):
    stats, daily = evaluate(sample, corr, begin, end)
    stress, _ = evaluate(sample, corr, begin, end, 2)
    return dict(n=stats["n"], wins=stats["wins"], net=stats["net"], dd=drawdown(daily),
                double=stress["net"]), daily


def run():
    _, rows, corr = inputs(DEV)
    raw = select(rows, 0, FIRST, END)
    complete = prepare(raw)
    folds, tests = [], []
    series = {size: [[], []] for size in SIZES}
    for year in range(2023, 2026):
        begin, end = jan(year), min(jan(year+1), END)
        train = select(complete, 0, FIRST, begin)
        test = select(complete, 0, begin, end)
        threshold, scored = screen(train, test)
        tests.extend(scored)
        results = {}
        for size in SIZES:
            sample = select(scored, size, begin, end)
            pair = []
            for i, group in enumerate((sample, [r for r in sample if r["keep"]])):
                stats, daily = replay(group, corr, begin, end)
                series[size][i].extend(daily)
                pair.append(stats)
            results[str(size)] = pair
        folds.append(dict(year=year, train=len(train), threshold=threshold,
                          signals=len(scored), portfolios=results))
    totals = {}
    for size, (base, filtered) in series.items():
        def linked(i):
            records = [f["portfolios"][str(size)][i] for f in folds]
            return {"dd": drawdown(series[size][i]),
                    **{k: sum(s[k] for s in records) for k in ("n", "wins")},
                    **{k: float(np.prod([1+s[k] for s in records])-1) for k in ("net", "double")}}
        totals[str(size)] = dict(pair=[linked(0), linked(1)], ci=paired(base, filtered),
                                 **diagnostics(select(tests, size, jan(2023), END)))
    output = dict(version=1, folds=folds, totals=totals, missing=len(raw)-len(complete))
    atomic(PUBLIC.with_name("study111.json"), output)
    for size, result in totals.items():
        print(size, result["pair"], result["ci"], result["kept"], result["rejected"])
    print("Missing", output["missing"])


if __name__ == "__main__":
    with execution_lock(CACHE/"research"):
        run()
