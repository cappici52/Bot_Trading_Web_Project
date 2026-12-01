from dataclasses import replace
from math import sin

import numpy as np
import pytest

from server.book import Book
from server.decisions import swing_frame
from server.model_research import HORIZON, Models, features, fit, labels, train
from server.models import Bar, Settings

HOUR = 3_600_000


def sample():
    return [Bar(i * HOUR, p, p + 1, p - 1, p, 200 + i % 31) for i in range(1, 541)
            for p in [100 + .02 * i + 3 * sin(i / 8) + sin(i / 2)]]


def test_model_features_are_causal_and_labels_respect_latency():
    bars = sample()
    config = Settings(latency_ms=10)
    prefix = swing_frame(bars[:390])
    full = swing_frame(bars)
    np.testing.assert_allclose(features(prefix)[-1], features(full)[389])
    target, purge = labels(full, config)
    assert purge == 5 and np.isnan(target[-purge:]).all()
    assert len(set(target[:-purge])) == 2
    at = 389
    shifted = swing_frame([replace(bar, close=bar.close * 3, open=bar.open * 3)
                           if i > at else bar for i, bar in enumerate(bars)])
    np.testing.assert_allclose(features(shifted)[:at + 1], features(full)[:at + 1], equal_nan=True)

    for latency, delay in ((0, 1), (10, 2)):
        settings = Settings(latency_ms=latency, fee_bps=0, spread_bps=0, slippage_bps=0)
        target, width = labels(full, settings)
        expected = full.open.iloc[at + delay + HORIZON] > full.open.iloc[at + delay]
        assert width >= HORIZON and width == delay + HORIZON
        assert target[at] == expected
        changed = full.copy()
        changed.loc[at + delay, "open"] = full.open.iloc[at + width] * (.5 if not expected else 2)
        altered, _ = labels(changed, settings)
        assert altered[at] != target[at]
        assert np.array_equal(altered[:at - HORIZON], target[:at - HORIZON])


def test_scaler_is_fit_only_on_training_bars():
    pytest.importorskip("sklearn")
    frame = swing_frame(sample())
    matrix = features(frame)
    target, purge = labels(frame, Settings())
    boundary = 450
    model = fit(matrix, target, boundary, purge)
    train_end = model["last_training_row"]
    calibration_end = model["last_calibration_row"]
    assert train_end + purge < calibration_end
    assert calibration_end + purge < boundary
    later_features = matrix.copy()
    later_features[train_end + 1:] += 100
    perturbed = fit(later_features, target, boundary, purge)
    assert perturbed["mean"] == model["mean"]
    assert perturbed["scale"] == model["scale"]
    assert perturbed["weights"] == model["weights"]


def test_model_artifact_and_validation_do_not_depend_on_holdout(tmp_path):
    pytest.importorskip("sklearn")
    bars = sample()
    config = Settings()
    artifact = train(bars, config, "BTCUSDT", "USDT", "1h")
    final = artifact["report"]["final"]
    assert final["last_calibration_close"] + artifact["config"]["purge"] * HOUR <= final["start"]
    assert {"technical", "buy_and_hold", "ema", "ml_only", "hybrid"} == set(final["strategies"])
    assert 0 <= final["classification"]["brier"] <= 1
    changed = [replace(bar, open=bar.open * 2, high=bar.high * 2, low=bar.low * 2, close=bar.close * 2)
               if bar.time >= final["start"] else bar for bar in bars]
    updated = train(changed, config, "BTCUSDT", "USDT", "1h")
    assert updated["parameters"] == artifact["parameters"]
    assert updated["report"]["folds"] == artifact["report"]["folds"]
    assert updated["version"] != artifact["version"]
    book = Book(tmp_path / "models.sqlite3")
    models = Models(book)
    try:
        models.store(artifact, 100)
        models.store(artifact, 200)
        assert models.get(artifact["version"]) == artifact
        assert len(models.list()) == 1
    finally:
        book.db.close()
