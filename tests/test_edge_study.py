import pandas as pd
import pytest

from server.edge_study import DAY, metrics, blockers, study


def test_sleeves_and_blocks():
    data = pd.DataFrame([dict(symbol=s,at=i*DAY,exit=i*DAY+100,size=.1,adverse=-.02,
                              net=.01,stress=.008,state="up",reason="target")
                         for i in range(10) for s in "abc"])
    a = metrics(data,0,10*DAY,True)
    assert a["net"]==pytest.approx(1.003**10-1)
    assert a["dd"]==pytest.approx(.018)
    assert a["mc"]["low"]==pytest.approx(.01)
    assert a==metrics(data,0,10*DAY,True)
    assert metrics(data.iloc[:0],0,10*DAY,True)["mean"] is None
    assert "sample" in blockers(dict(valid=True),a)


def test_promotion():
    m = dict(n=100,net=.1,stress=.01,dd=.09,mean=.002,pf=1.31,sharpe=1.1,mc=dict(low=.001,adjusted=.0001))
    assert not blockers(dict(valid=True),m)
    for k,v in dict(n=99,net=0,stress=0,dd=.1,mean=0,pf=1.3,sharpe=1,mc=dict(low=0)).items():
        assert blockers(dict(valid=True),{**m,k:v})
    assert blockers(dict(valid=False),m)==["validation"]


def test_no_reopen(tmp_path):
    (tmp_path/"history.sqlite3").touch()
    (tmp_path/"sealed.json").touch()
    with pytest.raises(ValueError,match="already opened"):
        study(tmp_path)
