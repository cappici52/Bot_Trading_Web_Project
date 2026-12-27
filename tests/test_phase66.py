import pandas as pd
import pytest
from server import phase66 as study


def test_lag_and_future_invariance():
    close = pd.DataFrame({study.base.BTC: range(1, 81), "A": [10, 20]*40})
    trend, scale = study.signals(close)
    assert trend[60] and 0 < scale.at[60, "A"] < 1
    close.loc[59:] = 1
    changed, smaller = study.signals(close)
    pd.testing.assert_frame_equal(scale.loc[:60], smaller.loc[:60])
    assert changed[60] and not changed[61]
    assert not trend[50] and trend[51]


def test_protections_only_reduce_existing_weights():
    plans = {t: {"A": 1/3, "B": 1/3} for t in (0, 1)}
    trend = pd.Series([True, False])
    factors = pd.DataFrame({"A": [.5, .5], "B": [1., 1.]})
    def apply(rule):
        return study.protect(plans, trend, factors, rule)
    assert apply("combined") == {0: {"A": .075, "B": .15}, 1: {}}
    assert apply("cap")[1]["A"] == .15
    assert apply("vol")[1]["A"] == 1/6
    assert apply("trend") == {0: plans[0], 1: {}}
    assert apply("original") == plans
    factors.at[0, "A"] = float("nan")
    with pytest.raises(ValueError):
        apply("combined")


def test_panel_tracks_cash_and_unchanged_baseline(monkeypatch):
    close = pd.DataFrame({study.base.BTC: range(100, 260), "A": range(1, 161)}, dtype=float)
    prices = close.iloc[92:]
    monkeypatch.setattr(study.base, "inputs", lambda key: (prices, close, close*2e6))
    rows = study.panel("dev")["rows"]
    assert rows["combined"]["history"][0]["weights"] == {"A": .15}
    assert rows["original"]["history"][0]["weights"] == {"A": 1/3}
    for row in rows.values():
        for event in row["history"]:
            assert event["cash"] == pytest.approx(event["value"]*(1-sum(event["weights"].values())))
