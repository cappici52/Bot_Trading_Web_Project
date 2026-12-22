import numpy as np
import pandas as pd
from server.horizons import STYLES
from server.meta_events import replay, take


def test_select_events_after_real_exit():
    f=pd.DataFrame(dict(symbol=["a","a","b","a","a"],at=[1,2,2,3,4],exit=[2,4,3,3,6]))
    assert list(take(f).index)==[0,2,3,4]
    assert list(take(f,[False,True,True,True,True]).index)==[2,1]


def test_next_open_gap_cost_and_barrier_priority():
    s=STYLES["A"]
    bars=pd.DataFrame(dict(open=100.,high=101.,low=99.,close=100.),index=np.arange(30)*s.step)
    def run():
        return replay(bars,s,np.zeros(30,bool),[1],np.full(30,.0045))
    trade=run().iloc[0]
    assert trade.reason=="stop" and trade.stress<trade.net<0
    bars.iloc[:2] *= 2
    assert run().iloc[0].net==trade.net
    bars.drop(index=bars.index[4],inplace=True)
    assert run().empty


def test_partial_targets_and_zones_pay_costs():
    s=STYLES["A"]
    bars=pd.DataFrame(dict(open=100.,high=104.,low=100.,close=101.),index=np.arange(30)*s.step)
    def case(policy):
        return replay(bars,s,np.zeros(30,bool),[1],np.full(30,.01),policy,
                      np.tile([99.,101.],(30,1))).iloc[0]
    scale,fixed,zones = case("scale"),case("fixed"),case("zones")
    assert scale.reason==fixed.reason==zones.reason=="target"
    assert np.isclose(scale.net,fixed.net) and scale.net>zones.net>zones.stress
