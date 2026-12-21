import asyncio
import json

import httpx
import numpy as np
import pandas as pd
import pytest

from server import resilience_audit as audit
from server.main import create_app


def test_windows_cover_each_day_once_without_holdout():
    origin = audit.day_start("2020-11-01")
    spans = list(audit.windows(origin))
    assert len(spans)==35
    assert origin+spans[0][1]*4*audit.HOUR == audit.START
    assert origin+spans[-1][2]*4*audit.HOUR == audit.END
    assert all(a[2]==b[1] for a,b in zip(spans,spans[1:]))
    assert all(a%6==0 and b%6==0 and b>a for _,a,b in spans)


def test_bootstrap_includes_initial_drawdown_and_is_repeatable():
    result = audit.simulate(np.full(42,-.001),103)
    assert result["loss"]==result["severe"]==100
    assert result["drawdown95"] == pytest.approx(-100*np.expm1(-365*6*.001))
    data = np.sin(np.arange(84))*.01
    assert audit.simulate(data,105)==audit.simulate(data,105)
    assert audit.simulate(np.zeros(42),3)["loss"]==0
    with pytest.raises(ValueError):
        audit.simulate(np.zeros(43))


def test_asset_flows_reconcile_and_removing_winner_drops_return():
    prices = np.full((60,3,2),100.)
    prices[2:,0,:] = 125
    states = np.repeat("up",60)
    config = audit.Settings()
    _, row = audit.replay(prices,states,config,bars_per_day=6)
    assert sum(row["asset_pnl"]) == pytest.approx(row["net"]*config.usdt_capital/100)
    assert row["asset_pnl"][0]>0>row["asset_pnl"][1]
    assert audit.replay(prices[:,1:],states,config,bars_per_day=6)[1]["net"]<0


def test_reports_link_and_keep_forward_separate(monkeypatch):
    monkeypatch.setattr(audit,"windows",lambda origin: [(2021,366,366+2190),(2022,366+2190,366+2190+60)])
    times = np.arange(366+2190+60)
    frame = pd.DataFrame(dict(time=times*4*audit.HOUR, open=times+100., close=times+101.))
    data = audit.evaluate(dict.fromkeys(audit.SYMBOLS,frame),paths=10)
    json.dumps(data,allow_nan=False)
    assert "forward" not in data and sum(data["days"].values())==375
    for label in ("normal","stress"):
        row = data[label]
        assert row["years"][1]["active"]["net"] == pytest.approx(row["after2021"])
        assert np.prod([1+y["active"]["net"]/100 for y in row["years"]]) == pytest.approx(1+row["active"]["net"]/100)
        assert row["assets"]["BTCUSDT"]["without"] == pytest.approx(row["active"]["net"])


def test_route_read_only(tmp_path,monkeypatch):
    path = tmp_path/"resilience.json"
    monkeypatch.setattr("server.main.RESILIENCE_REPORT",path)
    async def check():
        app = create_app(tmp_path/"test.db",live=False)
        async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app),base_url="http://localhost") as c:
            assert (await c.get("/api/resilience-audit")).json() is None
            path.write_text('{"normal":{}}')
            assert (await c.get("/api/resilience-audit")).json()=={"normal":{}}
            assert (await c.post("/api/resilience-audit")).status_code==405
    asyncio.run(check())
