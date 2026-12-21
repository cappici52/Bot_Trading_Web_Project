import asyncio
import json

import httpx
import numpy as np
import pytest

from server import research_history, timeframe_audit as audit
from server.decisions import swing_frame
from server.main import create_app
from server.market_data.types import LIVE_INTERVALS
from server.models import Bar, Settings


def bars(count):
    return [Bar(audit.START+i*audit.STEP, 100, 101, 99, 100, 5) for i in range(count)]


@pytest.mark.parametrize("length", [4, 16, 96])
def test_only_complete_higher_timeframes_are_visible(length):
    data = bars(length*3-1)
    data[length] = Bar(data[length].time, 100, 200, 80, 150, 10)
    frame = swing_frame(data)
    step = length*audit.STEP
    higher = audit.aggregate(frame, step)
    assert len(higher) == 2
    assert higher.volume.tolist() == [length*5, length*5+5]
    visible = audit.align(frame, higher, step)
    assert visible.high.iloc[:length-1].isna().all()
    assert visible.high.iloc[length-1:2*length-1].eq(101).all()
    assert visible.high.iloc[2*length-1:].eq(200).all()


def test_future_data_does_not_rewrite_earlier_decisions():
    data = bars(60*96)
    for i, bar in enumerate(data):
        value = 100 + .01*i + np.sin(i/10)
        data[i] = Bar(bar.time, value, value+.5, value-.5, value, 5)
    boundary = len(data)-75
    before = audit.plans(swing_frame(data), Settings())[2]
    for i in range(boundary, len(data)):
        data[i] = Bar(data[i].time, 30, 60, 20, 40, 5)
    after = audit.plans(swing_frame(data), Settings())[2]
    assert before[:boundary] == after[:boundary]
    assert before[boundary:] != after[boundary:]


def test_holding_caps_share_entry_and_leave_protection_active():
    frame = swing_frame(bars(192))
    actions = ["BUY"] + ["HOLD"]*191
    def replay(key):
        return audit.sample({"s":frame}, {"s":(None,None,actions)}, key, 0, len(frame), Settings())
    shorter, longer = replay("shorter"), replay("longer")
    for result, hours in [(shorter,4), (longer,24)]:
        trade = result[1][0]
        assert trade["entry_time"] == audit.START + 2*audit.STEP
        assert trade["exit_time"]-trade["entry_time"] == hours*audit.HOUR
        assert result[3] == pytest.approx(-trade["net_pnl"])
    frame.loc[4,"low"] = 80
    assert replay("longer")[1][0]["exit_reason"] == "Protective stop"
    assert not replay("hold")[1] and replay("hold")[3] > 0


def test_fifteen_minute_export_is_research_only(monkeypatch):
    assert "15m" not in LIVE_INTERVALS
    async def get(client, path, **params):
        if path == "time":
            return {"serverTime":audit.START+audit.HOUR}
        assert params["interval"] == "15m" and params["limit"] == 4
        return [[audit.START+i*audit.STEP, 100, 101, 99, 100, 5] for i in range(4)]
    monkeypatch.setattr(research_history, "get", get)
    export = asyncio.run(research_history.fetch_history(None, audit.START, audit.START+audit.HOUR, "15m"))
    assert export["timeframe"] == "15m" and len(export["bars"]["BTCUSDT"]) == 4
    with pytest.raises(ValueError, match="closed"):
        asyncio.run(research_history.fetch_history(None, audit.START, audit.START+2*audit.HOUR, "15m"))


def test_six_windows_and_no_qualification_without_trades(monkeypatch):
    monkeypatch.setattr(audit, "FOLD", 96)
    report = audit.evaluate({"s":swing_frame(bars(60*96))}, 65)
    assert len(report["folds"]) == 6
    assert all(not r["passed"] for r in report["rows"].values())
    assert report["rows"]["hold"]["stress"]["cost"] > report["rows"]["hold"]["normal"]["cost"]
    json.dumps(report, allow_nan=False)


def test_report_is_read_only(tmp_path, monkeypatch):
    path = tmp_path/"report.json"
    monkeypatch.setattr("server.main.TIMEFRAME_REPORT", path)

    async def check():
        app = create_app(tmp_path/"test.db", live=False)
        async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://localhost") as c:
            assert (await c.get("/api/timeframe-audit")).json() is None
            path.write_text('{"trials":65}')
            assert (await c.get("/api/timeframe-audit")).json() == {"trials":65}
            assert (await c.post("/api/timeframe-audit")).status_code == 405
    asyncio.run(check())
