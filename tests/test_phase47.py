import json
import pytest
from fastapi import HTTPException, Response
from server import phase28, phase47
from server.rules47 import compare


def test_report_read_only(tmp_path,monkeypatch):
    path = tmp_path/"holding.json"
    monkeypatch.setattr(phase47,"FILE",path)
    for data in (None, '{"early":{}}', 'broken'):
        if data is not None:
            path.write_text(data)
        with pytest.raises(HTTPException) as error:
            phase28.phase47(Response())
        assert error.value.status_code == 503
        if data is None:
            assert not path.exists()
    one = compare([dict(gross=.02,combined=True,trend=True)])
    path.write_text(json.dumps(dict(early=one,late=one)))
    response = Response()
    assert phase28.phase47(response)["early"] == one
    assert response.headers["Cache-Control"] == "no-store"


def test_multi_trade_units_accounting():
    prices = [100,110,115,102,95,130,120]
    rows = [dict(gross=b/a-1,combined=i in (0,3,4),trend=i in (0,1,3,4,5))
            for i,(a,b) in enumerate(zip(prices,prices[1:]))]
    for mode,pairs in {"daily":[(0,1),(3,4),(4,5)],"merge":[(0,1),(3,5)],
                       "trend":[(0,2),(3,6)],"passive":[(0,6)]}.items():
        stats = compare(rows)["stats"][mode]
        for key,fee in (("net",.0015),("stress",.00225)):
            cash, costs = 1., 0.
            for start,end in pairs:
                units = cash/(prices[start]*(1+fee))
                costs += units*(prices[start]+prices[end])*fee
                cash = units*prices[end]*(1-fee)
            assert stats[key] == pytest.approx(cash-1)
            if key=="net":
                assert stats["costs"] == pytest.approx(costs)
