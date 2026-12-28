import json
import pandas as pd
import pytest

from server import archive76, phase75, phase76
from server.phase75 import DAY, MINUTE


def test_locked_dates_and_protocol(tmp_path,monkeypatch):
    monkeypatch.setattr(archive76,"ROOT",tmp_path)
    archive76.register()
    assert len(archive76.MONTHS)==16
    assert archive76.MONTHS[-1]+pd.DateOffset(months=1)==pd.Timestamp("2022-04-01",tz="UTC")
    (tmp_path/"protocol.json").write_text("{}")
    with pytest.raises(ValueError,match="Protocol"):
        archive76.register()


def test_only_macro_controls_replication(monkeypatch):
    import numpy as np
    symbol = "BTCUSDT"
    times = [DAY+MINUTE,9*DAY+MINUTE,17*DAY+MINUTE]
    trades = [(t,symbol,np.full((10081,4),100.),1.) for t in times]
    monkeypatch.setattr(phase75,"prepare",lambda *args:trades)
    def context(asset,btc,closes,t):
        return dict(state="up",week=-.01,day=[-.01,0.,None][times.index(t)],
                    dip=.3,hour=-.01,volume=2.,position=.1)
    monkeypatch.setattr(phase75,"context",context)
    frames = {symbol:pd.DataFrame(index=pd.RangeIndex(0,25*DAY,MINUTE))}
    p = phase75.panel(frames,None,0,25*DAY,macro_only=True)
    assert list(p["scores"])==["original","macro"]
    assert [r["why"] for r in p["rows"]]==["macro","accepted","missing"]
    assert p["scores"]["macro"]["n"]==1
    assert p["removed"]["n"]==2
    assert "coverage" in p["failed"] and "count" in p["failed"]
    assert p["scores"]["macro"]["stress"]<p["scores"]["macro"]["net"]
    prior = phase75.panel(frames,None,0,25*DAY)
    assert prior["scores"]["macro"]==p["scores"]["macro"]
    assert prior["scores"]["full"]["n"]==0


def test_reject_inconsistent_saved_verdict(tmp_path,monkeypatch):
    monkeypatch.setattr(archive76,"ROOT",tmp_path)
    monkeypatch.setattr(phase76,"ROOT",tmp_path)
    path = tmp_path/"report.json"
    monkeypatch.setattr(phase76,"FILE",path)
    path.write_text(json.dumps(dict(plan=archive76.PLAN,passed=True,
                                   panels={"repeat":{"failed":["edge"]}})))
    with pytest.raises(ValueError,match="Invalid replication"):
        phase76.run()
