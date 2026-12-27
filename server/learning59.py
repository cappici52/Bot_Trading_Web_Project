"""Weekly meta-labels. Coin membership is fixed by date before observing returns."""
import numpy as np
import pandas as pd

from .archive59 import (FIRST, VALID, SPLIT, END, DAY, OLD, EARLY, DEV, POOL, BTC,
                        HELD, PLAN, cached, development, read)
from .samples58 import features, FEATURES
from .signals56 import signals, outcomes, schedule
from .phase56 import compound

PERIODS = {"train": (FIRST, VALID), "validation": (VALID, SPLIT), "test": (SPLIT, END)}


def calendar(key):
    start, end = PERIODS[key]
    # A decision is available a full day before entry. Purge before that timestamp.
    return schedule(start, end if key == "test" else end-8*DAY)


def examples(key):
    times = calendar(key)
    held = key == "test"
    assets = HELD if held else POOL
    btc = cached("check", BTC) if held else development(BTC)
    valid_count = 0
    eligible = 0
    rows = []
    indicators = {}
    for symbol in assets:
        frame = read(symbol, SPLIT, END) if held else development(symbol)
        if not held:
            frame = frame.loc[:PERIODS[key][1]-1]
        first = (FIRST if symbol in OLD else 1577836800000 if symbol in EARLY else
                 1609459200000 if symbol in DEV else 1640995200000)
        member = times >= first
        flags = signals(frame, btc, times)
        valid, returns = outcomes(frame, times)
        eligible += int(member.sum())
        valid_count += int((member & valid & flags["all"]).sum())
        indicators[symbol] = np.where(member & valid & flags["all"], flags["revert"], np.nan)
        for i in np.flatnonzero(member & valid & flags["revert"]):
            entry = int(times[i])
            net = float(returns["normal"][i])
            rows.append(dict(symbol=symbol, entry=entry, win=int(net > 0), net=net,
                             stress=float(returns["stress"][i]), **features(frame, btc, entry)))
    if not rows:
        raise ValueError("No eligible signals")
    frame = pd.DataFrame(rows).sort_values(["entry", "symbol"]).reset_index(drop=True)
    corr = pd.DataFrame(indicators).corr(min_periods=20).to_numpy()
    pairs = corr[np.triu_indices(len(corr), 1)]
    pairs = pairs[np.isfinite(pairs)]
    frame.attrs["corr"] = float(pairs.mean()) if len(pairs) else None
    return frame, valid_count/eligible


def describe(x, coverage):
    counts = x.groupby("entry").size()
    # Binary signal correlation across assets requires the zero-signal weeks too.
    return dict(n=len(x), coins=int(x.symbol.nunique()), weeks=len(counts), coverage=coverage,
                corr=x.attrs.get("corr"),
                clustered=float(counts[counts>1].sum()/len(x)), peak=int(counts.max()),
                effective=float(counts.sum()**2/(counts**2).sum()))


def weights(x):
    return len(x)/x.entry.nunique()/x.groupby("entry").entry.transform("size").to_numpy()


def select(valid, p):
    options = []
    for threshold in PLAN["thresholds"]:
        selected = valid.loc[p >= threshold]
        weekly = selected.groupby("entry").net.sum()/len(POOL)
        if len(selected) >= 30 and len(weekly) >= 5:
            options.append((compound(weekly.to_numpy()), threshold))
    return max(options)[1] if options else None


def fit(train, valid):
    from sklearn.preprocessing import StandardScaler
    from sklearn.linear_model import LogisticRegression
    from sklearn.ensemble import GradientBoostingClassifier
    from sklearn.pipeline import make_pipeline
    w = weights(train)
    logistic = make_pipeline(StandardScaler(), LogisticRegression(C=.25, max_iter=500))
    logistic.fit(train[list(FEATURES)], train.win, standardscaler__sample_weight=w,
                 logisticregression__sample_weight=w)
    boost = GradientBoostingClassifier(n_estimators=60, max_depth=2, min_samples_leaf=25,
                                       learning_rate=.05, random_state=59)
    boost.fit(train[list(FEATURES)], train.win, sample_weight=w)
    return {key: (model, select(valid, model.predict_proba(valid[list(FEATURES)])[:, 1]))
            for key, model in (("logistic", logistic), ("boost", boost))}
