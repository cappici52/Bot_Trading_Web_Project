import asyncio
import json

import httpx
import numpy as np
import pandas as pd
import pytest

from server import allocation_audit as audit
from server.main import create_app
from server.models import Settings


def test_previous_day_only():
    frame = pd.DataFrame({"close":np.arange(1., 41*24+1)})
    state = audit.regimes(frame)
    assert state[-1] == "up"
    frame.loc[39*24:, "close"] = 1
    updated = audit.regimes(frame)
    assert np.array_equal(state[:40*24], updated[:40*24])
    assert updated[-1] != "up"


def test_rebalance_costs_and_latency():
    prices = np.full((4*24,3,2),100.)
    states = np.repeat(["up","range","range","down"],24)
    changes, result = audit.replay(prices,states,Settings())
    assert result["batches"] == 3
    assert np.flatnonzero(changes).tolist() == [1,25,73]
    assert result["cost"] == pytest.approx(-result["net"]*100)
    assert result["cost"] == pytest.approx(15,abs=.01)
    stress = audit.replay(prices,states,audit.cost_stress(Settings()))[1]
    assert stress["cost"] > result["cost"]
    passive = audit.replay(prices,states,Settings(),.2)[1]
    assert passive["batches"] == 2 and passive["cost"] == pytest.approx(6)


def test_match_recovers_constant_weight_and_cash():
    prices = np.repeat(np.linspace(100,115,96)[:,None,None],6,axis=1).reshape(96,3,2)
    for key, weight in audit.WEIGHTS.items():
        assert audit.match(prices,np.repeat(key,96),Settings()) == pytest.approx(weight,abs=.001)


def test_future_mutation_preserves_first_window_and_next_weight(monkeypatch):
    monkeypatch.setattr(audit,"TRAIN",48)
    monkeypatch.setattr(audit,"FOLD",48)
    size = 50*24
    frame = pd.DataFrame({"time":np.arange(size)*audit.HOUR, "open":np.arange(size)+100.,
                          "close":np.arange(size)+101.})
    frames = dict.fromkeys(audit.SYMBOLS,frame)
    result = audit.evaluate(frames,66)
    assert sum(result["days"].values()) == 12
    assert len(result["folds"]) == 6
    json.dumps(result,allow_nan=False)
    frame.loc[size-5*48:,["open","close"]] = 12.
    changed = audit.evaluate(frames,66)
    assert result["folds"][0] == changed["folds"][0]
    assert result["folds"][1]["weight"] == changed["folds"][1]["weight"]
    for case in ("normal","stress"):
        for name in ("active","passive"):
            row = result[case][name]
            assert np.prod([1+v/100 for v in row["by_state"].values() if v is not None]) == pytest.approx(1+row["net"]/100)


def test_report_read_only(tmp_path,monkeypatch):
    path = tmp_path/"audit.json"
    monkeypatch.setattr("server.main.ALLOCATION_REPORT",path)
    async def check():
        app = create_app(tmp_path/"test.db",live=False)
        async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app),base_url="http://localhost") as c:
            assert (await c.get("/api/allocation-audit")).json() is None
            path.write_text('{"trials":66}')
            assert (await c.get("/api/allocation-audit")).json() == {"trials":66}
            assert (await c.post("/api/allocation-audit")).status_code == 405
    asyncio.run(check())
