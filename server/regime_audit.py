"""Phase 10. Fixed long-only regime rules, isolated from paper execution."""
import json
import math
from time import time

import numpy as np

from .decisions import WARMUP
from .entry_audit import load_window, signals
from .model_experiment import WORKSPACE, cost_stress, journal
from .models import Settings
from .research_history import HOUR, day_start
from .runtime import execution_lock
from .shadow import MIN_CLOSED_TRADES, expectancy_interval
from .strategy_audit import efficient_entry
from .walkforward import score

HISTORY = WORKSPACE.parent / "phase10-binance.json"
OUTPUT = WORKSPACE / "phase10-regimes.json"
START, END = day_start("2023-12-02"), day_start("2025-12-01")
RULES = ("up", "down", "range")
FOLD = 90 * 24
GAP = 24


def windows(size):
    first = size - 6 * FOLD
    if first < WARMUP + GAP + 1:
        raise ValueError("Insufficient training history")
    return [(a - GAP, a, a + FOLD) for a in range(first, size, FOLD)]


def regime(row):
    if row.adx < 25 or row.ema_50 == row.ema_200:
        return "range"
    return "up" if row.ema_50 > row.ema_200 else "down"


def signal(row, previous, prior_high):
    state = regime(row)
    if state == "up":
        buy = row.close > prior_high and row.macd > row.macd_signal
        sell = row.close < row.ema_20
    elif state == "down":
        buy = previous.rsi < 30 <= row.rsi and row.close > previous.close
        sell = row.close >= row.ema_20 or row.rsi < 30
    else:
        buy = previous.close < previous.bb_low and row.close >= row.bb_low and row.rsi < 45
        sell = row.close >= row.bb_mid
    return state, "SELL" if sell else "BUY" if buy else "HOLD"


def actions(frame, train_end, start, end, config):
    # Fit a separate volatility ceiling per asset. The 24h gap is excluded from fitting.
    training = frame.iloc[WARMUP:train_end]
    cap = min(.04, float((training.atr / training.close).quantile(.90)))
    rows = list(frame.iloc[start-24:end].itertuples(index=False))
    orders = {key: ["HOLD"] * end for key in RULES}
    last = dict.fromkeys(RULES)
    for i in range(24, len(rows)):
        row = rows[i]
        state, side = signal(row, rows[i-1], max(r.high for r in rows[i-24:i]))
        if side == "BUY":
            atr = row.atr / row.close
            if atr <= cap and efficient_entry(row.time, atr, last[state], config):
                last[state] = row.time
            else:
                side = "HOLD"
        for key in RULES:
            orders[key][start+i-24] = side if key == state else "SELL"
    return cap, orders


def lower_bound(differences, trials, bars_per_day=24):
    """Circular 24-hour blocks, synchronized across assets within each fold."""
    rng = np.random.default_rng(10010)
    totals = np.zeros(20_000)
    for delta in differences:
        if len(delta) % bars_per_day:
            raise ValueError("Expected full days")
        cumulative = np.cumsum(np.r_[0., delta, delta[:bars_per_day-1]])
        blocks = cumulative[bars_per_day:] - cumulative[:-bars_per_day]
        totals += rng.choice(blocks, (len(totals), len(delta)//bars_per_day)).sum(axis=1)
    return 100 * math.expm1(float(np.quantile(totals, .05/(2*trials))))


def sample(frames, plans, key, start, end, params):
    trades, returns, drawdowns = [], [], []
    for symbol, frame in frames.items():
        result = score(frame, plans[symbol][key], start, end, params, "USDT", "1h")
        trades.extend(result["trades"])
        drawdowns.append(result["max_drawdown_pct"])
        curve = [params.usdt_capital, *(p["equity"] for p in result["curve"])]
        returns.append(np.diff(np.log(curve)))
    return np.mean(returns, axis=0), trades, max(drawdowns)


def qualifies(row):
    return all(m["closed"] >= MIN_CLOSED_TRADES and m["net"] > 0 and m["lower"] > 0
               and m["interval"] is not None and m["interval"][0] > 0
               for m in (row["normal"], row["stress"]))


def evaluate(frames, trials):
    config = Settings()
    times = next(iter(frames.values())).time
    previous = {s: signals(f, config)[1] for s, f in frames.items()}
    keys = ("previous", *RULES)
    cases = {"normal": config, "stress": cost_stress(config)}
    records = {(k, c): [] for k in keys for c in cases}
    folds = []
    for fit, a, b in windows(len(times)):
        fold = dict(start=int(times.iloc[a]), end=int(times.iloc[b-1])+HOUR,
                    fit_end=int(times.iloc[fit]), caps={}, rows={k: {} for k in keys})
        plans = {}
        for s, frame in frames.items():
            fold["caps"][s], plans[s] = actions(frame, fit, a, b, config)
            plans[s]["previous"] = previous[s]
        for label, params in cases.items():
            for key in keys:
                changes, trades, dd = sample(frames, plans, key, a, b, params)
                records[key, label].append((changes, trades, dd))
                fold["rows"][key][label] = dict(net=100*math.expm1(changes.sum()), closed=len(trades))
        folds.append(fold)
    rows = {}
    for key in keys:
        row = {}
        for label in cases:
            results = records[key, label]
            trades = sorted([t for _, group, _ in results for t in group], key=lambda t: t["exit_time"])
            delta = [r[0]-ref[0] for r, ref in zip(results, records["previous", label], strict=True)]
            row[label] = dict(closed=len(trades), net=100*math.expm1(sum(r[0].sum() for r in results)),
                              worst=max(r[2] for r in results), positive=sum(int(r[0].sum()>0) for r in results),
                              interval=expectancy_interval(trades),
                              lower=lower_bound(delta, trials) if key != "previous" else None)
        row["passed"] = key != "previous" and qualifies(row)
        rows[key] = row
    return dict(folds=folds, rows=rows, trials=trials)


def reserve(events, digest):
    for event in events:
        if event.get("phase") == "phase10" or (
            event["event"] in ("validation_started", "holdout_opened") and "start" in event
            and event["start"] < END and event["end"] > START
        ):
            raise ValueError("Study window already reserved")
    trials = sum(e.get("trials", 0) for e in events) + len(RULES)
    journal(WORKSPACE, "validation_started", phase="phase10", start=START, end=END,
            trials=len(RULES), data_sha256=digest)
    return trials


def run():
    with execution_lock(WORKSPACE / "study.sqlite3"):
        if OUTPUT.exists():
            raise FileExistsError("Use the saved Phase 10 report")
        if END > time()*1000:
            raise ValueError("Expected closed hourly candles")
        frames, digest = load_window(HISTORY, START, END)
        ledger = WORKSPACE / "attempts.jsonl"
        events = [json.loads(line) for line in ledger.read_text(encoding="utf8").splitlines()] if ledger.exists() else []
        trials = reserve(events, digest)
        report = evaluate(frames, trials)
        with OUTPUT.open("x", encoding="utf8") as file:
            json.dump(report, file, allow_nan=False, indent=2)
        print(OUTPUT)


if __name__ == "__main__":
    run()
