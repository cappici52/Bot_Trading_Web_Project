import json
from dataclasses import replace
from math import sin
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from server import model_experiment as experiment
from server.decisions import swing_frame
from server.models import Bar, Settings
from server.research_history import HOUR


def bars():
    return [Bar(i * HOUR, price, price + 1, price - 1, price, 100 + i % 20)
            for i in range(1, 261) for price in [100 + i / 30 + sin(i / 4)]]


def test_cross_asset_features_only_use_synchronized_closed_bars():
    candles = bars()
    own = swing_frame(candles)
    btc = swing_frame([replace(bar, close=bar.close + .25) if index >= 230 else bar
                       for index, bar in enumerate(candles)])
    features = experiment.study_features(own, own)
    changed = experiment.study_features(own, btc)
    np.testing.assert_allclose(features[:230], changed[:230], equal_nan=True)
    assert features[230, 10] != changed[230, 10]
    shifted = swing_frame([replace(b, high=b.high+5, close=b.close+4) if i >= 230 else b
                           for i,b in enumerate(candles)])
    np.testing.assert_allclose(features[:230], experiment.study_features(shifted, shifted)[:230], equal_nan=True)
    costly = experiment.study_features(own, own, Settings(fee_bps=100))
    assert costly[229, 15] > features[229, 15]
    with pytest.raises(ValueError, match="same UTC"):
        experiment.study_features(own.iloc[:-1], btc.iloc[1:].reset_index(drop=True))


def test_barrier_label_uses_next_open_and_stop_first():
    frame = pd.DataFrame({"open": [50, 100, 100, 100, 106, 106], "high": [51, 106, 101, 101, 108, 108],
                          "low": [49, 95, 99, 99, 105, 105]}, dtype=float)
    signals = ["BUY", "HOLD", "HOLD", "HOLD", "HOLD", "HOLD"]
    settings = Settings(latency_ms=0, trailing_stop_pct=0, fee_bps=0, spread_bps=0, slippage_bps=0)
    result, purge = experiment.barrier_labels(frame, signals, settings)
    assert purge == 1 + experiment.HORIZON
    assert result[0] == 0    # Both barriers touch in the entry bar.
    frame.loc[1, "low"] = 99
    result, _ = experiment.barrier_labels(frame, signals, settings)
    assert result[0] == 1
    frame.loc[1, "high"] = 101
    frame.loc[4, "open"] = 100.01
    result, _ = experiment.barrier_labels(frame, signals, settings)
    assert np.isnan(result).all()
    assert experiment.barrier_labels(frame, signals, Settings(latency_ms=1))[1] == purge + 1
    assert all(right[0] - left[1] >= purge for left, right in
               zip(experiment.windows(1500, purge), experiment.windows(1500, purge)[1:]))


def test_study_seals_and_opens_a_holdout_once(tmp_path, monkeypatch):
    frames = pd.DataFrame({"time": np.arange(1, 2101) * HOUR})
    monkeypatch.setattr(experiment, "load_frames", lambda path: ({"BTCUSDT": frames}, "dataset"))
    opens = []

    def validate(training, start, _settings, prior):
        assert prior == 0
        assert len(training["BTCUSDT"]) == start
        assert training["BTCUSDT"].time.iloc[-1] < cutoff
        return {"validation": [{"family": "ensemble", "threshold": .55, "eligible": True}], "trials": 10}

    def evaluate_holdout(_frames, start, _settings, chosen):
        opens.append((start, chosen["threshold"]))
        return {"finished": True}

    monkeypatch.setattr(experiment, "run_validation", validate)
    monkeypatch.setattr(experiment, "run_holdout", evaluate_holdout)
    cutoff = 1601 * HOUR
    history = Path("not-read.json")
    report, selected = experiment.study(history, cutoff, False, tmp_path)
    assert selected["family"] == "ensemble" and json.loads(report.read_text())["trials"] == 10
    assert not opens
    experiment.study(history, cutoff, True, tmp_path)
    with pytest.raises(ValueError, match="overlaps"):
        experiment.study(history, cutoff, True, tmp_path)
    assert opens == [(1600, .55)]


def test_read_only_validation_summary(tmp_path):
    from server.validation_report import latest

    assert latest(tmp_path) is None
    key = "a"*20
    events = [{"event":"validation_started", "id":key, "start":101, "end":200},
              {"event":"holdout_opened", "id":key, "start":101, "end":200}]
    (tmp_path/"attempts.jsonl").write_text("\n".join(map(json.dumps, events)))
    (tmp_path/f"{key}-holdout.json").write_text("must never be read")
    assets = {symbol: {"trade_count":2, "net_return_pct":1, "max_drawdown_pct":3}
              for symbol in experiment.SYMBOLS}
    report = {"study":experiment.STUDY_VERSION, "protocol_sha256":experiment.protocol_digest(),
              "baselines":[{"technical":assets, "technical_barrier":assets, "start":1, "end":101}],
              "validation":[], "trials_including_prior_attempts":53, "selected":None}
    (tmp_path/f"{key}.json").write_text(json.dumps(report))
    result = latest(tmp_path)
    assert result["opened"] and not result["qualified"]
    assert result["rows"][0]["net_return_pct"] == pytest.approx(1)
    assert result["rows"][0]["closed_trades"] == 6
    report["protocol_sha256"] = "outdated"
    (tmp_path/f"{key}.json").write_text(json.dumps(report))
    assert latest(tmp_path) is None
