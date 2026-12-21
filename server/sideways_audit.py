"""Phase 13. Compare fixed BTC filters on a separate, closed four-hour history."""
import json
from time import time

import numpy as np

from .allocation_audit import WEIGHTS, regimes, replay, summarize
from .entry_audit import load_window
from .market_data.binance import SYMBOLS
from .model_experiment import WORKSPACE, cost_stress, journal
from .models import Settings
from .regime_audit import lower_bound
from .research_history import HOUR, day_start
from .runtime import execution_lock

START, END = day_start("2020-11-01"), day_start("2022-01-01")
HISTORY = WORKSPACE.parent / "phase13-binance.json"
OUTPUT = WORKSPACE / "phase13-sideways.json"
DAY, WINDOW = 6, 60
RULES = ("baseline", "cash", "spacing", "breakout", "combined")


def daily_features(btc):
    days = btc.groupby(btc.time // (24*HOUR))
    if not days.size().eq(DAY).all():
        raise ValueError("Incomplete UTC day")
    frame = days.agg(high=("high","max"), low=("low","min"), close=("close","last"),
                     volume=("volume","sum")).reset_index(drop=True)
    prior = frame.close.shift()
    tr = np.maximum(frame.high, prior) - np.minimum(frame.low, prior)
    frame["level"] = frame.high.shift().rolling(20).max()
    frame["breakout"] = frame.close > frame.level
    frame["strong"] = (frame.breakout & (frame.volume >= frame.volume.shift().rolling(20).mean())
                       & (tr >= tr.shift().rolling(14).mean()))
    return frame


def confirmation(days, i):
    # i is the decision day. Only i-1 and earlier candles have closed.
    if i < 3 or not days.strong.iloc[i-2]:
        return None
    level = days.level.iloc[i-2]
    return float(level) if days.close.iloc[i-1] > level else None


def diagnostics(days, first):
    """Retrospective outcomes only. Never supplied to the decision function."""
    counts = dict(events=0, strong=0, confirmed=0, failed=0, confirmed_failed=0)
    for i in range(first, len(days)-3):
        if not days.breakout.iloc[i]:
            continue
        failed = bool((days.close.iloc[i+1:i+4] <= days.level.iloc[i]).any())
        counts["events"] += 1
        counts["failed"] += int(failed)
        counts["strong"] += int(days.strong.iloc[i])
        if confirmation(days,i+2) is not None:
            counts["confirmed"] += 1
            counts["confirmed_failed"] += int(failed)
    return counts


def targets(days, states, start, end, rule):
    current, last_increase, support = "down", -3, None
    plan = []
    for i in range(start,end):
        target = states[i]
        if rule in ("cash","combined") and target == "range":
            target = "down"
        if rule in ("breakout","combined") and target == "up":
            if current == "up":
                if days.close.iloc[i-1] <= support:
                    target = "down"
            else:
                support = confirmation(days,i)
                if support is None:
                    target = current
        if WEIGHTS[target] > WEIGHTS[current]:
            if rule in ("spacing","combined") and (i-last_increase < 3 or states[i-1] != states[i]):
                target = current
            else:
                last_increase = i
        current = target
        plan.append(current)
    return np.repeat(plan,DAY)


def evaluate(frames, trials):
    config = Settings()
    btc = frames["BTCUSDT"]
    days = daily_features(btc)
    states = regimes(btc,DAY)[::DAY]
    first = len(days)-6*WINDOW
    if first < 32:
        raise ValueError("Insufficient warm-up")
    prices = np.stack([frames[s][["open","close"]].to_numpy() for s in SYMBOLS],axis=1)
    cases = {"normal":config,"stress":cost_stress(config)}
    samples = {label:{key:[] for key in RULES} for label in cases}
    folds = []
    for a in range(first,len(days),WINDOW):
        b = a+WINDOW
        fold = dict(start=int(btc.time.iloc[a*DAY]),end=int(btc.time.iloc[b*DAY-1])+4*HOUR,
                    normal={},stress={})
        for key in RULES:
            plan = targets(days,states,a,b,key)
            for label,params in cases.items():
                result = replay(prices[a*DAY:b*DAY],plan,params,bars_per_day=DAY)
                samples[label][key].append(result)
                fold[label][key] = result[1]["net"]
        folds.append(fold)
    report = dict(trials=trials, folds=folds, diagnostics=diagnostics(days,first),
                  range_days=int(np.sum(states[first:]=="range")))
    for label, runs in samples.items():
        report[label] = {}
        for key, results in runs.items():
            row = summarize(results,np.repeat(states[first:],DAY),DAY)
            diff = [x[0]-y[0] for x,y in zip(results,runs["baseline"],strict=True)]
            row["lower"] = lower_bound(diff,trials,DAY) if key != "baseline" else None
            report[label][key] = row
    return report


def run():
    with execution_lock(WORKSPACE/"study.sqlite3"):
        if OUTPUT.exists():
            raise FileExistsError("Use the saved Phase 13 report")
        if END > time()*1000:
            raise ValueError("Expected closed candles")
        frames,digest = load_window(HISTORY,START,END,timeframe="4h")
        ledger = WORKSPACE/"attempts.jsonl"
        events = [json.loads(line) for line in ledger.read_text(encoding="utf8").splitlines()] if ledger.exists() else []
        if any(e["event"] in ("holdout_opened","validation_started") and "start" in e
               and e["start"] < END and e["end"] > START for e in events):
            raise ValueError("Study window already reserved")
        count = len(RULES)-1
        trials = count+sum(e.get("trials",0) for e in events)
        journal(WORKSPACE,"validation_started",phase="phase13",start=START,end=END,
                trials=count,data_sha256=digest)
        report = evaluate(frames,trials)
        with OUTPUT.open("x",encoding="utf8") as file:
            json.dump(report,file,allow_nan=False,indent=2)
        print(OUTPUT)


if __name__ == "__main__":
    run()
