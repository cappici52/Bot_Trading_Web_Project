import asyncio
import json

import httpx
import numpy as np
import pandas as pd
import pytest

from server import sideways_audit as audit
from server.main import create_app


def history():
    timestamp = audit.START + np.arange(50*6)*4*audit.HOUR
    frame = pd.DataFrame(dict(time=timestamp,open=100.,high=101.,low=99.,close=100.,volume=5.))
    frame.loc[30*6:31*6-1,["close","high","volume"]] = [105.,106.,10.]
    frame.loc[31*6:32*6-1,["close","high"]] = [103.,104.]
    return frame


def test_breakout_uses_prior_level_and_requires_both_filters():
    btc = history()
    daily = audit.daily_features(btc)
    assert daily.level.iloc[30] == 101 and daily.strong.iloc[30]
    assert audit.confirmation(daily,31) is None
    assert audit.confirmation(daily,32) == 101
    assert audit.diagnostics(daily,30) == dict(events=1,strong=1,confirmed=1,failed=1,confirmed_failed=1)
    btc.loc[180:185,"volume"] = 1.
    assert not audit.daily_features(btc).strong.iloc[30]
    btc = history()
    btc.loc[180:185,["open","high","low","close"]] = [101.,101.2,101.,101.1]
    assert not audit.daily_features(btc).strong.iloc[30]
    with pytest.raises(ValueError,match="Incomplete"):
        audit.daily_features(btc.iloc[:-1])


def test_future_outcomes_do_not_change_entry_and_failed_level_exits():
    btc = history()
    states = np.repeat("up",50)
    def orders():
        return audit.targets(audit.daily_features(btc),states,30,35,"combined")[::6].tolist()
    assert orders() == ["down","down","up","down","down"]
    btc.loc[192:,["close","high"]] = [103.,104.]
    assert orders() == ["down","down","up","up","up"]
    assert audit.diagnostics(audit.daily_features(btc),30)["failed"] == 0


def test_spacing_only_delays_increases_and_cash_skips_sideways():
    states = np.array(["down","range","range","up","up","up","down"])
    def plan(key):
        return audit.targets(None,states,1,7,key)[::6].tolist()
    assert plan("baseline") == states[1:].tolist()
    assert plan("cash") == ["down","down","up","up","up","down"]
    assert plan("spacing") == ["down","range","range","range","up","down"]


def test_summary_resets_windows_and_compares_same_calendar(monkeypatch):
    monkeypatch.setattr(audit,"WINDOW",3)
    report = audit.evaluate(dict.fromkeys(audit.SYMBOLS,history()),70)
    assert len(report["folds"]) == 6
    assert report["folds"][-1]["end"] == audit.START+50*24*audit.HOUR
    for label in ("normal","stress"):
        for key in audit.RULES:
            net = np.prod([1+f[label][key]/100 for f in report["folds"]])
            assert net == pytest.approx(1+report[label][key]["net"]/100)
    assert report["stress"]["baseline"]["cost"] > report["normal"]["baseline"]["cost"]
    json.dumps(report,allow_nan=False)


def test_report_is_read_only(tmp_path,monkeypatch):
    path = tmp_path/"report.json"
    monkeypatch.setattr("server.main.SIDEWAYS_REPORT",path)
    async def check():
        app = create_app(tmp_path/"test.db",live=False)
        async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app),base_url="http://localhost") as c:
            assert (await c.get("/api/sideways-audit")).json() is None
            path.write_text('{"trials":70}')
            assert (await c.get("/api/sideways-audit")).json() == {"trials":70}
            assert (await c.post("/api/sideways-audit")).status_code == 405
    asyncio.run(check())
