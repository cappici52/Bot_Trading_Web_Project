import numpy as np
import pytest

from server.rules46 import summary
from server.rules47 import compare, simulate


def day(move, enter=True, up=True):
    return dict(gross=move,combined=enter,trend=up,all=True,cash=False,calm=True)


def test_rollover_does_not_charge_extra_fees():
    rows = [day(.1),day(.2),day(-.1,False),day(.4,False,False)]
    s = compare(rows)["stats"]
    assert s["daily"]["net"] == pytest.approx(summary(rows)["strategies"]["combined"]["total"])
    assert s["merge"]["gross"] == s["daily"]["gross"]
    assert s["merge"]["trades"] == 1 and s["daily"]["trades"] == 2
    assert s["merge"]["net"] > s["daily"]["net"]
    r = s["trend"]
    units = 1/1.0015
    assert r["net"] == pytest.approx(units*1.1*1.2*.9*.9985-1)
    assert r["costs"] == pytest.approx(.0015*units*(1+1.1*1.2*.9))
    assert r["days"] == r["longest"] == 3 and r["win"] == 1
    assert r["stress"] < r["net"] and r["dd"] == pytest.approx(-.1)


def test_gap_resets_without_reentry_and_no_future_dependency():
    rows = [day(.1),None,day(.5,False),day(-.2)]
    s, values = simulate(rows,"trend")
    assert s["trades"] == 2 and s["win"] == .5 and s["longest"] == 1
    assert np.isnan(values[1]) and values[2] == 0
    assert simulate(rows[:1],"trend")[1][0] == values[0]
    assert compare(rows)["stats"]["passive"]["trades"] == 2
    assert compare(rows)["stats"]["cash"]["net"] == 0
    with pytest.raises(ValueError):
        compare([None])


def test_fixed_entry_and_paired_intervals():
    rows = [day(.1,False),day(.02),day(.02),day(.02,False),day(.1,False,False)]*20
    result = compare(rows)
    assert result["stats"]["trend"]["days"] == 60
    assert result["intervals"]["merge"][0] > 0
