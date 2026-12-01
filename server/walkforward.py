import hashlib
import json
from bisect import bisect_left
from dataclasses import astuple
from datetime import UTC, datetime
from math import sqrt
from zoneinfo import ZoneInfo

import numpy as np

from .decisions import WARMUP, decide, swing_frame
from .market_data.types import INTERVALS

RESEARCH_VERSION = "walk-forward-1"


def strategy_actions(frame, strategy):
    if strategy == "buy_and_hold":
        return ["BUY"] * len(frame)
    if strategy == "ema":
        return ["BUY" if row.ema_20 > row.ema_50 else "SELL" for row in frame.itertuples()]
    return [decide(row, "regime")[0] for row in frame.itertuples()]


def protective_exit(config, entry, peak, opening, low, high):
    stop, take_profit, trailing = config.exit_levels(entry, peak)
    floor = max(stop, trailing or 0)
    if low <= floor:
        return min(opening, floor), "Protective stop"
    if high >= take_profit:
        return take_profit, "Take profit"
    return None


def score(frame, actions, start, end, config, currency, timeframe, benchmark=False, *, max_hold_bars=None):
    step = INTERVALS[timeframe]
    capital = config.capital(currency)
    cash, quantity, entry, entry_cost, peak = capital, 0.0, 0.0, 0.0, 0.0
    costs, turnover, exposure, high, max_dd = 0.0, 0.0, 0, capital, 0.0
    curve, trades, fills = [], [], []
    opening_times = frame.time.tolist()
    pending = ("BUY", start) if benchmark else None
    entry_time = None
    entry_index = None
    entry_reason = None
    daily_open = capital
    day = None
    zone = UTC if currency == "USDT" else ZoneInfo("America/New_York")

    def execute(side, mark, at, reason):
        nonlocal cash, quantity, entry, entry_cost, peak, costs, turnover, entry_time, entry_reason
        price = config.fill_price(mark, side)
        if side == "BUY":
            allocation = 1 if benchmark else min(config.allocation_pct, config.max_exposure_pct) / 100
            budget = cash * min(allocation, 1 / (1 + config.fee_bps / 10_000))
            if not benchmark:
                distance = price * (config.stop_loss_pct / 100 + (2 * config.fee_bps + config.slippage_bps) / 10_000)
                budget = min(budget, cash * config.risk_per_trade_pct / 100 * price / distance)
            quantity = budget / price
            notional = quantity * price
            fee = config.fee(notional)
            entry, peak, entry_time, entry_cost = price, mark, at, notional + fee
            entry_reason = reason
            cash -= entry_cost
        else:
            notional = quantity * price
            fee = config.fee(notional)
            cash += notional - fee
            trades.append({"entry_time": entry_time, "exit_time": at, "entry": entry, "exit": price,
                           "quantity": quantity, "net_pnl": notional - fee - entry_cost,
                           "entry_reason": entry_reason, "exit_reason": reason})
        turnover += notional
        friction = abs(price - mark) * quantity
        costs += fee + friction
        fills.append({"time": at, "side": side, "base_price": mark, "price": price, "quantity": quantity,
                      "fee": fee, "friction": friction, "reason": reason})
        if side == "SELL":
            quantity = 0.0

    for index, row in enumerate(frame.iloc[start:end].itertuples(index=False), start):
        current_day = datetime.fromtimestamp(row.time / 1000, zone).date()
        if current_day != day:
            daily_open = curve[-1]["equity"] if curve else capital
            day = current_day
        if pending and pending[1] == index:
            if pending[0] == "BUY":
                entry_index = index
            execute(pending[0], row.open, row.time, "Baseline entry" if benchmark else "Strategy signal")
            pending = None
        if quantity and max_hold_bars is not None and index - entry_index >= max_hold_bars:
            execute("SELL", row.open, row.time, "Maximum holding period")
            pending = None
        if quantity:
            exposure += 1
        if quantity and not benchmark:
            protective = protective_exit(config, entry, peak, row.open, row.low, row.high)
            if protective:
                mark, reason = protective
                execute("SELL", mark, row.time, reason)
                pending = None
            else:
                peak = max(peak, row.high)
        equity = cash + row.close * quantity
        high = max(high, equity)
        dd = max(0.0, 1 - equity / high)
        max_dd = max(max_dd, dd)
        curve.append({"time": row.time + step, "equity": equity, "drawdown_pct": dd * 100})
        action = actions[index]
        eligible = row.time + step + config.latency_ms
        due = bisect_left(opening_times, eligible, index + 1, end)
        if not benchmark and pending is None and due < end:
            if action == "SELL" and quantity:
                pending = ("SELL", due)
            elif (action == "BUY" and not quantity and max_dd < config.max_drawdown_pct / 100
                  and equity > daily_open * (1 - config.daily_loss_pct / 100)):
                pending = ("BUY", due)

    equity = curve[-1]["equity"]
    values = np.asarray([capital, *(point["equity"] for point in curve)])
    returns = np.diff(values) / values[:-1]
    deviation = float(np.std(returns, ddof=1)) if len(returns) > 1 else 0.0
    periods = 365.25 * 86_400_000 / step if currency == "USDT" else 252 * max(1, 23_400_000 / step)
    profits = np.asarray([trade["net_pnl"] for trade in trades])
    wins, losses = profits[profits > 0], profits[profits < 0]
    interval = None
    if len(profits) >= 5:
        rng = np.random.default_rng(104)
        means = [float(np.mean(rng.choice(profits, len(profits)))) for _ in range(300)]
        interval = [float(v) for v in np.percentile(means, [2.5, 97.5])]
    return {"net_return_pct": 100 * (equity / capital - 1), "max_drawdown_pct": max_dd * 100,
            "sharpe": float(np.mean(returns)) / deviation * sqrt(periods) if deviation > 0 else None,
            "sharpe_periods_per_year": periods, "costs": costs, "turnover": turnover,
            "trades": trades, "fills": fills, "trade_count": len(trades),
            "win_rate": len(wins) / len(profits) if len(profits) else None,
            "expectancy": float(np.mean(profits)) if len(profits) else None,
            "average_win": float(np.mean(wins)) if len(wins) else None,
            "average_loss": float(-np.mean(losses)) if len(losses) else None,
            "profit_factor": float(wins.sum() / -losses.sum()) if len(losses) else None,
            "expectancy_interval": interval, "small_sample": len(profits) < 30,
            "time_in_market_pct": 100 * exposure / len(curve),
            "open_position": {"quantity": quantity, "entry": entry, "entry_time": entry_time} if quantity else None,
            "curve": curve}


def boundaries(length, test_pct):
    holdout = length * (100 - test_pct) // 100
    if holdout < WARMUP + 60 or length - holdout < 20:
        raise ValueError("More completed swing candles are needed for three folds and a final holdout.")
    edges = np.linspace(WARMUP, holdout, num=4, dtype=int).tolist()
    return list(zip(edges, edges[1:])), holdout


def walk_forward(bars, config, currency, timeframe, test_pct, *, start_time=None, end_time=None):
    step = INTERVALS[timeframe]
    if end_time is not None:
        bars = [bar for bar in bars if bar.time + step <= end_time]
    if start_time is not None:
        earlier = [bar for bar in bars if bar.time < start_time][-WARMUP:]
        if len(earlier) < WARMUP:
            raise ValueError("Not enough candles before the selected start date for indicator warm-up.")
        bars = earlier + [bar for bar in bars if bar.time >= start_time]
    gaps = sum(b.time - a.time != step for a, b in zip(bars, bars[1:]))
    if currency == "USDT" and gaps:
        raise ValueError("Historical candles contain a gap. Select a contiguous range.")
    folds, holdout = boundaries(len(bars), test_pct)
    frame = swing_frame(bars)
    candidates = ("buy_and_hold", "ema", "technical")
    results = []
    for strategy in candidates:
        actions = strategy_actions(frame, strategy)
        def evaluate(start, end):
            return score(frame, actions, start, end, config, currency, timeframe, strategy == "buy_and_hold")

        evaluated = [{"train_end": bars[start - 1].time, "start": bars[start].time, "end": bars[end - 1].time,
                      "metrics": evaluate(start, end)} for start, end in folds]
        results.append({"strategy": strategy, "folds": evaluated, "final": evaluate(holdout, len(bars))})
    fingerprint = hashlib.sha256(json.dumps([astuple(bar) for bar in bars], separators=(",", ":")).encode()).hexdigest()
    return {"version": RESEARCH_VERSION, "data_sha256": fingerprint, "timeframe": timeframe, "currency": currency,
            "start": bars[0].time, "holdout_start": bars[holdout].time, "end": bars[-1].time + step,
            "total_bars": len(bars), "interval_gaps": gaps, "results": results}


def save_run(book, symbol, at, configuration, report):
    with book.db:
        book.db.execute("CREATE TABLE IF NOT EXISTS backtest_runs("
                        "id INTEGER PRIMARY KEY,symbol TEXT NOT NULL,created_at INTEGER NOT NULL,"
                        "configuration TEXT NOT NULL,report TEXT NOT NULL)")
        return book.db.execute("INSERT INTO backtest_runs(symbol,created_at,configuration,report) VALUES (?,?,?,?)",
                               (symbol, at, json.dumps(configuration), json.dumps(report, allow_nan=False))).lastrowid
