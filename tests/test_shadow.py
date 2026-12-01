from math import sin

import pytest

from server.book import Book
from server.model_research import FEATURES, Models
from server.models import Bar, Settings
from server.shadow import PROMOTION_POLICY, ShadowRegistry, apply_model, compare_models, expectancy_interval, promotion_checks

HOUR = 3_600_000


def fixture_model(version, at, confidence):
    return {"version": version, "config": {"symbol": "BTCUSDT", "timeframe": "1h", "currency": "USDT",
                                          "dataset_end": at},
            "parameters": {"weights": [0] * len(FEATURES), "mean": [0] * len(FEATURES), "scale": [1] * len(FEATURES),
                           "intercept": 0, "calibration_weight": 0, "calibration_intercept": confidence}}


def series():
    return [Bar(i * HOUR, v, v + 1, v - 1, v, 100) for i in range(1, 341)
            for v in [100 + .02 * i + 4 * sin(i / 6)]]


def test_shadow_same_window_starts_after_both_datasets():
    champion = fixture_model("a" * 20, 270 * HOUR, 0)
    challenger = fixture_model("b" * 20, 250 * HOUR, 5)
    bars = series()
    with pytest.raises(ValueError, match="60 new"):
        compare_models(bars[:300], Settings(), champion, challenger)
    report = compare_models(bars, Settings(), champion, challenger)
    assert report["start"] == 270 * HOUR and report["bars"] == 71
    assert [row["time"] for row in report["champion_metrics"]["curve"]] == [
        row["time"] for row in report["challenger_metrics"]["curve"]
    ]
    assert report["eligible"] == all(report["checks"].values())


def test_promotion_requires_evidence_confirmation_and_supports_rollback(tmp_path):
    book = Book(tmp_path / "shadow.sqlite3")
    models = Models(book)
    registry = ShadowRegistry(book, models)
    first, second = "a" * 20, "b" * 20
    try:
        models.store(fixture_model(first, 250 * HOUR, 0), 1)
        models.store(fixture_model(second, 250 * HOUR, 5), 2)
        base = {"trade_count": 30, "net_return_pct": 1, "max_drawdown_pct": 1.5, "expectancy": 0.4}
        better = dict(base, net_return_pct=2, promotion_expectancy_interval=[0.1, 0.7])
        assert all(promotion_checks(base, better, better, Settings()).values())
        assert expectancy_interval([{"net_pnl": 1}] * 29) is None
        assert expectancy_interval([{"net_pnl": 1}] * 30) == [1.0, 1.0]
        assert not promotion_checks(base, dict(better, promotion_expectancy_interval=[0, 1]),
                                    better, Settings())["positive_confidence_interval"]
        assert not promotion_checks(base, better, dict(better, expectancy=-0.1), Settings())["passes_cost_stress"]
        report = {"champion": None, "challenger": first, "promotion_policy": PROMOTION_POLICY,
                  "champion_metrics": base, "challenger_metrics": better, "stress": better,
                  "settings": Settings().model_dump()}
        legacy = registry.record({"champion": None, "challenger": first, "eligible": True}, 3)
        with pytest.raises(ValueError, match="current promotion rules"):
            registry.promote(legacy["id"], first, 4)
        failed = registry.record(report | {"eligible": False}, 3)
        with pytest.raises(ValueError, match="did not pass"):
            registry.promote(failed["id"], first, 4)
        approved = registry.record(report | {"eligible": True}, 5)
        with pytest.raises(ValueError, match="exact challenger"):
            registry.promote(approved["id"], second, 6)
        assert registry.promote(approved["id"], first, 7)["version"] == first
        passed = registry.record(report | {"champion": first, "challenger": second, "eligible": True}, 8)
        assert registry.promote(passed["id"], second, 9)["version"] == second
        assert registry.rollback("BTCUSDT", "1h", second, 10)["version"] == first
        assert registry.rollback("BTCUSDT", "1h", first, 11)["version"] is None
        assert registry.active("BTCUSDT", "1h") is None
        with pytest.raises(ValueError, match="already used"):
            registry.promote(approved["id"], first, 12)
        assert [row["action"] for row in registry.overview()["actions"]] == ["ROLLBACK", "ROLLBACK", "PROMOTE", "PROMOTE"]
        assert not book.fills()
    finally:
        book.db.close()


def test_missing_model_holds_entries_but_allows_technical_exit():
    assert apply_model([], None, "hybrid", "BUY", [])[0] == "HOLD"
    assert apply_model([], None, "hybrid", "SELL", [])[0] == "SELL"
    augmented = apply_model(series(), fixture_model("a" * 20, 0, 5), "hybrid", "BUY", [])
    assert augmented[0] == "BUY" and augmented[2] > .60 and augmented[3] == "a" * 20
