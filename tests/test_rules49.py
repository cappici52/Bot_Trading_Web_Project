import numpy as np
import pytest
from server.rules49 import CAPITAL,compare,mix


def sleeve(values):
    return dict(net=float(np.prod(1+np.array(values))-1),costs=.01,stress=-.1),np.array(values)


def test_no_daily_rebalancing_and_weight_drift():
    a,b = sleeve([1.,-.5]),sleeve([0.,0.])
    s, path = mix(a,b,70)
    assert path == pytest.approx([17000,10000])
    assert s["net"]==pytest.approx(0)
    assert s["dd"]==pytest.approx(10/17-1)
    assert s["ending"]==pytest.approx(.7)
    assert s["down"]==pytest.approx(14/17)
    assert s["up"]==pytest.approx(.7)
    assert s["costs"]==pytest.approx(100)
    assert mix(a,b,70,True)[0]["costs"]==pytest.approx(70)
    assert mix(sleeve([1.]),sleeve([0.]),70)[0]["ending"]==pytest.approx(14/17)


def test_replay_matches_units_and_cash_control():
    rows = [dict(open=100,end=120,combined=True,trend14=True),
            dict(open=120,end=90,combined=False,trend14=False)]
    result = compare(rows)
    fee = .0015
    for key,s in result["stats"].items():
        w = s["weight"]/100
        core = w*CAPITAL/(100*(1+fee))
        rest = (1-w)*CAPITAL
        final = core*90*(1-fee)+(rest if key=="cash" else rest*1.2*(1-fee)/(1+fee))
        assert result["paths"][key][-1]==pytest.approx(final)
        assert s["net"]==pytest.approx(final/CAPITAL-1)
        assert s["ending"]==pytest.approx(core*90*(1-fee)/final)
        assert s["stress"]<s["net"]


def test_gaps_never_join_rolling_windows():
    row = dict(open=100,end=100,combined=False,trend14=False)
    split = compare([row]*20+[None]+[row]*20)
    assert split["n"]==40 and split["total"]==41
    assert split["paths"]["70"][20] is None
    assert split["stats"]["70"]["worst"] is None
    assert compare([row]*30)["stats"]["70"]["worst"]<0
    with pytest.raises(ValueError):
        compare([None])
    with pytest.raises(ValueError):
        mix(sleeve([np.nan]),sleeve([0.]),70)
