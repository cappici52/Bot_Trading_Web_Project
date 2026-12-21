"""Phase 11. Closed multi-timeframe bars for offline research only."""
import hashlib
import json
import math
from time import time

import numpy as np
import pandas as pd

from .decisions import swing_frame
from .entry_audit import signals
from .market_data.binance import SYMBOLS, candle
from .market_data.types import INTERVALS
from .model_experiment import WORKSPACE, cost_stress, journal
from .models import Bar, Settings
from .regime_audit import lower_bound, qualifies
from .research_history import HOUR, day_start
from .runtime import execution_lock
from .shadow import expectancy_interval
from .walkforward import score

START, END = day_start("2023-03-26"), day_start("2023-12-02")
STEP = INTERVALS["15m"]
FOLD = 30 * 96
HISTORY = WORKSPACE.parent / "phase11-binance.json"
OUTPUT = WORKSPACE / "phase11-timeframes.json"
LIMITS = {"previous": None, "hold": None, "shorter": 16, "longer": 96}


def load_history(path):
    raw = path.read_bytes()
    data = json.loads(raw)
    if (data["source"] != "Binance" or data["timeframe"] != "15m" or set(data["bars"]) != set(SYMBOLS)
            or data["start"] != START or data["end"] != END or END > time()*1000):
        raise ValueError("Expected the fixed closed Binance 15m window")
    frames = {}
    expected = list(range(START, END, STEP))
    for symbol, rows in data["bars"].items():
        if [r[0] for r in rows] != expected:
            raise ValueError("Incomplete or misaligned 15m candles")
        frames[symbol] = swing_frame([candle(r[0], r[1:6], "15m") for r in rows])
    return frames, hashlib.sha256(raw).hexdigest()


def aggregate(frame, step):
    buckets = frame.groupby(frame.time // step)
    bars = buckets.agg(time=("time","first"), open=("open","first"), high=("high","max"),
                       low=("low","min"), close=("close","last"), volume=("volume","sum"))
    full = bars.loc[(buckets.size() == step//STEP) & (bars.time % step == 0)]
    return swing_frame([Bar(*r) for r in full.itertuples(index=False, name=None)])


def align(frame, higher, step):
    # An opening timestamp is not an availability timestamp. Join at both candle closes.
    return pd.merge_asof(pd.DataFrame({"at":frame.time + STEP}),
                         higher.assign(at=higher.time + step), on="at", direction="backward")


def plans(frame, config):
    hourly = aggregate(frame, HOUR)
    zones = aggregate(frame, 4*HOUR)
    zones["support"] = zones.low.rolling(20).min()
    zones["resistance"] = zones.high.rolling(20).max()
    day = align(frame, aggregate(frame, 24*HOUR), 24*HOUR)
    four = align(frame, zones, 4*HOUR)
    hour = align(frame, hourly, HOUR)
    cost = (2*(config.fee_bps + config.slippage_bps) + config.spread_bps)/10000
    trend = (day.ema_20 > day.ema_50) & (day.close > day.ema_50)
    zone = (frame.close > four.support) & (frame.close <= four.ema_20 + four.atr) & (
        four.resistance > frame.close*(1+2*cost))
    confirmed = (hour.macd > hour.macd_signal) & (hour.rsi > 50)
    cross = (frame.close > frame.ema_20) & (frame.close.shift() <= frame.ema_20.shift())
    risk = 2*frame.atr <= frame.close*config.stop_loss_pct/100
    buy = trend & zone & confirmed & cross & risk
    sell = ~trend | (frame.close < four.support) | (frame.close >= four.resistance)
    actions = np.select([sell, buy], ["SELL", "BUY"], default="HOLD").tolist()
    return hourly, signals(hourly, config)[1], actions


def sample(frames, orders, key, a, b, config):
    trades, changes, costs, drawdowns = [], [], [], []
    for symbol, frame in frames.items():
        hourly, previous, actions = orders[symbol]
        if key == "previous":
            result = score(hourly, previous, a//4, b//4, config, "USDT", "1h")
        else:
            result = score(frame, actions, a, b, config, "USDT", "15m",
                           benchmark=key=="hold", max_hold_bars=LIMITS[key])
        curve = [config.usdt_capital, *(point["equity"] for point in result["curve"])]
        changes.append(np.diff(np.log(curve)).reshape((b-a)//4, -1).sum(axis=1))
        trades.extend(result["trades"])
        drawdowns.append(result["max_drawdown_pct"])
        costs.append(result["costs"])
    return np.mean(changes, axis=0), trades, max(drawdowns), float(np.mean(costs))


def evaluate(frames, trials):
    config = Settings()
    orders = {s:plans(f, config) for s, f in frames.items()}
    cases = {"normal":config, "stress":cost_stress(config)}
    records = {(key,label):[] for key in LIMITS for label in cases}
    times = next(iter(frames.values())).time
    folds = []
    for a in range(len(times)-6*FOLD, len(times), FOLD):
        b = a + FOLD
        fold = dict(start=int(times.iloc[a]), end=int(times.iloc[b-1])+STEP, rows={})
        for key in LIMITS:
            fold["rows"][key] = {}
            for label, params in cases.items():
                record = sample(frames, orders, key, a, b, params)
                records[key,label].append(record)
                fold["rows"][key][label] = dict(net=100*math.expm1(record[0].sum()),
                                                closed=len(record[1]), cost=record[3])
        folds.append(fold)
    rows = {}
    for key, limit in LIMITS.items():
        row = {}
        for label in cases:
            results = records[key,label]
            trades = sorted([t for r in results for t in r[1]], key=lambda t:t["exit_time"])
            durations = [(t["exit_time"]-t["entry_time"])/HOUR for t in trades]
            diff = [r[0]-base[0] for r,base in zip(results, records["previous",label], strict=True)]
            row[label] = dict(net=100*math.expm1(sum(r[0].sum() for r in results)),
                              closed=len(trades), cost=sum(r[3] for r in results),
                              hours=float(np.mean(durations)) if trades else None,
                              worst=max(r[2] for r in results), interval=expectancy_interval(trades),
                              lower=lower_bound(diff,trials) if limit else None)
        row["passed"] = limit is not None and qualifies(row)
        rows[key] = row
    return dict(rows=rows, folds=folds, trials=trials)


def run():
    with execution_lock(WORKSPACE / "study.sqlite3"):
        if OUTPUT.exists():
            raise FileExistsError("Use the saved Phase 11 report")
        frames, digest = load_history(HISTORY)
        ledger = WORKSPACE / "attempts.jsonl"
        events = [json.loads(line) for line in ledger.read_text(encoding="utf8").splitlines()] if ledger.exists() else []
        if any(e["event"] in ("holdout_opened","validation_started") and "start" in e
               and e["start"] < END and e["end"] > START for e in events):
            raise ValueError("Study window already reserved")
        trials = 2 + sum(e.get("trials",0) for e in events)
        journal(WORKSPACE, "validation_started", phase="phase11", start=START, end=END,
                trials=2, data_sha256=digest)
        report = evaluate(frames, trials)
        with OUTPUT.open("x",encoding="utf8") as file:
            json.dump(report, file, allow_nan=False, indent=2)
        print(OUTPUT)


if __name__ == "__main__":
    run()
