import pytest
from server.filter54 import fit, tier, replay, DAY


def test_levels_do_not_promote_without_forward():
    base = dict(net=.1,stress=.05,dd=-.25)
    s = dict(net=.2,stress=.1,dd=-.2,lower=.01,closed=100)
    assert tier(s,base)==dict(level=2,missing=["forward"])
    for n,level in [(9,0),(10,1),(29,1),(30,2)]:
        assert tier(dict(s,closed=n),base)["level"]==level
    assert tier(dict(s,dd=-.3),base)["level"]==0
    assert tier(dict(s,stress=-.1),base)["level"]==1


def test_purge_and_future_shift():
    pytest.importorskip("sklearn")
    data = [dict(end=i*DAY,x=[i,i%3],win=i%2) for i in range(60)]
    n,a = fit(data,41*DAY)
    assert n==40
    for s in data[40:]:
        s.update(x=[1e8,999],win=1)
    _,b = fit(data,41*DAY)
    assert a["logistic"][0].mean_[0]==19.5
    for key in a:
        assert a[key].predict_proba([[3,1]])==pytest.approx(b[key].predict_proba([[3,1]]))


def test_skip_blocks_second_attempt():
    def day(up):
        return dict(trend7=up,trend14=up,trend28=up,above=True,rising=True,
                    buying=True,volumeOK=True,vol=.2,open=100,end=100,close=100)
    rows = [day(True),day(False),day(False),day(False),day(True)]
    reject = replay(rows,.0015,lambda row:.49)[0]
    accept = replay(rows,.0015,lambda row:.5)[0]
    assert reject["offers"]==accept["offers"]==1
    assert reject["accepted"]==0 and accept["closed"]==1
