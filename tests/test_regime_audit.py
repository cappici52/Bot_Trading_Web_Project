import asyncio
import json
from types import SimpleNamespace

import httpx
import numpy as np
import pytest

from server import regime_audit as audit
from server.decisions import swing_frame
from server.main import create_app
from server.models import Bar, Settings


def test_folds_are_disjoint_and_leave_a_day_before_testing():
    folds = audit.windows((audit.END-audit.START)//audit.HOUR)
    assert len(folds) == 6 and folds[0][1] == 190*24
    assert all(a-fit == 24 and b-a == 90*24 for fit, a, b in folds)
    assert all(first[2] == second[1] for first, second in zip(folds, folds[1:]))
    assert folds[-1][2] == 730*24


def test_regime_signals_and_sell_priority():
    previous = SimpleNamespace(close=90, bb_low=91, rsi=29)
    row = SimpleNamespace(adx=25, ema_50=99, ema_200=98, ema_20=94, close=100,
                          macd=2, macd_signal=1, rsi=35, bb_low=91, bb_mid=101)
    assert audit.signal(row, previous, 99) == ("up", "BUY")
    assert audit.signal(row, previous, 100) == ("up", "HOLD")
    row.ema_50, row.ema_20 = 96, 101
    assert audit.signal(row, previous, 99) == ("down", "BUY")
    row.adx = 24
    assert audit.signal(row, previous, 99) == ("range", "BUY")
    row.close = 102
    assert audit.signal(row, previous, 99) == ("range", "SELL")


def bars():
    return [Bar(i*audit.HOUR, 100, 101, 99, 100, 5) for i in range(1, 601)]


def test_future_prices_cannot_change_past_actions_or_fitted_cap():
    data = bars()
    for i in range(376, 411):
        value = 100 + (i-376)*.1
        data[i] = Bar((i+1)*audit.HOUR, value, value+.4, value-.4, value, 5)
    data[410] = Bar(411*audit.HOUR, 103.4, 105, 103, 104.8, 5)
    cap, before = audit.actions(swing_frame(data), 376, 400, 600, Settings())
    assert before["up"][410] == "BUY"
    assert before["down"][410] == before["range"][410] == "SELL"
    data[451:] = [Bar(i*audit.HOUR, 200, 255, 180, 220, 30) for i in range(452, 601)]
    later, after = audit.actions(swing_frame(data), 376, 400, 600, Settings())
    assert later == cap
    for key in audit.RULES:
        assert before[key][:451] == after[key][:451]
    changed = swing_frame(data)
    changed.loc[376:, "atr"] = 100
    assert audit.actions(changed, 376, 400, 600, Settings())[0] == cap


def test_evaluate_includes_stress_and_does_not_promote_inactive_rules(monkeypatch):
    monkeypatch.setattr(audit, "FOLD", 48)
    result = audit.evaluate({"BTCUSDT": swing_frame(bars())}, 63)
    assert len(result["folds"]) == 6
    assert all(not r["passed"] and r["stress"]["closed"] == 0 for r in result["rows"].values())
    json.dumps(result, allow_nan=False)
    assert audit.lower_bound([np.full(48, .001)], 63) == pytest.approx(100*np.expm1(.048))


@pytest.mark.parametrize("failure", [dict(closed=29), dict(interval=[-1,2]), dict(net=0), dict(lower=0)])
def test_both_scenarios_must_qualify(failure):
    metrics = dict(closed=30, net=.1, lower=.01, interval=[.01, .3])
    assert audit.qualifies(dict(normal=metrics, stress=metrics))
    assert not audit.qualifies(dict(normal=metrics, stress=metrics | failure))


def test_no_double_counting_or_reuse(monkeypatch):
    events = []
    monkeypatch.setattr(audit, "journal", lambda _, event, **kw: events.append(dict(event=event, **kw)))
    assert audit.reserve([dict(event="validation_started", start=audit.END, end=audit.END+1, trials=60)], "x") == 63
    with pytest.raises(ValueError, match="reserved"):
        audit.reserve(events, "x")
    with pytest.raises(ValueError, match="reserved"):
        audit.reserve([dict(event="holdout_opened", start=audit.START, end=audit.START+1)], "x")


def test_regime_endpoint(tmp_path, monkeypatch):
    path = tmp_path/"report.json"
    monkeypatch.setattr("server.main.REGIME_REPORT", path)

    async def check():
        app = create_app(tmp_path/"test.db", live=False)
        async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://localhost") as c:
            assert (await c.get("/api/regime-audit")).json() is None
            path.write_text('{"trials":63}')
            assert (await c.get("/api/regime-audit")).json() == {"trials": 63}
            assert (await c.post("/api/regime-audit")).status_code == 405
    asyncio.run(check())
