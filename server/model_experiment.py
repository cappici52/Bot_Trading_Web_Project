import argparse
import hashlib
import json
from datetime import UTC, datetime
from pathlib import Path

import numpy as np

from . import decisions, model_research, shadow, walkforward
from .accuracy import interval
from .decisions import WARMUP, decide, swing_frame
from .market_data.binance import SYMBOLS, candle
from .models import Settings
from .research_history import HOUR, day_start
from .runtime import execution_lock
from .shadow import COST_STRESS_BPS, MIN_CLOSED_TRADES, expectancy_interval
from .walkforward import protective_exit, score

STUDY_VERSION = "pooled-barrier-2"
HORIZON = 3
NEUTRAL_RETURN = .001
THRESHOLDS = (.25, .35, .45, .55, .65)
FAMILIES = ("pooled_logistic", "pooled_lightgbm", "ensemble")
WORKSPACE = Path(__file__).resolve().parents[1] / "data" / "ml-study"


def study_features(frame, btc, settings=None):
    if not frame.time.equals(btc.time):
        raise ValueError("Cross-asset candles must share the same UTC opening timestamps.")
    close = frame.close
    returns = close.pct_change()
    config = settings or Settings()
    friction = (2 * (config.fee_bps + config.slippage_bps) + config.spread_bps) / 10_000
    low, high = frame.low.rolling(24).min(), frame.high.rolling(24).max()
    atr = frame.atr.replace(0, np.nan)
    hour = (frame.time // HOUR) % 24
    weekday = (frame.time // (24 * HOUR) + 3) % 7
    return np.column_stack((
        returns, close.pct_change(3), close.pct_change(6), close.pct_change(24),
        frame.atr / close, returns.rolling(24).std(), close / frame.ema_50 - 1,
        frame.rsi / 100, frame.volume_ratio, frame.adx / 100, btc.close.pct_change(6),
        np.sin(hour * np.pi / 12), np.cos(hour * np.pi / 12),
        np.sin(weekday * 2 * np.pi / 7), np.cos(weekday * 2 * np.pi / 7),
        friction * close / atr, (close - low) / (high - low).replace(0, np.nan),
        (2 * close - frame.low - frame.high) / atr, close.pct_change(6) - btc.close.pct_change(6),
    ))


def barrier_labels(frame, signals, settings):
    delay = 1 + (settings.latency_ms + HOUR - 1) // HOUR
    purge = delay + HORIZON
    opening, low, high = (frame[key].to_numpy() for key in ("open", "low", "high"))
    target = np.full(len(frame), np.nan)
    for at in range(len(frame) - purge):
        if signals[at] != "BUY":
            continue
        enter = at + delay
        peak = opening[enter]
        entry = settings.fill_price(peak, "BUY")
        exit_mark = opening[at + purge]
        for i in range(enter, at + purge):
            if i - delay >= enter and signals[i - delay] == "SELL":
                exit_mark = opening[i]
                break
            protective = protective_exit(settings, entry, peak, opening[i], low[i], high[i])
            if protective:
                exit_mark = protective[0]
                break
            peak = max(peak, high[i])
        exit_price = settings.fill_price(exit_mark, "SELL")
        net = (exit_price - settings.fee(exit_price)) / (entry + settings.fee(entry)) - 1
        if abs(net) >= NEUTRAL_RETURN:
            target[at] = int(net > 0)
    return target, purge


def load_frames(path):
    raw = path.read_bytes()
    payload = json.loads(raw)
    if payload.get("source") != "Binance" or payload.get("timeframe") != "1h" or set(payload["bars"]) != set(SYMBOLS):
        raise ValueError("Use a BTC/ETH/SOL hourly history exported by server.research_history.")
    timestamps = list(range(payload["start"], payload["end"], HOUR))
    if not 2_000 <= len(timestamps) <= 730 * 24:
        raise ValueError("The study needs between 2,000 bars and 730 days per asset.")
    result = {}
    for symbol in SYMBOLS:
        bars = [candle(row[0], row[1:6], "1h") for row in payload["bars"][symbol]]
        if [bar.time for bar in bars] != timestamps:
            raise ValueError(f"Missing, duplicate or misaligned candles for {symbol}.")
        result[symbol] = swing_frame(bars)
    return result, hashlib.sha256(raw).hexdigest()


def windows(boundary, purge):
    span = boundary - WARMUP
    first, second = WARMUP + int(span * .65), WARMUP + int(span * .80)
    return ((WARMUP, first - purge), (first, second - purge), (second, boundary - purge))


def samples(matrices, targets, start, end):
    x = np.concatenate([matrices[s][start:end] for s in SYMBOLS])
    y = np.concatenate([targets[s][start:end] for s in SYMBOLS])
    valid = np.isfinite(x).all(axis=1) & np.isfinite(y)
    return x[valid], y[valid]


def predict(matrices, targets, old_targets, boundary, end, purge):
    from lightgbm import LGBMClassifier, early_stopping
    from sklearn.linear_model import LogisticRegression
    from sklearn.preprocessing import StandardScaler

    training, stopping, calibration = [samples(matrices, targets, *window) for window in windows(boundary, purge)]
    if any(len(x) < 30 or len(np.unique(y)) < 2 for x, y in (training, stopping, calibration)):
        raise ValueError("The time splits need more positive and negative technical entries.")
    x, y = training
    scaler = StandardScaler().fit(x)
    logistic = LogisticRegression(C=.25, max_iter=300, random_state=7).fit(scaler.transform(x), y)
    boost = LGBMClassifier(n_estimators=200, learning_rate=.03, max_depth=3, num_leaves=7, min_child_samples=30,
                           reg_lambda=2, n_jobs=1, deterministic=True, force_col_wise=True, random_state=7, verbosity=-1)
    boost.fit(x, y, eval_X=stopping[0], eval_y=stopping[1], callbacks=[early_stopping(20, verbose=False)])
    calibrate_x, calibrate_y = calibration

    def boost_logit(values):
        return boost.booster_.predict(values, raw_score=True, num_threads=1)

    raw_scores = {"pooled_logistic": lambda values: logistic.decision_function(scaler.transform(values)),
                  "pooled_lightgbm": boost_logit}
    result = {family: {} for family in (*FAMILIES, "legacy")}
    for family, raw in raw_scores.items():
        adjusted = LogisticRegression(C=1, max_iter=300, random_state=7).fit(
            raw(calibrate_x).reshape(-1, 1), calibrate_y)
        for symbol, matrix in matrices.items():
            view = matrix[boundary:end]
            scores = np.full(len(view), np.nan)
            valid = np.isfinite(view).all(axis=1)
            scores[valid] = adjusted.predict_proba(raw(view[valid]).reshape(-1, 1))[:, 1]
            result[family][symbol] = scores
    for symbol in SYMBOLS:
        result["ensemble"][symbol] = (result["pooled_logistic"][symbol] + result["pooled_lightgbm"][symbol]) / 2
        matrix, target, width = old_targets[symbol]
        old = model_research.fit(matrix, target, boundary, width)
        result["legacy"][symbol] = model_research.probabilities(matrix[boundary:end], old)
    return result


def portfolio(frames, signals, probabilities, threshold, start, end, settings, family, outcomes=None):
    bounded = family not in {"technical", "legacy"}
    metrics, returns = {}, []
    for symbol in SYMBOLS:
        baseline = signals[symbol]
        actions = baseline[:]
        if probabilities is not None:
            scores = probabilities[symbol]
            if family == "legacy":
                actions[start:end] = model_research.actions(scores, baseline[start:end])
            else:
                actions[start:end] = ["HOLD" if action == "BUY" and (not np.isfinite(p) or p < threshold) else action
                                      for action, p in zip(baseline[start:end], scores, strict=True)]
        report = score(frames[symbol], actions, start, end, settings, "USDT", "1h",
                       max_hold_bars=HORIZON if bounded else None)
        if outcomes is not None:
            outcomes.extend({"opened": trade["entry_time"], "pnl": trade["net_pnl"]} for trade in report["trades"])
        equity = [settings.usdt_capital, *(row["equity"] for row in report["curve"])]
        returns.append(np.diff(np.log(equity)))
        compact = model_research.compact(report)
        compact["promotion_expectancy_interval"] = expectancy_interval(report["trades"])
        metrics[symbol] = compact
    return metrics, np.mean(returns, axis=0)


def excess_lower_bound(folds, trials):
    # Resample synchronized portfolio differences in 24-hour blocks within each fold.
    rng = np.random.default_rng(54)
    totals = np.zeros(2_000)
    for values in folds:
        count = len(values)
        starts = rng.integers(count, size=(len(totals), (count + 23) // 24, 1))
        indices = ((starts + np.arange(24)) % count).reshape(len(totals), -1)[:, :count]
        totals += values[indices].sum(axis=1)
    return float(np.expm1(np.quantile(totals, .05 / trials)) * 100)


def audit_inputs(frames, settings):
    signal = {s: [decide(row, settings.strategy)[0] for row in frame.itertuples()] for s, frame in frames.items()}
    matrices = {s: study_features(frame, frames["BTCUSDT"], settings) for s, frame in frames.items()}
    meta = {s: barrier_labels(frame, signal[s], settings) for s, frame in frames.items()}
    old = {s: (model_research.features(frame), *model_research.labels(frame, settings)) for s, frame in frames.items()}
    return signal, matrices, {s: pair[0] for s, pair in meta.items()}, old, meta["BTCUSDT"][1]


def diagnostics(frames, expected, pred, threshold, start, end, width):
    diagnostics_by_asset = {}
    for symbol in SYMBOLS:
        stop = end - width
        target = expected[symbol][start:stop]
        scores = pred[symbol][:stop - start]
        trending = frames[symbol].adx.iloc[start:stop].to_numpy() >= 25
        diagnostics_by_asset[symbol] = {
            "all": model_research.classification(target, scores, threshold=threshold),
            "trending": model_research.classification(target[trending], scores[trending], threshold=threshold),
            "ranging": model_research.classification(target[~trending], scores[~trending], threshold=threshold),
        }
    return diagnostics_by_asset


def run_validation(frames, holdout, settings, previous_trials=0):
    signals, matrices, targets, old, purge = audit_inputs(frames, settings)
    edges = np.linspace(holdout // 2, holdout, 4, dtype=int)
    candidates = [(family, threshold) for family in FAMILIES for threshold in THRESHOLDS] + [("legacy", .60)]
    reports = {key: {"folds": [], "excess": [], "stressed_excess": [], "returns": [], "stress": [],
                     "closed": [], "stress_closed": []}
               for key in candidates}
    baselines = []
    stress = cost_stress(settings)
    for start, end in zip(edges[:-1], edges[1:]):
        predictions = predict(matrices, targets, old, start, end, purge)
        reference, tech = portfolio(frames, signals, None, 0, start, end, settings, "technical")
        timed, timed_tech = portfolio(frames, signals, None, 0, start, end, settings, "technical_barrier")
        _, stressed_tech = portfolio(frames, signals, None, 0, start, end, stress, "technical")
        _, stressed_timed = portfolio(frames, signals, None, 0, start, end, stress, "technical_barrier")
        baselines.append({"start": int(frames["BTCUSDT"].time.iloc[start]),
                          "end": int(frames["BTCUSDT"].time.iloc[end - 1]) + HOUR,
                          "technical": reference, "technical_barrier": timed})
        for family, threshold in candidates:
            item = reports[family, threshold]
            metrics, returns = portfolio(frames, signals, predictions[family], threshold, start, end,
                                         settings, family, item["closed"])
            _, stressed = portfolio(frames, signals, predictions[family], threshold, start, end,
                                    stress, family, item["stress_closed"])
            expected, width = (targets, purge) if family != "legacy" else (
                {s: old[s][1] for s in SYMBOLS}, old["BTCUSDT"][2])
            item["folds"].append({"assets": metrics, "classification": diagnostics(
                frames, expected, predictions[family], threshold, start, end, width)})
            item["returns"].append(returns)
            item["stress"].append(stressed)
            item["excess"].append(returns - tech)
            item["stressed_excess"].append(stressed - stressed_tech)
            if family != "legacy":
                item.setdefault("barrier_excess", []).append(returns - timed_tech)
                item.setdefault("stressed_barrier_excess", []).append(stressed - stressed_timed)

    total_trials = previous_trials + len(candidates)
    ranked = []
    for (family, threshold), item in reports.items():
        lower = excess_lower_bound(item["excess"], 2 * total_trials)
        stressed = float(sum(fold.sum() for fold in item["stressed_excess"]))
        if family != "legacy":
            lower = min(lower, excess_lower_bound(item["barrier_excess"], 2 * total_trials))
            stressed = min(stressed, float(sum(fold.sum() for fold in item["stressed_barrier_excess"])))
        trades = sum(metric["trade_count"] for fold in item["folds"] for metric in fold["assets"].values())
        net = float(np.expm1(sum(fold.sum() for fold in item["returns"])) * 100)
        stress_net = float(np.expm1(sum(fold.sum() for fold in item["stress"])) * 100)
        drawdown = max(metric["max_drawdown_pct"] for fold in item["folds"] for metric in fold["assets"].values())
        ci = interval(item["closed"])
        stress_pnl = sum(t["pnl"] for t in item["stress_closed"])
        checks = {
            "pooled": family != "legacy", "sample": trades >= MIN_CLOSED_TRADES,
            "expectancy": ci is not None and ci[0] > 0,
            "baselines": lower > 0, "net": net > 0,
            "stress": min(stressed, stress_net, stress_pnl) > 0,
            "drawdown": drawdown <= settings.max_drawdown_pct,
        }
        ranked.append({"family": family, "threshold": threshold, "excess_lower_pct": lower,
                       "checks": checks, "expectancy_ci": ci,
                       "net_return_pct": net, "stressed_net_return_pct": stress_net,
                       "stressed_excess_pct": float(np.expm1(stressed) * 100), "closed_trades": trades,
                       "worst_asset_drawdown_pct": drawdown,
                       "eligible": all(checks.values()),
                       "folds": item["folds"]})
    return {"trials": len(candidates), "trials_including_prior_attempts": total_trials,
            "validation": sorted(ranked, key=lambda row: (not row["eligible"], not row["checks"]["sample"],
                                                           -row["excess_lower_pct"])),
            "baselines": baselines}


def cost_stress(settings):
    return Settings.model_validate(settings.model_dump() | {
        "fee_bps": min(500, settings.fee_bps + COST_STRESS_BPS),
        "slippage_bps": min(500, settings.slippage_bps + COST_STRESS_BPS),
    })


def run_holdout(frames, start, settings, selected):
    signals, matrices, targets, old, purge = audit_inputs(frames, settings)
    end = len(frames["BTCUSDT"])
    family, threshold = selected["family"], selected["threshold"]
    prediction = predict(matrices, targets, old, start, end, purge)[family]
    result = {}
    for name, settings_for_run in (("normal", settings), ("higher_costs", cost_stress(settings))):
        candidate, observed = portfolio(frames, signals, prediction, threshold, start, end, settings_for_run, family)
        technical, basic = portfolio(frames, signals, None, 0, start, end, settings_for_run, "technical")
        barrier, timed = portfolio(frames, signals, None, 0, start, end, settings_for_run, "technical_barrier")
        result[name] = {"candidate": candidate, "technical": technical, "technical_barrier": barrier,
                        "excess_lower_pct": min(excess_lower_bound([observed - basic], 2),
                                                excess_lower_bound([observed - timed], 2))}
    return {"classification": diagnostics(frames, targets, prediction, threshold, start, end, purge),
            "scenarios": result}


def protocol_digest():
    from . import accuracy, models, strategies
    sources = [Path(__file__), *(Path(module.__file__) for module in
               (accuracy, models, strategies, decisions, model_research, shadow, walkforward))]
    return hashlib.sha256(b"".join(path.read_bytes() for path in sources)).hexdigest()


def journal(workspace, event, **fields):
    with (workspace / "attempts.jsonl").open("a", encoding="utf-8") as handle:
        handle.write(json.dumps({"time": datetime.now(UTC).isoformat(), "event": event, **fields}, allow_nan=False) + "\n")


def study(history, cutoff, reveal, workspace=WORKSPACE):
    from threadpoolctl import threadpool_limits

    frames, fingerprint = load_frames(history)
    times = frames["BTCUSDT"].time.to_numpy()
    start = int(np.searchsorted(times, cutoff))
    end = int(times[-1]) + HOUR
    if start < 1_500 or len(times) - start < 300 or times[start] != cutoff:
        raise ValueError("Choose a holdout boundary with 1,500 earlier bars and 300 later bars.")
    workspace.mkdir(parents=True, exist_ok=True)
    protocol = protocol_digest()
    identifier = hashlib.sha256(f"{fingerprint}:{cutoff}:{protocol}".encode()).hexdigest()[:20]
    report_file = workspace / f"{identifier}.json"
    settings = Settings()
    with execution_lock(workspace / "study.sqlite3"), threadpool_limits(limits=1):
        ledger = workspace / "attempts.jsonl"
        entries = []
        if ledger.exists():
            entries = [json.loads(line) for line in ledger.read_text(encoding="utf-8").splitlines()]
        exposed = [entry for entry in entries if entry["event"] == "holdout_opened"]
        if reveal:
            selection = json.loads(report_file.read_text(encoding="utf-8"))
            chosen = selection["selected"]
            if not chosen:
                raise ValueError("No candidate qualified on validation. The holdout remains sealed.")
            if any(cutoff < row["end"] and row["start"] < end for row in exposed):
                raise ValueError("This holdout overlaps a previously opened window in the local study ledger.")
            journal(workspace, "holdout_opened", id=identifier, start=cutoff, end=end)
            holdout = run_holdout(frames, start, settings, chosen)
            output = workspace / f"{identifier}-holdout.json"
            with output.open("x", encoding="utf-8") as handle:
                json.dump(holdout, handle, allow_nan=False, indent=2)
            return output, chosen
        if report_file.exists():
            raise ValueError("This study already ran. Open its saved validation report.")
        if any(cutoff < row["end"] and row["start"] < end for row in exposed):
            raise ValueError("This holdout overlaps a previously opened window in the local study ledger.")
        prior = sum(entry["trials"] for entry in entries if entry["event"] == "validation_started")
        journal(workspace, "validation_started", id=identifier, trials=len(FAMILIES) * len(THRESHOLDS) + 1,
                start=cutoff, end=end)
        # The validation code receives no holdout rows. The label generator cannot cross the boundary.
        results = run_validation({key: frame.iloc[:start] for key, frame in frames.items()}, start, settings, prior)
        chosen = next((row for row in results["validation"] if row["eligible"]), None)
        with report_file.open("x", encoding="utf-8") as handle:
            json.dump({"study": STUDY_VERSION, "protocol_sha256": protocol, "data_sha256": fingerprint,
                       "settings": settings.model_dump(), "selected": chosen, **results}, handle, allow_nan=False, indent=2)
        return report_file, chosen


def main():
    parser = argparse.ArgumentParser(description="Research-only pooled model comparison using closed Binance candles.")
    parser.add_argument("history", type=Path)
    parser.add_argument("--holdout-start", type=day_start, required=True)
    parser.add_argument("--reveal", action="store_true", help="Evaluate the frozen candidate once on the reserved period")
    args = parser.parse_args()
    try:
        output, selected = study(args.history, args.holdout_start, args.reveal)
    except (ValueError, OSError, ImportError) as exc:
        parser.exit(1, f"{exc}\n")
    print(f"{output}\nCandidate: {selected['family']} at {selected['threshold']}" if selected else
          f"{output}\nNo candidate qualified. Holdout sealed.")


if __name__ == "__main__":
    main()
