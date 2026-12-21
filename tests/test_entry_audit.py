import asyncio
import json

import httpx
import pandas as pd
import pytest

from server import entry_audit as audit
from server.main import create_app


def test_signal_filter_keeps_exits_and_rejects_unknowns():
    estimates = {audit.BANDS[1]: {"allow": True}}
    actions = ["BUY"]*5 + ["SELL", "HOLD"]
    values = [24, 25, 34.9, 35, float("nan"), 10, 30]
    assert audit.filter_entries(actions, values, estimates) == [
        "HOLD", "BUY", "BUY", "HOLD", "HOLD", "SELL", "HOLD"]


@pytest.mark.parametrize("count,stressed,allowed", [(29, 1, False), (30, 0, False), (30, 1, True)])
def test_fit_uses_signal_regime_and_both_costs(monkeypatch, count, stressed, allowed):
    config = audit.Settings()
    frame = pd.DataFrame({"time": range(4), "adx": [28, 40, 40, 40]})
    monkeypatch.setattr(audit, "signals", lambda *_: ([], ["BUY", "HOLD", "HOLD", "HOLD"]))

    def replay(frame, actions, start, end, settings, *args):
        pnl = 2 if settings.fee_bps == config.fee_bps else stressed
        return {"trades": [{"entry_time": 2, "net_pnl": pnl, "quantity": 1}]*count,
                "fills": [{"time": 2, "price": 99, "fee": 1}, {}]*count + [{"time": 3}]}

    monkeypatch.setattr(audit, "score", replay)
    table = audit.estimate({"BTCUSDT": frame}, config)
    assert table[audit.BANDS[1]]["allow"] is allowed
    assert table[audit.BANDS[1]]["normal"] == 200
    assert table[audit.BANDS[2]]["normal_count"] == 0


def test_forward_is_disjoint_and_closed(monkeypatch):
    train = pd.DataFrame({"time": range(audit.CUTOFF-1500*audit.HOUR, audit.CUTOFF, audit.HOUR)})
    forward = pd.DataFrame({"time": range(audit.START, audit.END, audit.HOUR)})
    windows = ({"s": train}, {"s": forward})
    monkeypatch.setattr(audit, "time", lambda: audit.END/1000)
    audit.check_windows(*windows, [dict(event="validation_started", end=audit.START)])
    with pytest.raises(ValueError, match="reserved"):
        audit.check_windows(*windows, [dict(event="holdout_opened", start=audit.START, end=audit.END)])
    monkeypatch.setattr(audit, "time", lambda: audit.END/1000-1)
    with pytest.raises(ValueError, match="closed"):
        audit.check_windows(*windows, [])


def test_window_excludes_future_and_fails_closed_on_gap(tmp_path):
    path = tmp_path/"bars.json"
    rows = [[i*audit.HOUR, 1, 2, 1, 1, 2] for i in range(1, 602)]
    data = dict(source="Binance", timeframe="1h", start=audit.HOUR, end=602*audit.HOUR,
                bars=dict.fromkeys(audit.SYMBOLS, rows))

    def load():
        path.write_text(json.dumps(data))
        frames, _ = audit.load_window(path, audit.HOUR, 601*audit.HOUR)
        return frames

    frames = load()
    rows[-1][1:5] = [100, 200, 100, 100]
    for symbol, frame in load().items():
        pd.testing.assert_frame_equal(frame, frames[symbol])
    result = audit.evaluate(frames, audit.Settings(), {}, 60)
    assert not result["passed"] and result["rows"]["filtered"]["normal"]["closed"] == 0
    json.dumps(result, allow_nan=False)
    rows.pop(10)
    with pytest.raises(ValueError, match="Incomplete"):
        load()


def test_route_read_only(tmp_path, monkeypatch):
    path = tmp_path/"report.json"
    monkeypatch.setattr("server.main.ENTRY_REPORT", path)

    async def check():
        app = create_app(tmp_path/"test.db", live=False)
        async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://localhost") as c:
            assert (await c.get("/api/entry-audit")).json() is None
            path.write_text('{"passed":false}')
            assert (await c.get("/api/entry-audit")).json() == {"passed": False}
            assert (await c.post("/api/entry-audit")).status_code == 405
    asyncio.run(check())
