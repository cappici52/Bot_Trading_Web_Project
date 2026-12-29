import sqlite3
from types import SimpleNamespace

import numpy as np
import pytest

from server.plans100 import advance, confirms, levels, metrics, outcome, stats
from server.live100 import Monitor, transition, summary
from server.market_data.types import Quote
from server.journal35 import fresh


def test_frozen_features_and_future_mutation():
    x = np.arange(100.,180.)
    def calculate():
        end = x[:60]
        return list(levels("1h",.01,*metrics(end+2,end-2,end)))
    before = calculate()
    x[60:] *= 5
    assert before == calculate()
    assert ("BREAKOUT",1,161.01,4) in before
    assert ("TREND",1,152.,4) in before
    assert len(set(row[0] for row in before))==len(before)
    assert confirms(1,100,2,(102,103,99,100),(99,104,98,103))
    assert not confirms(1,100,2,(102,103,99,100),(99,100,98,99))


def sample(side=1):
    return dict(side=side,level=100,risk=2,stop=100-2*side,hit=0,entered=1,
                fill=100,spread=.02,market="range")


def test_stop_first_and_trail_from_next_bar():
    p=sample()
    assert advance(p,107,97,101,False)=="sl"
    assert p["hit"]==0
    assert advance(p,104,99,103,False) is None
    assert p["hit"]==2 and p["stop"]==102
    assert advance(p,105,101,103,False)=="trail"


@pytest.mark.parametrize("side",[1,-1])
def test_costs_and_sell_vs_hold(side):
    x=outcome(sample(side),100+side*.2,.02,61,"time")
    assert x["gross"]==pytest.approx(.002)
    assert x["double"]<x["stress"]<x["net"]<0
    assert not stats([x],{},50)["qualified"]


def test_worker_eligibility_and_later_quote():
    q=Quote("BTCUSDT","Binance","Binance Spot","USDT",1000,1000,1,99.99,10,100.01,10)
    assert fresh(q,q.symbol,1100) and not fresh(q,q.symbol,6200)
    p=dict(stage="ready",level=100,risk=2,side=1,armed=900,seq=1,expires=10000,frame="1h")
    transition(p,None,q,1300)
    assert p["stage"]=="ready"
    q2=Quote(q.symbol,q.source,q.venue,q.currency,1300,1300,2,99.99,10,100.01,10)
    transition(p,None,q2,1300)
    assert p["stage"]=="open" and p["fill"]==100


def test_restart_censors_unobserved_path(tmp_path,monkeypatch):
    monkeypatch.setattr("server.live100.ROOT",tmp_path)
    path=tmp_path/"journal.sqlite"
    db=sqlite3.connect(path)
    worker=Monitor(SimpleNamespace(),db)
    worker.save(dict(stage="waiting",key="BTCUSDT/1h/TREND",cut=1,touched=False,late=False))
    db.commit()
    Monitor(SimpleNamespace(),db)
    db.close()
    row=summary(path)["forward"]["BTCUSDT/1h/TREND"]
    assert row["counts"]["gap"]==1 and row["n"]==0


def test_batched_replay_matches_stream_and_no_future_bars():
    prices = np.arange(100.,202.)
    batched = np.lib.stride_tricks.sliding_window_view(prices,60)
    features = metrics(batched+2,batched-2,batched)
    for i,row in enumerate(batched):
        expected = list(levels("15m",.01,*metrics(row+2,row-2,row)))
        assert expected == list(levels("15m",.01,*(a[i] for a in features)))


def test_counts_are_not_independent_evidence_or_profit():
    p = sample()
    one = outcome(p,102,.02,61000,"time")
    repeated = stats([one]*110,{},100)
    assert repeated["ci"] is None and not repeated["qualified"]
    rows = [dict(one,start=i*604800000,end=i*604800000+61000,
                 market="up" if i%2 else "range") for i in range(110)]
    assert stats(rows,{},100)["qualified"]
    assert not stats(rows[:99],{},100)["qualified"]
    assert not stats([dict(x,double=-.01) for x in rows],{},100)["qualified"]
