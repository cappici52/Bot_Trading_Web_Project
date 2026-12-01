import hashlib
import json
from dataclasses import astuple

import numpy as np

from .decisions import WARMUP, decide, swing_frame
from .market_data.types import INTERVALS
from .model_research import actions, features, probabilities
from .models import Settings
from .walkforward import score

MIN_SHADOW_BARS = 60
MIN_CLOSED_TRADES = 30
PROMOTION_POLICY = 2
COST_STRESS_BPS = 5


def expectancy_interval(trades):
    profits = np.asarray([trade["net_pnl"] for trade in trades])
    count = len(profits)
    if count < MIN_CLOSED_TRADES:
        return None
    # Resample adjacent trades in circular blocks to retain short-range dependence.
    block = max(2, round(count ** (1 / 3)))
    rng = np.random.default_rng(104)
    starts = rng.integers(count, size=(2_000, (count + block - 1) // block, 1))
    indices = ((starts + np.arange(block)) % count).reshape(2_000, -1)[:, :count]
    return np.percentile(profits[indices].mean(axis=1), [2.5, 97.5]).tolist()


def promotion_checks(champion, challenger, stress, performance):
    interval = challenger.get("promotion_expectancy_interval")
    return {
        "enough_trades": challenger["trade_count"] >= MIN_CLOSED_TRADES,
        "positive_expectancy": challenger["expectancy"] is not None and challenger["expectancy"] > 0,
        "positive_confidence_interval": interval is not None and interval[0] > 0,
        "passes_cost_stress": stress["expectancy"] is not None and stress["expectancy"] > 0
        and stress["net_return_pct"] > 0,
        "better_net_return": challenger["net_return_pct"] > champion["net_return_pct"],
        "acceptable_drawdown": challenger["max_drawdown_pct"] <= min(
            performance.max_drawdown_pct, champion["max_drawdown_pct"] + 1,
        ),
    }


def compare_models(bars, settings, champion, challenger):
    config = challenger["config"]
    timeframe, currency = config["timeframe"], config["currency"]
    step = INTERVALS[timeframe]
    unseen = max(config["dataset_end"], champion["config"]["dataset_end"] if champion else 0)
    start = next((i for i, bar in enumerate(bars) if bar.time >= unseen), len(bars))
    if start < WARMUP or len(bars) - start < MIN_SHADOW_BARS:
        raise ValueError("Shadow comparison requires 60 new closed candles after both model datasets and 200 warm-up candles.")
    bars = bars[start - WARMUP:]
    start = WARMUP
    if any(b.time - a.time != step for a, b in zip(bars, bars[1:])):
        raise ValueError("Shadow evaluation requires a continuous candle window.")
    frame = swing_frame(bars)
    baseline = [decide(row, settings.strategy)[0] for row in frame.itertuples()]
    matrix = features(frame)

    def simulate(artifact, config):
        signal = actions(probabilities(matrix, artifact["parameters"]), baseline) if artifact else baseline
        return score(frame, signal, start, len(bars), config, currency, timeframe)

    current, candidate = simulate(champion, settings), simulate(challenger, settings)
    candidate["promotion_expectancy_interval"] = expectancy_interval(candidate["trades"])
    stressed_settings = Settings.model_validate(settings.model_dump() | {
        "fee_bps": min(500, settings.fee_bps + COST_STRESS_BPS),
        "slippage_bps": min(500, settings.slippage_bps + COST_STRESS_BPS),
    })
    stress = simulate(challenger, stressed_settings)
    checks = promotion_checks(current, candidate, stress, settings)
    digest = hashlib.sha256(json.dumps([astuple(bar) for bar in bars]).encode()).hexdigest()
    return {"symbol": config["symbol"], "timeframe": timeframe, "start": bars[start].time,
            "end": bars[-1].time + step, "bars": len(bars) - start, "data_sha256": digest,
            "champion": champion["version"] if champion else None, "challenger": challenger["version"],
            "champion_metrics": current, "challenger_metrics": candidate, "checks": checks,
            "promotion_policy": PROMOTION_POLICY, "stress": {
                "fee_bps": stressed_settings.fee_bps, "slippage_bps": stressed_settings.slippage_bps,
                "expectancy": stress["expectancy"], "net_return_pct": stress["net_return_pct"],
            },
            "eligible": all(checks.values()), "settings": settings.model_dump()}


class ShadowRegistry:
    def __init__(self, book, models):
        self.book = book
        self.db = book.db
        self.models = models
        self.db.executescript("""
        CREATE TABLE IF NOT EXISTS shadow_runs (
            id INTEGER PRIMARY KEY, challenger TEXT NOT NULL, created_at INTEGER NOT NULL, report TEXT NOT NULL
        );
        CREATE TABLE IF NOT EXISTS active_models (
            symbol TEXT NOT NULL, timeframe TEXT NOT NULL, version TEXT NOT NULL, PRIMARY KEY(symbol,timeframe)
        );
        CREATE TABLE IF NOT EXISTS model_actions (
            id INTEGER PRIMARY KEY, symbol TEXT NOT NULL, timeframe TEXT NOT NULL, time INTEGER NOT NULL,
            action TEXT NOT NULL, before_version TEXT, after_version TEXT, comparison_id INTEGER
        );
        """)

    def active(self, symbol, timeframe):
        row = self.db.execute("SELECT version FROM active_models WHERE symbol=? AND timeframe=?",
                              (symbol, timeframe)).fetchone()
        return row["version"] if row else None

    def record(self, report, now):
        with self.db:
            cursor = self.db.execute("INSERT INTO shadow_runs(challenger,created_at,report) VALUES (?,?,?)",
                                     (report["challenger"], now, json.dumps(report, allow_nan=False)))
            return {"id": cursor.lastrowid, **report}

    def read(self, id):
        row = self.db.execute("SELECT report FROM shadow_runs WHERE id=?", (id,)).fetchone()
        return {"id": id, **json.loads(row["report"])} if row else None

    def overview(self):
        return {"active": [dict(row) for row in self.db.execute("SELECT * FROM active_models ORDER BY symbol,timeframe")],
                "actions": [dict(row) for row in self.db.execute("SELECT * FROM model_actions ORDER BY id DESC LIMIT 50")]}

    def update(self, symbol, timeframe, before, after, event, now, comparison_id=None):
        if after:
            self.db.execute("INSERT INTO active_models VALUES (?,?,?) ON CONFLICT(symbol,timeframe) "
                            "DO UPDATE SET version=excluded.version", (symbol, timeframe, after))
        else:
            self.db.execute("DELETE FROM active_models WHERE symbol=? AND timeframe=?", (symbol, timeframe))
        self.db.execute("INSERT INTO model_actions(symbol,timeframe,time,action,before_version,after_version,comparison_id) "
                        "VALUES (?,?,?,?,?,?,?)", (symbol, timeframe, now, event, before, after, comparison_id))
        return {"symbol": symbol, "timeframe": timeframe, "version": after}

    def promote(self, comparison_id, confirmed_version, now):
        with self.book.transaction():
            result = self.read(comparison_id)
            if not result or result["challenger"] != confirmed_version:
                raise ValueError("Confirm the exact challenger version and comparison.")
            config = self.models.get(confirmed_version)["config"]
            symbol, timeframe = config["symbol"], config["timeframe"]
            if result.get("promotion_policy") != PROMOTION_POLICY:
                raise ValueError("Run a new shadow comparison under the current promotion rules.")
            settings = Settings.model_validate(result["settings"])
            checks = promotion_checks(result["champion_metrics"], result["challenger_metrics"], result["stress"], settings)
            if not result["eligible"] or not all(checks.values()):
                raise ValueError("The challenger did not pass the promotion requirements.")
            current = self.active(symbol, timeframe)
            if current != result["champion"] or current == confirmed_version:
                raise ValueError("The active model changed. Run a new shadow comparison.")
            if self.db.execute("SELECT 1 FROM model_actions WHERE comparison_id=?", (comparison_id,)).fetchone():
                raise ValueError("This comparison was already used for promotion.")
            return self.update(symbol, timeframe, current, confirmed_version, "PROMOTE", now, comparison_id)

    def rollback(self, symbol, timeframe, confirmed_version, now):
        with self.book.transaction():
            current = self.active(symbol, timeframe)
            if not current or current != confirmed_version:
                raise ValueError("Confirm the currently active model version.")
            row = self.db.execute("SELECT before_version FROM model_actions WHERE symbol=? AND timeframe=? "
                                  "AND action='PROMOTE' AND after_version=? ORDER BY id DESC LIMIT 1",
                                  (symbol, timeframe, current)).fetchone()
            return self.update(symbol, timeframe, current, row["before_version"] if row else None, "ROLLBACK", now)


def apply_model(bars, artifact, mode, action, reasons):
    if not artifact or len(bars) < WARMUP:
        return ("SELL" if action == "SELL" else "HOLD"), [*reasons, "Active model unavailable"], None, None
    matrix = features(swing_frame(bars))[-1:]
    if not np.isfinite(matrix).all():
        return ("SELL" if action == "SELL" else "HOLD"), [*reasons, "Model features unavailable"], None, None
    result = probabilities(matrix, artifact["parameters"])
    signal = actions(result, [action] if mode == "hybrid" else None)[0]
    return signal, [*reasons, "Calibrated model filter"], float(result[0]), artifact["version"]
