import hashlib
import json
from dataclasses import astuple

import numpy as np

from .decisions import WARMUP, swing_frame
from .market_data.types import INTERVALS
from .walkforward import score, strategy_actions

MODEL_VERSION = "local-logistic-1"
FEATURE_VERSION = "swing-features-1"
LABEL_VERSION = "net-positive-open-to-open-1"
HORIZON = 3
FEATURES = ("return_1", "return_6", "ema_distance", "ema_slope", "rsi", "macd_relative",
            "atr_relative", "volatility", "volume_ratio", "adx")
BUY_CUTOFF = .60
SELL_CUTOFF = .45


def features(frame):
    close = frame.close
    return np.column_stack((
        close.pct_change(), close.pct_change(6), close / frame.ema_50 - 1, frame.ema_50.pct_change(5),
        frame.rsi / 100, frame.macd_histogram / close, frame.atr / close,
        close.pct_change().rolling(20).std(), frame.volume_ratio, frame.adx / 100,
    ))


def labels(frame, settings):
    opening = frame.open.to_numpy()
    delay = 1 + int(settings.latency_ms > 0)
    purge = delay + HORIZON
    result = np.full(len(opening), np.nan)
    entry = settings.fill_price(opening[delay:-HORIZON], "BUY")
    exit = settings.fill_price(opening[purge:], "SELL")
    fee = settings.fee_bps / 10_000
    result[:-purge] = exit * (1 - fee) > entry * (1 + fee)
    return result, purge


def windows(length, purge, holdout_pct):
    usable = length - purge
    holdout = usable * (100 - holdout_pct) // 100
    first = WARMUP + 105
    if holdout - first < 45 or usable - holdout < 30:
        raise ValueError("More continuous candles are required for purged ML folds.")
    edges = np.linspace(first, holdout, 4, dtype=int)
    return [(int(a), int(b)) for a, b in zip(edges, edges[1:])], holdout, usable


def fit(matrix, target, boundary, purge):
    from sklearn.linear_model import LogisticRegression
    from sklearn.preprocessing import StandardScaler

    end = boundary - purge
    calibration_start = end - max(25, (end - WARMUP) // 4)
    training = np.arange(WARMUP, calibration_start - purge)
    calibration = np.arange(calibration_start, end)
    training = training[np.isfinite(matrix[training]).all(axis=1)]
    calibration = calibration[np.isfinite(matrix[calibration]).all(axis=1)]
    if (len(training) < 45 or len(calibration) < 15 or
            len(np.unique(target[training])) < 2 or len(np.unique(target[calibration])) < 2):
        raise ValueError("Training and calibration require enough positive and negative examples.")
    scaler = StandardScaler().fit(matrix[training])
    model = LogisticRegression(max_iter=300, random_state=7)
    model.fit(scaler.transform(matrix[training]), target[training])
    logits = model.decision_function(scaler.transform(matrix[calibration])).reshape(-1, 1)
    calibrator = LogisticRegression(max_iter=300, random_state=7).fit(logits, target[calibration])
    return {"mean": scaler.mean_.tolist(), "scale": scaler.scale_.tolist(), "weights": model.coef_[0].tolist(),
            "intercept": float(model.intercept_[0]), "calibration_weight": float(calibrator.coef_[0, 0]),
            "calibration_intercept": float(calibrator.intercept_[0]),
            "last_training_row": int(training[-1]), "last_calibration_row": int(calibration[-1])}


def probabilities(matrix, model):
    normalized = (matrix - np.asarray(model["mean"])) / np.asarray(model["scale"])
    logits = normalized @ np.asarray(model["weights"]) + model["intercept"]
    calibrated = logits * model["calibration_weight"] + model["calibration_intercept"]
    return 1 / (1 + np.exp(-np.clip(calibrated, -40, 40)))


def actions(probs, baseline=None):
    return [
        "HOLD" if not np.isfinite(p) else
        "SELL" if p < SELL_CUTOFF or (baseline is not None and baseline[i] == "SELL") else
        "BUY" if p >= BUY_CUTOFF and (baseline is None or baseline[i] == "BUY") else "HOLD"
        for i, p in enumerate(probs)
    ]


def classification(target, probs, *, threshold=BUY_CUTOFF):
    from sklearn.metrics import average_precision_score, brier_score_loss, precision_score, recall_score, roc_auc_score

    mask = np.isfinite(probs) & np.isfinite(target)
    y, p = target[mask], probs[mask]
    if not len(y):
        return {"count": 0}
    both = len(np.unique(y)) == 2
    groups = np.minimum((p * 5).astype(int), 4)
    return {
        "count": len(y), "precision": precision_score(y, p >= threshold, zero_division=0),
        "recall": recall_score(y, p >= threshold, zero_division=0),
        "brier": brier_score_loss(y, p),
        "roc_auc": roc_auc_score(y, p) if both else None,
        "pr_auc": average_precision_score(y, p) if both else None,
        "calibration": [{"count": int((groups == i).sum()), "predicted": float(p[groups == i].mean()),
                         "observed": float(y[groups == i].mean())} for i in range(5) if (groups == i).any()],
    }


def compact(metrics):
    return {key: value for key, value in metrics.items() if key not in {"curve", "trades", "fills"}}


def evaluate(frame, matrix, target, model, start, end, settings, currency, timeframe):
    local = probabilities(matrix[start:end], model)
    result = classification(target[start:end], local)
    regimes = (frame.adx.iloc[start:end].to_numpy() >= 25)
    result["regimes"] = {name: classification(target[start:end][mask], local[mask])
                         for name, mask in (("trending", regimes), ("ranging", ~regimes))}
    baseline = strategy_actions(frame, "technical")
    full = np.full(len(frame), np.nan)
    full[start:end] = local
    candidates = {
        "buy_and_hold": strategy_actions(frame, "buy_and_hold"),
        "ema": strategy_actions(frame, "ema"),
        "technical": baseline,
        "ml_only": actions(full),
        "hybrid": actions(full, baseline),
    }
    simulations = {name: compact(score(frame, signal, start, end, settings, currency, timeframe,
                                       name == "buy_and_hold")) for name, signal in candidates.items()}
    return {"start": int(frame.time.iloc[start]), "end": int(frame.time.iloc[end - 1]) + INTERVALS[timeframe],
            "last_training_close": int(frame.time.iloc[model["last_training_row"]]) + INTERVALS[timeframe],
            "last_calibration_close": int(frame.time.iloc[model["last_calibration_row"]]) + INTERVALS[timeframe],
            "classification": result, "strategies": simulations}


def train(bars, settings, symbol, currency, timeframe, holdout_pct=20):
    try:
        import sklearn
        from threadpoolctl import threadpool_limits
    except ImportError as exc:
        raise ValueError("Install requirements-ml.txt to train locally.") from exc
    step = INTERVALS[timeframe]
    if not bars or any(b.time - a.time != step for a, b in zip(bars, bars[1:])):
        raise ValueError("ML requires a continuous history of closed candles.")
    with threadpool_limits(limits=1):
        frame = swing_frame(bars)
        matrix = features(frame)
        target, purge = labels(frame, settings)
        folds, holdout, end = windows(len(bars), purge, holdout_pct)
        fold_reports = []
        for a, b in folds:
            fold_model = fit(matrix, target, a, purge)
            # Omit labels whose exit would enter the next fold or final holdout.
            evaluation_target = target.copy()
            evaluation_target[max(a, b - purge):b] = np.nan
            fold_reports.append(evaluate(frame, matrix, evaluation_target, fold_model, a, b, settings, currency, timeframe))
        model = fit(matrix, target, holdout, purge)
        final = evaluate(frame, matrix, target, model, holdout, end, settings, currency, timeframe)
    fingerprint = hashlib.sha256(json.dumps([astuple(bar) for bar in bars], separators=(",", ":")).encode()).hexdigest()
    config = {"model": MODEL_VERSION, "features": FEATURE_VERSION, "label": LABEL_VERSION,
              "feature_names": list(FEATURES), "label_horizon": HORIZON, "purge": purge, "holdout_pct": holdout_pct,
              "symbol": symbol, "currency": currency, "timeframe": timeframe, "settings": settings.model_dump(),
              "training_start": bars[WARMUP].time, "dataset_start": bars[0].time,
              "dataset_end": bars[-1].time + step, "data_sha256": fingerprint, "sklearn": sklearn.__version__}
    version = hashlib.sha256(json.dumps(config, sort_keys=True).encode()).hexdigest()[:20]
    return {"version": version, "config": config, "parameters": model, "report": {"folds": fold_reports, "final": final}}


class Models:
    def __init__(self, book):
        self.db = book.db
        self.db.execute("CREATE TABLE IF NOT EXISTS model_versions ("
                        "version TEXT PRIMARY KEY, symbol TEXT NOT NULL, timeframe TEXT NOT NULL, "
                        "created_at INTEGER NOT NULL, artifact TEXT NOT NULL)")

    def store(self, artifact, now):
        config = artifact["config"]
        with self.db:
            self.db.execute("INSERT OR IGNORE INTO model_versions VALUES (?,?,?,?,?)", (
                artifact["version"], config["symbol"], config["timeframe"], now, json.dumps(artifact, allow_nan=False),
            ))

    def get(self, version):
        row = self.db.execute("SELECT artifact FROM model_versions WHERE version=?", (version,)).fetchone()
        return json.loads(row[0]) if row else None

    def list(self):
        rows = self.db.execute("SELECT version,symbol,timeframe,created_at,artifact FROM model_versions "
                               "ORDER BY created_at DESC,version LIMIT 100")
        return [{**dict(row), "artifact": json.loads(row["artifact"])} for row in rows]
