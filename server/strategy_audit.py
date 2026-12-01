import argparse
import json
from collections import defaultdict
from pathlib import Path

import numpy as np

from .decisions import decide
from .model_experiment import WORKSPACE, cost_stress, excess_lower_bound, journal, load_frames
from .research_history import HOUR, day_start
from .runtime import execution_lock
from .shadow import MIN_CLOSED_TRADES
from .models import Settings
from .walkforward import score

EXIT_RULES = {"original": None, "three_bars": 3, "six_bars": 6}
ENTRY_RULES = ("trend", "low_volatility", "trend_and_low_volatility")
EFFICIENCY_RULES = ("trend_cooldown", "trend_cost_floor", "trend_cooldown_and_cost_floor")
COOLDOWN_HOURS = 12
COST_FLOOR_MULTIPLIER = 2


def attribution(report, regimes, frame, settings):
    groups = defaultdict(lambda: {"trades": 0, "gross": 0.0, "fees": 0.0, "friction": 0.0, "net": 0.0})
    times = frame.time.to_numpy()
    # The long-only simulator emits a BUY and a SELL for each closed trade in order.
    if len(report["fills"]) not in {2 * len(report["trades"]), 2 * len(report["trades"]) + 1}:
        raise ValueError("Unexpected fill and trade counts in strategy audit.")
    for index, trade in enumerate(report["trades"]):
        buy, sell = report["fills"][2 * index:2 * index + 2]
        reason = trade["exit_reason"]
        if reason == "Protective stop":
            enter, exit_at = np.searchsorted(times, [trade["entry_time"], trade["exit_time"]])
            prior_high = frame.high.iloc[enter:exit_at]
            peak = max(buy["base_price"], float(prior_high.max())) if len(prior_high) else buy["base_price"]
            stop, _, trailing = settings.exit_levels(buy["price"], peak)
            reason = "Trailing stop" if trailing is not None and trailing > stop else "Stop loss"
        group = groups[reason, regimes[trade["entry_time"]]]
        group["trades"] += 1
        group["gross"] += (sell["base_price"] - buy["base_price"]) * trade["quantity"]
        group["fees"] += buy["fee"] + sell["fee"]
        group["friction"] += buy["friction"] + sell["friction"]
        group["net"] += trade["net_pnl"]
    return [{"exit": reason, "regime": regime, **stats} for (reason, regime), stats in sorted(groups.items())]


def paired_entry_returns(frame, actions, start, end, settings):
    times = frame.time.to_numpy()
    baseline = score(frame, actions, start, end, settings, "USDT", "1h")
    delay = 1 + int(settings.latency_ms > 0)
    matched = []
    for trade in baseline["trades"]:
        entry_index = int(np.searchsorted(times, trade["entry_time"]))
        signal_index = entry_index - delay
        # Keep one filled baseline entry and the same technical exits for every rule.
        last_index = min(end, max(entry_index + 7, int(np.searchsorted(times, trade["exit_time"])) + 1))
        if last_index <= entry_index + max(value or 0 for value in EXIT_RULES.values()):
            continue
        sample = frame.iloc[signal_index:last_index].reset_index(drop=True)
        signals = ["HOLD" if action == "BUY" else action for action in actions[signal_index:last_index]]
        signals[0] = "BUY"
        returns = {}
        for name, cap in EXIT_RULES.items():
            run = score(sample, signals, 0, len(sample), settings, "USDT", "1h", max_hold_bars=cap)
            if len(run["trades"]) == 1:
                buy = run["fills"][0]
                returns[name] = run["trades"][0]["net_pnl"] / (buy["price"] * run["trades"][0]["quantity"] + buy["fee"])
        if len(returns) == len(EXIT_RULES):
            matched.append(returns)
    return matched


def entry_actions(frame, actions, rule):
    trend = (frame.close > frame.ema_50) & (frame.ema_50 > frame.ema_200)
    atr = frame.atr / frame.close
    low_vol = atr <= atr.rolling(7 * 24).median()
    mask = {"trend": trend, "low_volatility": low_vol, "trend_and_low_volatility": trend & low_vol}[rule]
    return ["HOLD" if action == "BUY" and not allowed else action for action, allowed in zip(actions, mask, strict=True)]


def efficiency_actions(frame, actions, rule, settings):
    trend = entry_actions(frame, actions, "trend")
    use_floor = rule in {"trend_cost_floor", "trend_cooldown_and_cost_floor"}
    cooldown = rule != "trend_cost_floor"
    last_accepted = None
    filtered = []
    for timestamp, atr, action in zip(frame.time, frame.atr / frame.close, trend, strict=True):
        if action == "BUY":
            if efficient_entry(timestamp, atr, last_accepted, settings, use_floor=use_floor, cooldown=cooldown):
                last_accepted = timestamp
            else:
                action = "HOLD"
        filtered.append(action)
    return filtered


def efficient_entry(timestamp, atr, last_accepted, settings, *, use_floor=True, cooldown=True):
    round_trip = (2 * settings.fee_bps + settings.spread_bps + 2 * settings.slippage_bps) / 10_000
    eligible_range = not use_floor or np.isfinite(atr) and atr >= COST_FLOOR_MULTIPLIER * round_trip
    eligible_time = not cooldown or last_accepted is None or timestamp - last_accepted >= COOLDOWN_HOURS * HOUR
    return eligible_range and eligible_time


def audit(frames, settings, trials, phase):
    times = next(iter(frames.values())).time
    edges = np.linspace(len(times) // 2, len(times), 4, dtype=int)
    if phase == "exits":
        choices, references = EXIT_RULES, ("original",)
    elif phase == "entries":
        choices, references = dict.fromkeys(("original", *ENTRY_RULES)), ("original",)
    else:
        choices = dict.fromkeys(("original", "trend", *EFFICIENCY_RULES))
        references = ("original", "trend")
    signals = {}
    for symbol, frame in frames.items():
        original = [decide(row, settings.strategy)[0] for row in frame.itertuples()]
        signals[symbol] = {}
        for name in choices:
            if phase == "exits" or name == "original":
                actions = original
            elif name in EFFICIENCY_RULES:
                actions = efficiency_actions(frame, original, name, settings)
            else:
                actions = entry_actions(frame, original, name)
            signals[symbol][name] = actions
    output = {}
    for scenario, config in (("normal", settings), ("higher_costs", cost_stress(settings))):
        portfolios = {key: [] for key in choices}
        fold_reports = []
        for start, end in zip(edges[:-1], edges[1:], strict=True):
            row = {"start": int(times.iloc[start]), "end": int(times.iloc[end - 1]) + HOUR, "rules": {}}
            for name, cap in choices.items():
                assets, returns = {}, []
                for symbol, frame in frames.items():
                    actions = signals[symbol][name]
                    result = score(frame, actions, start, end, config, "USDT", "1h", max_hold_bars=cap)
                    entry_regime = dict(zip(frame.time + (1 + int(config.latency_ms > 0)) * HOUR,
                                            np.where(frame.adx >= 25, "trending", "ranging"), strict=True))
                    assets[symbol] = {key: result[key] for key in (
                        "net_return_pct", "costs", "trade_count", "max_drawdown_pct", "expectancy", "open_position")}
                    assets[symbol]["exits"] = attribution(result, entry_regime, frame, config)
                    values = [config.usdt_capital, *(point["equity"] for point in result["curve"])]
                    returns.append(np.diff(np.log(values)))
                portfolios[name].append(np.mean(returns, axis=0))
                row["rules"][name] = assets
            if phase == "exits":
                row["matched_entries"] = {}
                for symbol, frame in frames.items():
                    matched = paired_entry_returns(frame, signals[symbol]["original"], start, end, config)
                    row["matched_entries"][symbol] = {"count": len(matched), "mean_net_pct": {
                        choice: float(100 * np.mean([trade[choice] for trade in matched])) if matched else None
                        for choice in choices}}
            fold_reports.append(row)
        summary = {}
        for name, folds in portfolios.items():
            deltas = {reference: [candidate - base for candidate, base in zip(folds, portfolios[reference], strict=True)]
                      for reference in references}
            trades = sum(asset["trade_count"] for row in fold_reports for asset in row["rules"][name].values())
            comparisons = {key: {"better_folds": sum(int(fold.sum() > 0) for fold in differences),
                                 "excess_lower_pct": excess_lower_bound(differences, trials)}
                           for key, differences in deltas.items()}
            summary[name] = {"trade_count": trades,
                             "net_return_pct": float(np.expm1(sum(fold.sum() for fold in folds)) * 100),
                             **comparisons["original"], "comparisons": comparisons}
        output[scenario] = {"summary": summary, "folds": fold_reports}
    output["qualifying"] = [
        name for name in choices if name not in references and all(
            output[scenario]["summary"][name]["trade_count"] >= MIN_CLOSED_TRADES
            and output[scenario]["summary"][name]["net_return_pct"] > 0
            and all(result["better_folds"] >= 2 and result["excess_lower_pct"] > 0
                    for result in output[scenario]["summary"][name]["comparisons"].values())
            for scenario in ("normal", "higher_costs"))
    ]
    return output


def run(path, cutoff, phase, output):
    if output.exists():
        raise FileExistsError(output)
    frames, digest = load_frames(path)
    frames = {symbol: frame[frame.time < cutoff].copy() for symbol, frame in frames.items()}
    times = next(iter(frames.values())).time
    if len(times) < 1_500 or int(times.iloc[-1]) + HOUR != cutoff:
        raise ValueError("The validation period needs 1,500 continuous candles before the specified boundary.")
    WORKSPACE.mkdir(parents=True, exist_ok=True)
    with execution_lock(WORKSPACE / "study.sqlite3"):
        ledger = WORKSPACE / "attempts.jsonl"
        entries = [json.loads(line) for line in ledger.read_text(encoding="utf-8").splitlines()] if ledger.exists() else []
        if any(entry["event"] == "holdout_opened" and entry["start"] < cutoff and entry["end"] > int(times.iloc[len(times) // 2])
               for entry in entries):
            raise ValueError("Validation would overlap a previously opened holdout.")
        count = {"exits": len(EXIT_RULES) - 1, "entries": len(ENTRY_RULES),
                 "efficiency": 2 * len(EFFICIENCY_RULES)}[phase]
        trials = count + sum(entry.get("trials", 0) for entry in entries)
        journal(WORKSPACE, "validation_started", phase=phase, trials=count, data_sha256=digest, end=cutoff)
        settings = Settings()
        result = audit(frames, settings, 2 * trials, phase)
        output.parent.mkdir(parents=True, exist_ok=True)
        with output.open("x", encoding="utf-8") as handle:
            json.dump({"phase": phase, "data_sha256": digest, "validation_end": cutoff, "trials": trials,
                       "settings": settings.model_dump(), **result}, handle, indent=2, allow_nan=False)
        return result["qualifying"]


def main():
    parser = argparse.ArgumentParser(description="Diagnose the hourly technical strategy on validation candles only.")
    parser.add_argument("history", type=Path)
    parser.add_argument("--holdout-start", type=day_start, required=True)
    parser.add_argument("--phase", choices=("exits", "entries", "efficiency"), required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    try:
        qualified = run(args.history, args.holdout_start, args.phase, args.output)
    except (ValueError, OSError) as exc:
        parser.exit(1, f"{exc}\n")
    print(f"Saved {args.output}. Qualified: {', '.join(qualified) if qualified else 'none'}.")


if __name__ == "__main__":
    main()
