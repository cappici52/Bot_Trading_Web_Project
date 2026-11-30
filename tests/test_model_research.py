from dataclasses import replace
from math import sin

import numpy as np
import pytest

from server.book import Book
from server.decisions import swing_frame
from server.model_research import Models, features, labels, train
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
