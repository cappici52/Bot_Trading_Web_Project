import numpy as np
import pytest
from server.cost27 import portfolio,FEE,rebalance


def test_buy_and_liquidate_only():
    p = np.ones((15,1))
    p[-1] = 2
    x = portfolio(p,[np.ones(1),None],FEE)
    assert x["total"]==pytest.approx(2*(1-FEE)/(1+FEE)-1)
    assert np.prod(1+x["weekly"])==pytest.approx(1+x["total"])
    assert x["turnover"]==pytest.approx(3/(1+FEE))


def test_rotation():
    p = np.ones((15,2))
    w = np.eye(2)
    x = portfolio(p,w,FEE)
    assert x["total"]==pytest.approx(((1-FEE)/(1+FEE))**2-1)
    assert x["fees"]==pytest.approx(-x["total"])
    assert portfolio(p,[None,None],FEE)["fees"]==0
    with pytest.raises(ValueError):
        rebalance(w[0],0,np.ones(2),FEE)
    p[1,0]=np.nan
    with pytest.raises(ValueError):
        portfolio(p,w,FEE)
