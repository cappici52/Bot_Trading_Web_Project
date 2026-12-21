"""Frozen Phase 9 entry filter. Local research only, no order path."""
import hashlib
import json
import math
from collections import defaultdict
from time import time

import numpy as np

from .decisions import WARMUP, decide, swing_frame
from .market_data.binance import SYMBOLS, candle
from .loss_audit import HISTORY
from .model_experiment import WORKSPACE, cost_stress, excess_lower_bound, journal
from .models import Settings
from .research_history import HOUR, day_start
from .runtime import execution_lock
from .shadow import MIN_CLOSED_TRADES, expectancy_interval
from .strategy_audit import efficiency_actions
from .walkforward import score

FORWARD = WORKSPACE.parent / "phase9-forward.json"
OUTPUT = WORKSPACE / "phase9-entry-filter.json"
CUTOFF = day_start("2026-10-01")
START = day_start("2026-11-25")
END = day_start("2026-12-21")
BANDS = ("ADX < 25", "25 ≤ ADX < 35", "ADX ≥ 35")


def load_window(path, start, end, *, timeframe="1h"):
    raw = path.read_bytes()
    payload = json.loads(raw)
    if (payload["source"] != "Binance" or payload["timeframe"] != timeframe
            or set(payload["bars"]) != set(SYMBOLS)
            or payload["start"] != start or payload["end"] < end):
        raise ValueError("Expected the fixed Binance export")
    frames = {}
    times = list(range(start, end, {"1h":HOUR, "4h":4*HOUR}[timeframe]))
    for symbol in SYMBOLS:
        rows = payload["bars"][symbol][:len(times)]
        if [r[0] for r in rows] != times:
            raise ValueError("Incomplete hourly data")
        frames[symbol] = swing_frame([candle(r[0], r[1:6], timeframe) for r in rows])
    return frames, hashlib.sha256(raw).hexdigest()


def band(adx):
    if not math.isfinite(adx):
        return None
    return BANDS[0 if adx < 25 else 1 if adx < 35 else 2]


def signals(frame, config):
    original = [decide(row, config.strategy)[0] for row in frame.itertuples()]
    return original, efficiency_actions(frame, original, "trend_cooldown_and_cost_floor", config)


def estimate(frames, config):
    """Fit once on completed Phase 8 rule trades, in net basis points per unit invested."""
    buckets = defaultdict(list)
    for frame in frames.values():
        _, actions = signals(frame, config)
        for name, params in (("normal", config), ("stress", cost_stress(config))):
            run = score(frame, actions, WARMUP, len(frame), params, "USDT", "1h")
            for trade, buy in zip(run["trades"], run["fills"][::2]):
                # score submits after the close plus latency and fills at the next eligible open.
                index = frame.time.searchsorted(trade["entry_time"]) - 1 - int(params.latency_ms > 0)
                if actions[index] != "BUY" or buy["time"] != trade["entry_time"]:
                    raise ValueError("Unmatched entry signal")
                outlay = buy["price"] * trade["quantity"] + buy["fee"]
                buckets[band(frame.adx.iloc[index]), name].append(10000 * trade["net_pnl"] / outlay)
    result = {}
    for key in BANDS:
        row = {}
        for name in ("normal", "stress"):
            values = buckets[key, name]
            row[name] = float(np.mean(values)) if values else None
            row[name + "_count"] = len(values)
        row["allow"] = all(row[k + "_count"] >= MIN_CLOSED_TRADES and row[k] > 0
                           for k in ("normal", "stress"))
        result[key] = row
    return result


def filter_entries(actions, adx, estimates):
    return ["HOLD" if side == "BUY" and not estimates.get(band(value), {}).get("allow") else side
            for side, value in zip(actions, adx, strict=True)]


def evaluate(frames, config, estimates, trials):
    choices = {}
    for symbol, frame in frames.items():
        original, previous = signals(frame, config)
        choices[symbol] = {"original": original, "previous": previous,
                           "filtered": filter_entries(previous, frame.adx, estimates)}
    rows = {}
    reference = {}
    for name in ("original", "previous", "filtered"):
        row = {"signals": sum(c[name][WARMUP:].count("BUY") for c in choices.values())}
        for label, params in (("normal", config), ("stress", cost_stress(config))):
            trades, changes, drawdowns = [], [], []
            for symbol, frame in frames.items():
                result = score(frame, choices[symbol][name], WARMUP, len(frame), params, "USDT", "1h")
                trades.extend(result["trades"])
                drawdowns.append(result["max_drawdown_pct"])
                changes.append(np.diff(np.log([params.usdt_capital, *(p["equity"] for p in result["curve"])])))
            returns = np.mean(changes, axis=0)
            if name == "previous":
                reference[label] = returns
            ci = expectancy_interval(sorted(trades, key=lambda t: t["exit_time"]))
            row[label] = dict(closed=len(trades), net=100 * math.expm1(returns.sum()),
                              worst=max(drawdowns), interval=ci,
                              lower=excess_lower_bound([returns-reference[label]], 2*trials)
                              if name == "filtered" else None)
        rows[name] = row
    candidate = rows["filtered"]
    passed = all(r["closed"] >= MIN_CLOSED_TRADES and r["interval"] and r["interval"][0] > 0
                 and r["net"] > 0 and r["lower"] > 0
                 for r in (candidate["normal"], candidate["stress"]))
    return dict(rows=rows, passed=bool(passed), estimates=estimates, trials=trials,
                start=int(next(iter(frames.values())).time.iloc[WARMUP]),
                end=int(next(iter(frames.values())).time.iloc[-1])+HOUR)


def check_windows(training, forward, events):
    for frame in training.values():
        if len(frame) < 1500 or frame.time.iloc[-1] + HOUR != CUTOFF:
            raise ValueError("Incomplete training window")
    for frame in forward.values():
        if frame.time.iloc[0] != START or frame.time.iloc[-1] + HOUR != END or END > time()*1000:
            raise ValueError("Expected the fixed, fully closed forward window")
    first = int(next(iter(training.values())).time.iloc[0])
    for event in events:
        if event["event"] in ("validation_started", "holdout_opened"):
            if event["end"] > START and event.get("start", 0) < END:
                raise ValueError("Forward window already reserved or evaluated")
            if event["event"] == "holdout_opened" and event["end"] > first and event["start"] < CUTOFF:
                raise ValueError("Training overlaps an opened holdout")


def run():
    with execution_lock(WORKSPACE / "study.sqlite3"):
        if OUTPUT.exists():
            raise FileExistsError("Use the saved Phase 9 report")
        train, history_hash = load_window(HISTORY, day_start("2025-12-01"), CUTOFF)
        forward, forward_hash = load_window(FORWARD, START, END)
        ledger = WORKSPACE / "attempts.jsonl"
        events = [json.loads(line) for line in ledger.read_text(encoding="utf8").splitlines()] if ledger.exists() else []
        check_windows(train, forward, events)
        config = Settings()
        estimates = estimate(train, config)
        trials = 1 + sum(e.get("trials", 0) for e in events)
        journal(WORKSPACE, "validation_started", phase="entry_filter", start=START, end=END,
                trials=1, data_sha256=history_hash, forward_sha256=forward_hash, estimates=estimates)
        journal(WORKSPACE, "holdout_opened", id="phase9-forward", start=START, end=END)
        report = evaluate(forward, config, estimates, trials)
        with OUTPUT.open("x", encoding="utf8") as file:
            json.dump(report, file, indent=2, allow_nan=False)
        print(OUTPUT)


if __name__ == "__main__":
    run()
