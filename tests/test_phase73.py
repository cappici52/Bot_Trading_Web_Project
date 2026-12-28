import numpy as np
import pytest

from server.exits73 import CAPITAL, DAY, MINUTE, TERM, exit_fill, simulate, signal_times
from server.phase73 import lower_bound
from server.patterns71 import net
from tests.test_phase72 import history


def path():
    return np.array([[100.,106.,99.,104.],[104.,112.,94.,105.],[109.,180.,40.,105.]])


def test_freeze_stop_and_time_exit_open_only():
    bars = path()
    assert exit_fill(bars,"hold",1)==(2,109.,"time")
    assert exit_fill(bars,"bracket",1)==(1,95.,"stop")
    assert exit_fill(bars,"atr",1)==(1,97.,"stop")
    assert exit_fill(bars,"target10",1)[1]==pytest.approx(110.)
    for rule in ("armed","trail"):
        i,sale,why = exit_fill(bars,rule,1)
        assert i==1 and sale==pytest.approx(106*.95) and why=="stop"
    bars[1,0]=90.
    assert exit_fill(bars,"bracket",1)==(1,90.,"stop")


def test_simultaneous_orders_share_capital_and_all_costs_reconcile():
    trades = [(0,s,path(),1.) for s in ("BTC","ETH","SOL")]
    r = simulate(trades,"hold",0,DAY)
    assert [t["budget"] for t in r["history"]]==[2500.]*3
    assert r["final"]==pytest.approx(CAPITAL+7500*net(.09))
    assert r["curve"][-1]==pytest.approx(r["final"])
    assert r["costs"]>0 and r["dd"]>=0
    assert simulate(trades,"hold",0,DAY,1.5)["final"]<r["final"]
    with pytest.raises(ValueError,match="Overlapping"):
        simulate([trades[0],trades[0]],"hold",0,DAY)


def test_realized_proceeds_available_at_scheduled_exit():
    r = simulate([(0,"A",path(),1.),(2*MINUTE,"A",path(),1.)],"hold",0,DAY)
    assert r["history"][1]["budget"]==pytest.approx((CAPITAL+2500*net(.09))*.25)
    assert r["final"]==pytest.approx(CAPITAL*(1+.25*net(.09))**2)
    assert lower_bound(1)(r["curve"],r["curve"])==pytest.approx(0.)
    with pytest.raises(ValueError):
        lower_bound(2)(r["curve"],r["curve"])


def test_missing_future_minute_invalidates_entire_slot():
    bars = history()
    bars.loc[-60*MINUTE:-MINUTE,"volume"] = 3.
    bars.loc[-61*MINUTE,["close","high"]] = 105.
    bars.loc[-MINUTE,["close","high"]] = 103.
    assert list(signal_times(bars,"BTCUSDT",0,TERM+180*MINUTE))==[MINUTE]
    assert not len(signal_times(bars.drop(1000*MINUTE),"BTCUSDT",0,TERM+180*MINUTE))
