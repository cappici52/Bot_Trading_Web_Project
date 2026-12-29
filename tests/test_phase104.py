import sqlite3
from types import SimpleNamespace

import numpy as np
import pytest

from server.live100 import signal
from server.live104 import NOON, Noon
from server.phase104 import retest, simulate, report
from server.plans100 import M, DAY


def test_noon_window_activation_and_independent_clock(monkeypatch):
    w=SimpleNamespace(symbols=("X",),engine=SimpleNamespace(book=None),
                      eligible=None,tick_size=lambda s:.01)
    db=sqlite3.connect(":memory:")
    worker=Noon(w,db)
    cut=DAY+NOON
    assert list(worker.schedule(cut-1))==list(worker.schedule(cut+60*M))==[]
    assert list(worker.schedule(cut+59*M))==[("1d",cut)]
    def plans(book,s,frame,midnight,tick):
        assert midnight==DAY
        yield dict(key="X/1d/BREAKOUT",frame="1d",expires=2*DAY)
        yield dict(key="X/1d/SWING")
    monkeypatch.setattr("server.live104.create",plans)
    p,=worker.generate("X","1d",cut,cut+15*M+1)
    assert p["expires"]==2*DAY
    assert not signal(p,None,cut+25*M)
    db.close()


def test_retest_needs_reclaim_and_never_fills_confirmation_bar():
    a=np.tile([102.,103.,101.,102.],(1440,1))
    a[5]=[100.,102.,99.,101.]
    a[9,3]=101.
    a[10,0]=100.
    assert retest(a,0,100,5)==10
    a[11:]=0
    assert retest(a,0,100,5)==10
    a[2,2]=95
    assert retest(a,0,100,5) is None


def test_exit_matching_stop_first_and_costs():
    a=np.array([[100.,110.,94.,103.]])
    for target in (1,2,None):
        row=simulate(a,0,100,5,0,"range",target,1)
        assert row["reason"]=="sl" and row["gross"]==pytest.approx(-.05)
        assert row["double"]<row["net"]<row["gross"]
    a[0,2]=99
    assert simulate(a,0,100,5,0,"range",2,1)["gross"]==pytest.approx(.1)


def test_profile_denominators():
    rows=[dict(net=x,double=x-.003,reason="time") for x in (.02,-.01,0)]
    x=report(dict(base=rows,btc=rows[:2]))
    assert x["profiles"]["btc"]==dict(winners=1,wins=1,others=1,losses=2)
