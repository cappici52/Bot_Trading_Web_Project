import pytest

from server.phase69 import MINUTE as M, FEE, SLIP, replay, summary, analyze


def plan(**overrides):
    return dict(created=1,expires=4*M,zone=[99,100],entry=100,stop=95,
                targets=[105,110,115],trail=5,units=2,style="day",rr=1,
                spread=2,blocks=["cost"]) | overrides


def test_first_future_open_stop_first_and_both_costs():
    bars = {0:(100,120,99,119), M:(101,102,99,101), 2*M:(100,118,93,110)}
    x = replay(plan(), bars, 3*M)
    assert x["entered"] == 2*M and x["reason"] == "stop"
    assert x["pnl"] == pytest.approx(2*(95*(1-SLIP)*(1-FEE)-100*(1+SLIP)*(1+FEE)))
    assert replay(plan(),bars,3*M-1)["outcome"] == "pending"
    del bars[M]
    assert replay(plan(),bars,3*M)["outcome"] == "gap"


def test_trailing_only_next_bar_expiry_and_cancel():
    bars = {M:(100,108,98,105), 2*M:(102,104,98,99)}
    x = replay(plan(),bars,3*M)
    assert x["sell"] == pytest.approx(102*(1-SLIP))
    assert x["exited"] == 3*M
    assert replay(plan(expires=M),bars,3*M)["outcome"] == "expired"
    assert replay(plan(),{M:(102,111,101,102)},2*M)["outcome"] == "cancel"


def test_frozen_signal_groups_and_separate_actuals():
    rows = [dict(id=i,symbol="BTCUSDT",state="HOLD",plan=plan(blocks=blocks),progress={})
            for i,blocks in enumerate([["cost"],["cost","flow"]])]
    rows.append(dict(id=3,symbol="BTCUSDT",state="INTERRUPTED",
                     plan=plan(blocks=[]),progress=dict(entry=100,cause="restart")))
    r = analyze(2*M,rows,{"BTCUSDT":{M:(100,116,99,110)}})
    assert r["states"] == {"HOLD":2,"INTERRUPTED":1}
    assert r["entered"] == 1 and r["causes"] == {"restart":1}
    assert r["held"]["closed"] == 2 and r["held"]["distinct"]["closed"] == 1
    assert r["groups"]["cost"]["only"]["total"] == 1
    assert r["groups"]["flow"]["only"]["mean"] is None


def test_open_or_gapped_position_blocks_later_same_asset_only():
    x = dict(symbol="BTCUSDT",id=1,entered=M,outcome="gap")
    y = dict(symbol="BTCUSDT",id=2,entered=2*M,outcome="closed",exited=3*M,pnl=-1)
    s = summary([y,x,dict(y,id=3,symbol="ETHUSDT")])["distinct"]
    assert s["entered"] == 2 and s["closed"] == s["gaps"] == 1
    assert s["mean"] == -1
