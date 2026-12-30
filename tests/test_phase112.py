import pytest

from server.freeze112 import FIRST, fit, protocol
from server.phase111 import screen
from server.phase112 import accept, checks, concentration, streak


def test_frozen_predictions_match_and_ignore_future_returns():
    rows = [dict(symbol="BTCUSDT", kind="retest", market="up", start=FIRST+i, end=FIRST+i+1,
                 x=[i, i % 3], net=i-47) for i in range(110)]
    model = fit(rows, 2024)
    _, scored = screen(rows, rows)
    assert [accept(model, dict(r, net=-999)) for r in rows] == [r["keep"] for r in scored]
    with pytest.raises(ValueError):
        fit([dict(rows[0], symbol="GRTUSDT"), *rows], 2024)
    assert not set(protocol()["train"]) & set(protocol()["test"])


def test_loss_sequences_sorted_by_exit_and_group_profit():
    events = [dict(symbol=s, end=t, pnl=p) for s, t, p in
              [("C", 3, 7), ("B", 2, -1), ("A", 1, -2), ("D", 4, -5), ("A", 5, 5)]]
    assert streak(events) == {"longest": 2, "worst": -5}
    coins = concentration(events, "symbol", ["E"])
    assert coins["share"] == pytest.approx(.7)
    assert coins["groups"]["E"]["n"] == 0
    assert concentration([], "symbol")["share"] is None


def test_gate_boundaries_and_no_positive_contributions():
    results = [dict(scale=i, filtered=dict(n=50, net=.1)) for i in (1, 2)]
    assert all(checks(results, [.01], .5, .5).values())
    results[0]["filtered"]["n"] = 49
    results[1]["filtered"]["net"] = 0
    assert not any(checks(results, [0], None, .51).values())
