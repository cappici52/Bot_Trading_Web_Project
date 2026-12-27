"""Historical risk controls for the frozen 30/14 portfolio. No order path."""
import json
from . import rotation65 as base
from .phase65 import assess, bounds
from .meta_history import atomic
from .runtime import execution_lock

ROOT = base.ROOT.parent / "phase66"
RULES = ("original", "trend", "vol", "cap", "combined")
PLAN = dict(parent=base.ID, version=1, rules=RULES, strategy="30/14", sma=50,
            window=30, target=.02, cap=.15, delay=2,
            method="trend then cap then volatility multiplier on scheduled dates only",
            checks="Phase65 gates plus lower drawdown than original on both panels")


def signals(close):
    btc = close[base.BTC]
    trend = (btc > btc.rolling(PLAN["sma"]).mean()).shift(PLAN["delay"], fill_value=False)
    vol = close.pct_change(fill_method=None).rolling(PLAN["window"]).std()
    scale = PLAN["target"] / vol.clip(lower=PLAN["target"])
    return trend, scale.shift(PLAN["delay"])


def protect(plans, trend, scale, rule):
    if rule not in RULES:
        raise ValueError("Unknown protection rule")
    result = {}
    for t, weights in plans.items():
        allocation = result[t] = {}
        if rule in ("trend", "combined") and not trend.at[t]:
            continue
        for symbol, weight in weights.items():
            if rule in ("cap", "combined"):
                weight = min(PLAN["cap"], weight)
            if rule in ("vol", "combined"):
                factor = scale.at[t, symbol]
                if not 0 < factor <= 1:
                    raise ValueError("Missing or invalid volatility")
                weight *= factor
            allocation[symbol] = float(weight)
    return result


def panel(key):
    prices, close, volume = base.inputs(key)
    dates = prices.index
    lookback, hold = base.GRID[PLAN["strategy"]]
    original = base.targets(base.momentum(close, volume, lookback), dates, hold)
    trend, scale = signals(close)
    lower = bounds(len(dates)-1)
    btc, btc_stress = assess(prices, {dates[0]: {base.BTC: 1.}})
    cash, flat = assess(prices, {dates[0]: {}})
    rows = {}
    for rule in RULES:
        plans = protect(original, trend, scale, rule)
        row, stressed = assess(prices, plans)
        for event in row["history"]:
            t = event["at"]
            event.update(weights=plans[t], trend=bool(trend.at[t]), candidates=list(original[t]))
        money, edge = lower(stressed, flat), lower(stressed, btc_stress)
        checks = dict(halves=min(row["first"], row["second"]) > 0, stress=row["stress"] > 0,
                      benchmark=row["net"] > btc["net"] and row["stress"] > btc["stress"],
                      drawdown=row["drawdown"] <= .30, cash=money > 0, edge=edge > 0)
        if rule != "original":
            checks["reduced"] = row["drawdown"] < rows["original"]["drawdown"]
        row.update(cashBound=money, edge=edge, empty=sum(not v for v in plans.values()),
                   failed=[k for k, v in checks.items() if not v])
        rows[rule] = row
    return dict(assets=list(prices.columns.drop(base.BTC)), start=int(dates[0]),
                end=int(dates[-1]), btc=btc, cash=cash, rows=rows)


def run():
    base.verify_cutoff()
    ROOT.mkdir(exist_ok=True, parents=True)
    with execution_lock(ROOT/"study"):
        protocol = ROOT/"protocol.json"
        if not protocol.exists():
            atomic(protocol, PLAN)
        if json.loads(protocol.read_text(encoding="utf8")) != json.loads(json.dumps(PLAN)):
            raise ValueError("Protocol mismatch")
        dev, test = panel("dev"), panel("test")
        passed = [k for k in RULES[1:] if all(not p["rows"][k]["failed"] for p in (dev, test))]
        data = dict(plan=PLAN, selected="combined", passed=passed, capital=base.CAPITAL,
                    dev=dev, test=test)
        atomic(ROOT/"results.json", data)
        public = ROOT.parents[1]/"web"/"public"
        public.mkdir(exist_ok=True)
        atomic(public/"rotation66.json", data)
        return data


if __name__ == "__main__":
    data = run()
    print("Passed", data["passed"])
    for key in ("dev", "test"):
        for name, row in data[key]["rows"].items():
            print(key, name, *(round(row[k]*100, 2) for k in ("net", "stress", "drawdown")),
                  row["empty"], row["failed"])
