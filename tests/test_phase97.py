import numpy as np
import pandas as pd
import pytest

from server import archive97, phase97 as study
from server.phase96 import BASE, MODEL, SWING, Signal

D = study.DAY


def test_registered_quarters_are_disjoint_and_precede_phase95():
    windows = [archive97.bounds(k) for k in archive97.STARTS]
    assert all(b<=c for (_,b),(c,_) in zip(windows,windows[1:]))
    assert windows[-1][1]==int(pd.Timestamp("2024-04-01",tz="UTC").timestamp()*1000)
    with pytest.raises(ValueError):
        archive97.bounds("2025-04-01")


def test_market_label_uses_no_current_or_future_daily_close():
    x = pd.Series(100.,index=pd.RangeIndex(0,34*D,D))
    x.loc[30*D:] = [110.,90.,100.,500.]
    assert list(study.regimes(x,31*D,34*D))==["bull","bear","sideways"]
    x.loc[31*D:] = 500.
    assert study.regimes(x,31*D,34*D)[0]=="bull"
    with pytest.raises(ValueError):
        study.regimes(x.drop(D),31*D,34*D)


def test_market_attribution_includes_holding_days_and_liquidation_costs():
    labels = np.array(["sideways","bear","bull"])
    marks = np.array([100.,80.,125.])
    normal,curve = study.hold(100,marks,1)
    stress,_ = study.hold(100,marks,2)
    assert stress["net"]<normal["net"]
    assert normal["dd"]==pytest.approx(1-curve[2]/study.CAPITAL)
    values = study.by_market(labels,{"btc":curve})
    assert values["bear"]["pnl"]["btc"]<0
    assert sum(x["pnl"]["btc"] for x in values.values())==pytest.approx(normal["final"]-study.CAPITAL)
    with pytest.raises(ValueError):
        study.by_market(labels,{"btc":curve[1:]})


def test_same_cash_and_frozen_entry_routing_across_methods():
    rows = [Signal(0,"BTCUSDT","strong",SWING,np.full((1,4),100.),105.,.25)]
    out,pair = study.evaluate(rows,0,D,100.,np.array([100.]),np.array(["bear"]),1)
    assert out["scores"][BASE]["buys"]==0
    assert out["scores"][MODEL]["buys"]==1
    assert pair[0][0]==pair[1][0]==study.CAPITAL
    assert out["markets"]["bear"]["pnl"][MODEL]>0
    assert out["markets"]["bull"]["days"]==0


def test_candidate_cache_rejects_mismatched_sources(monkeypatch,tmp_path):
    monkeypatch.setattr(archive97,"ROOT",tmp_path)
    monkeypatch.setattr(archive97,"signature",lambda s,k:"current")
    archive97.location("ETH","x").write_text('{"symbol":"ETH","key":"x","signature":"old"}')
    with pytest.raises(ValueError,match="Stale"):
        archive97.read("ETH","x")
