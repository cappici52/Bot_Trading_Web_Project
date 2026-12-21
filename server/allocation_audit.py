"""Phase 12. Offline portfolio replay with ex-ante volatility matching."""
import json
import math
from time import time

import numpy as np

from .entry_audit import load_window
from .market_data.binance import SYMBOLS
from .model_experiment import WORKSPACE, cost_stress, journal
from .models import Settings
from .regime_audit import lower_bound
from .research_history import HOUR, day_start
from .runtime import execution_lock

START, END = day_start("2022-01-01"), day_start("2023-03-24")
HISTORY = WORKSPACE.parent / "phase12-binance.json"
OUTPUT = WORKSPACE / "phase12-allocation.json"
FOLD, TRAIN = 60*24, 45*24
WEIGHTS = {"up": .50, "range": .20, "down": 0.}


def regimes(btc, bars_per_day=24):
    # Day d uses only the close of day d-1 and earlier observations.
    daily = btc.close.iloc[bars_per_day-1::bars_per_day].reset_index(drop=True)
    fast = daily.ewm(span=10, adjust=False, min_periods=10).mean()
    slow = daily.ewm(span=30, adjust=False, min_periods=30).mean()
    state = np.select([(daily > fast) & (fast > slow), (daily < fast) & (fast < slow)],
                      ["up", "down"], default="range")
    return np.repeat(np.concatenate((["range"], state[:-1])), bars_per_day)


def volatility(changes, bars_per_day=24):
    return float(np.std(np.expm1(changes), ddof=1)*math.sqrt(365*bars_per_day)*100)


def replay(prices, states, config, fixed=None, *, bars_per_day=24):
    """Rebalance one bar after the daily close. Sell at the last scheduled open."""
    cash = config.usdt_capital
    units = np.zeros(prices.shape[1])
    flows = np.zeros_like(units)
    equity = np.empty(len(states)+1)
    equity[0] = cash
    exposure = np.empty(len(states))
    costs, batches, last = 0., 0, None
    for i, (opening, closing) in enumerate(prices.transpose(0,2,1)):
        final = i == len(states)-1
        weight = WEIGHTS[states[i]] if fixed is None else fixed
        if final or (i % bars_per_day == 1 and last != weight):
            last = weight
            target = 0. if final else weight*(cash + units @ opening)/len(units)
            delta = target/opening - units
            if np.any(delta):
                batches += 1
                for index, (mark, quantity) in enumerate(zip(opening, delta, strict=True)):
                    fill = config.fill_price(mark, "BUY" if quantity > 0 else "SELL")
                    fee = config.fee(abs(quantity)*fill)
                    costs += fee + abs(quantity*(fill-mark))
                    cash -= quantity*fill + fee
                    flows[index] -= quantity*fill + fee
                units += delta
                if cash < -1e-7 or units.min() < -1e-9:
                    raise ValueError("Leveraged or short portfolio")
        invested = units @ closing
        equity[i+1] = cash + invested
        exposure[i] = invested/equity[i+1]
    changes = np.diff(np.log(equity))
    return changes, dict(net=100*(equity[-1]/equity[0]-1), cost=float(costs), batches=batches,
                         asset_pnl=flows.tolist(),
                         exposure=float(exposure.mean()*100), vol=volatility(changes,bars_per_day),
                         drawdown=float(100*np.max(1-equity/np.maximum.accumulate(equity))))


def match(prices, states, config, bars_per_day=24):
    target = replay(prices, states, config, bars_per_day=bars_per_day)[1]["vol"]
    # Choose by volatility only. Keep the same initial allocation for both cost scenarios.
    lo, hi = 0., .99
    for _ in range(12):
        mid = (lo+hi)/2
        if replay(prices, states, config, mid, bars_per_day=bars_per_day)[1]["vol"] < target:
            lo = mid
        else:
            hi = mid
    return min((lo,hi), key=lambda w:abs(replay(prices, states, config, w, bars_per_day=bars_per_day)[1]["vol"]-target))


def summarize(samples, states, bars_per_day=24):
    changes = np.concatenate([c for c, _ in samples])
    curve = np.exp(np.r_[0., np.cumsum(changes)])
    vol = volatility(changes,bars_per_day)
    return dict(net=100*(curve[-1]-1), vol=vol, sharpe=float(np.expm1(changes).mean()*365*bars_per_day*100/vol) if vol else None,
                drawdown=float(100*np.max(1-curve/np.maximum.accumulate(curve))),
                cost=sum(m["cost"] for _,m in samples), batches=sum(m["batches"] for _,m in samples),
                exposure=float(np.mean([m["exposure"] for _,m in samples])),
                by_state={k:100*math.expm1(changes[states==k].sum()) if np.any(states==k) else None
                          for k in WEIGHTS})


def evaluate(frames, trials):
    config = Settings()
    prices = np.stack([frames[s][["open","close"]].to_numpy() for s in SYMBOLS], axis=1)
    btc = frames["BTCUSDT"]
    states = regimes(btc)
    first = len(states)-6*FOLD
    if first < TRAIN+30*24 or first % 24:
        raise ValueError("Insufficient daily warm-up")
    cases = {"normal":config, "stress":cost_stress(config)}
    samples = {label:{"active":[], "passive":[]} for label in cases}
    folds = []
    for a in range(first,len(states),FOLD):
        b = a+FOLD
        weight = match(prices[a-TRAIN:a], states[a-TRAIN:a], config)
        fold = dict(start=int(btc.time.iloc[a]), end=int(btc.time.iloc[b-1])+HOUR, weight=100*weight)
        for label, params in cases.items():
            fold[label] = {}
            for name, fixed in (("active",None), ("passive",weight)):
                result = replay(prices[a:b], states[a:b], params, fixed)
                samples[label][name].append(result)
                fold[label][name] = result[1]
        folds.append(fold)
    report = dict(trials=trials, folds=folds, targets={k:v*100 for k,v in WEIGHTS.items()},
                  days={k:int(np.sum(states[first:]==k)//24) for k in WEIGHTS})
    for label, runs in samples.items():
        diff = [x[0]-y[0] for x,y in zip(runs["active"], runs["passive"], strict=True)]
        report[label] = {name:summarize(values, states[first:]) for name,values in runs.items()}
        report[label]["lower"] = lower_bound(diff, trials)
    return report


def run():
    with execution_lock(WORKSPACE / "study.sqlite3"):
        if OUTPUT.exists():
            raise FileExistsError("Use the saved Phase 12 report")
        if END > time()*1000:
            raise ValueError("Expected closed candles")
        frames, digest = load_window(HISTORY, START, END)
        ledger = WORKSPACE / "attempts.jsonl"
        events = [json.loads(line) for line in ledger.read_text(encoding="utf8").splitlines()] if ledger.exists() else []
        if any(e["event"] in ("holdout_opened","validation_started") and "start" in e
               and e["start"] < END and e["end"] > START for e in events):
            raise ValueError("Study window already reserved")
        trials = 1+sum(e.get("trials",0) for e in events)
        journal(WORKSPACE,"validation_started",phase="phase12",start=START,end=END,
                trials=1,data_sha256=digest)
        report = evaluate(frames,trials)
        with OUTPUT.open("x",encoding="utf8") as file:
            json.dump(report,file,allow_nan=False,indent=2)
        print(OUTPUT)


if __name__ == "__main__":
    run()
