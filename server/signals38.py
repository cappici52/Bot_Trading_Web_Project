"""Invoke only with the dedicated Phase 38 interpreter, using python -m server.signals38."""
import hashlib
from importlib.metadata import version
from types import SimpleNamespace

import numpy as np
import pandas as pd

from .contract38 import DIGEST, HOUR, ROOT, SYMBOLS, TEST, load


def learning(x):
    c = x.close
    r = c.pct_change()
    features = pd.DataFrame({f"r{k}": c.pct_change(k) for k in (1, 3, 6, 24)})
    features["vol"] = r.rolling(24).std()
    features["trend"] = c/c.ewm(span=20, adjust=False).mean()-1
    features["volume"] = x.volume/x.volume.rolling(24).mean()
    features["range"] = (x.high-x.low)/c
    return features.replace([np.inf, -np.inf], np.nan)


def train_set(x):
    # Truncate BEFORE label creation. Enter at next open and exit six hours later.
    train = x.loc[x.index < TEST]
    target = train.open.shift(-7)*.9985-train.open.shift(-1)*1.0015
    features = learning(train)
    ok = features.notna().all(axis=1) & target.notna()
    return features[ok], (target[ok] > 0).astype(int)


def native(strategy, frame, pair):
    x = frame.reset_index(drop=True).copy()
    x["date"] = pd.to_datetime(frame.index, unit="ms", utc=True)
    meta = {"pair": pair}
    for fn in (strategy.populate_indicators, strategy.populate_entry_trend, strategy.populate_exit_trend):
        x = fn(x, meta)
    return np.select([x.exit_long.eq(1), x.enter_long.eq(1)], [-1, 1], default=0)


def run():
    from freqtrade.enums import RunMode
    from freqtrade.templates.sample_strategy import SampleStrategy
    from freqtrade.freqai.prediction_models.LightGBMClassifier import LightGBMClassifier

    if version("freqtrade") != "2026.11":
        raise RuntimeError("Unexpected Freqtrade version")
    raw = (ROOT/"Strategy001.py").read_bytes()
    if hashlib.sha256(raw).hexdigest() != DIGEST:
        raise ValueError("Community strategy checksum")
    namespace = {"__name__": "reviewed_strategy001"}
    exec(compile(raw, "Strategy001.py", "exec"), namespace)
    config = dict(dry_run=True, runmode=RunMode.BACKTEST, user_data_dir=ROOT, timeframe="1h",
                  exchange=dict(pair_whitelist=[s[:-4]+"/USDT" for s in SYMBOLS]),
                  freqai=dict(enabled=True, feature_parameters={}, activate_tensorboard=False,
                              data_split_parameters=dict(test_size=0),
                              model_training_parameters=dict(n_estimators=60, num_leaves=7,
                                  learning_rate=.05, n_jobs=2, random_state=38, verbosity=-1)))
    ai = LightGBMClassifier(config)
    strategies = [SampleStrategy(config), namespace["Strategy001"](config)]
    for symbol in SYMBOLS:
        x = load(symbol)
        pair = symbol[:-4]+"/USDT"
        a, y = train_set(x)
        if y.nunique() != 2:
            raise ValueError("Incomplete training set")
        model = ai.fit(dict(train_features=a, train_labels=y.to_frame(),
                            train_weights=np.ones(len(y))), SimpleNamespace(pair=pair, data_path=ROOT))
        results = []
        for _, part in x.groupby((x.index.to_series().diff() != HOUR).cumsum()):
            predictions = model.predict_proba(learning(part).to_numpy())[:, 1]
            out = pd.DataFrame(index=part.index)
            for key, strategy in zip("BC", strategies):
                strategy.timeframe = "1h"
                out[key] = native(strategy, part, pair)
                # Recalculate the same prefix with future bars removed.
                n = len(part)//2
                if not np.array_equal(out[key].iloc[:n], native(strategy, part.iloc[:n], pair)):
                    raise ValueError("Unstable signal prefix")
            out["D"] = np.select([predictions >= .55, predictions < .45], [1, -1], default=0)
            out.iloc[:200] = 0
            results.append(out)
        signals = pd.concat(results)
        signals.to_csv(ROOT/(symbol+"-signals.csv"), index_label="t")
        print(symbol, "trained", len(y), "signals", len(signals), flush=True)


if __name__ == "__main__":
    run()
