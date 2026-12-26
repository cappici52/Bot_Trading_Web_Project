import numpy as np
import pandas as pd
import pytest
from server.archive42 import validated
from server.protocol42 import calendar, NEW, DEV, DAY
from server.transfer42 import replay, paths, bound, assess


def test_separated_cohorts_and_missing_rejection():
    assert not set(NEW)&set(DEV)
    assert calendar("time")[0].equals(calendar("both")[0])
    assert calendar("time")[0][0]>calendar("assets")[0][-1]
    with pytest.raises(ValueError):
        validated([[0,1,2,1,2,10,5]],pd.RangeIndex(0,2*DAY,DAY))


def test_attribution_and_half_cash():
    prices = pd.DataFrame(dict(A=[10.,20.,25.],B=[10.,10.,5.]))
    curve,profit,costs = replay(prices,{0:(("A",),True),1:(("B",),True)},1,.0015,False)
    assert np.isclose(curve[-1]-10000,sum(profit.values()))
    assert profit["A"]>0 and profit["B"]<0
    assert np.isclose(curve[-1],10000*(.9985/1.0015)**2)
    assert costs>0
    half = 5000+curve/2
    assert half[-1]>curve[-1] and half[1]<curve[1]


def test_resample_and_gate():
    flat = np.ones(366)
    draws = paths(365)
    assert np.isclose(bound(flat,flat,draws),0.)
    trend = np.exp(np.arange(366)*.001)
    assert np.isclose(bound(trend,flat,draws),np.expm1(.365))
    row = dict(net=.4,stress=.3,dd=.30,without=.01,bounds=[.1,.2])
    refs = [dict(net=.2,stress=.2),dict(net=.3,stress=.25)]
    assert not assess(row,refs)
    assert assess(dict(row,without=0,bounds=[0,.1],dd=.31),refs)==["dd","without","bounds"]
