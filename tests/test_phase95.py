import numpy as np
import pandas as pd
import pytest

from server import phase95 as race
from server.exits73 import simulate
from server.exits78 import replay

BTC = race.BTC
DAY = race.DAY
M = race.MINUTE
CAP = race.CAPITAL


def test_round_trip_compounds_costs_both_sides_once_and_cash_is_flat():
    prices = pd.DataFrame({BTC:[100.,100.,100.]})
    for scale in (1,2):
        buy,sell = race.multipliers(scale)
        r = race.targets(prices,prices,{0:{BTC:1},1:{BTC:1}},scale)
        assert r["final"]==pytest.approx(CAP*sell/buy)
        assert r["cost"]==pytest.approx(CAP-r["final"])
        assert r["buys"]==1
        assert race.targets(prices,prices,{},scale)["net"]==0
    with pytest.raises(ValueError):
        race.targets(prices,prices,{0:{BTC:1.1}},1)


def test_execution_day_and_previous_day_cannot_change_allocation():
    idx = pd.RangeIndex(0,300*DAY,DAY)
    close = pd.DataFrame({BTC:np.arange(300.)+100,race.ETH:np.arange(300.)+200},index=idx)
    dates = idx[235:]
    a = race.schedules(close,dates)
    monday = next(iter(a["29-confirmed"]))
    assert monday==dates[0]
    close.loc[monday-DAY:] *= .1
    b = race.schedules(close,dates)
    for k in ("29-confirmed","67-rotation","68-adaptive"):
        assert a[k][monday]==b[k][monday] and a[k][monday]


def test_daily_close_drawdown_and_final_sale():
    prices = pd.DataFrame({BTC:[100.,100.,100.]})
    closes = pd.DataFrame({BTC:[125.,75.,110.]})
    r = race.targets(prices,closes,{0:{BTC:1}},1)
    buy,sell = race.multipliers(1)
    assert r["dd"]==pytest.approx(.4)
    assert r["final"]==pytest.approx(CAP*1.1*sell/buy)


def test_planner_exit_uses_stop_first_and_no_same_bar_trail():
    p = dict(stop=95,style="swing",targets=[105,110,115],trail=5)
    path = np.array([[100,106,98,103],[100,119,96,118]],float)
    assert race.planner_exit(p,path,0)[:2]==(1,100.)
    assert race.planner_exit(p,[[100,116,90,103]],0)[:2]==(0,95)
    assert race.planner_exit(p,path[:1],0)==(0,103.,"boundary")


def test_planner_cash_cannot_be_reused_inside_a_sale_minute():
    one = np.array([[100.,101.,98.,100.]])
    slots = [(0,BTC,one,100.,60,"stop"),(0,"ETH",one,100.,60,"stop"),
             (M,BTC,one,100.,60,"stop")]
    r = race.planner_book(slots,0,DAY,1)
    assert r["skipped"]==1 and r["buys"]==2
    assert r["final"]==pytest.approx(CAP-r["cost"])


def test_swing_replay_matches_phase73_ledger_both_scales():
    path = np.full((7*1440+1,4),100.)
    path[45,2] = 94.
    trades = [(M,BTC,path,1.)]
    for scale in (1,2):
        a = simulate(trades,"stop5",0,8*DAY,scale)
        b = replay(trades,{(M,BTC):(.25,"stop5")},0,8*DAY,"original",scale)
        assert b["curve"]==pytest.approx(a["curve"])
        assert b["cost"]==pytest.approx(a["costs"])


def test_ranking_prioritizes_stress_and_demotes_incomplete_methods():
    a,b,c = race.RULES[:3]
    panels = {k:{"scores":{s:dict(net=.01,dd=.1,stress=-.1,buys=1)
                           for s in (*race.RULES,"btc")}} for k in race.WINDOWS}
    for p in panels.values():
        p["scores"][a].update(net=.8,stress=.1)
        p["scores"][b].update(net=.2,stress=.15)
        p["scores"][c].update(net=1.,stress=.9,buys=0)
    rows = race.ranking(panels)
    assert [x["name"] for x in rows[:2]]==[b,a]
    assert not rows[-1]["complete"] and rows[-1]["name"]==c
