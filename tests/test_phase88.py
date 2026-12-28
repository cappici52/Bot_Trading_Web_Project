import numpy as np
import pandas as pd
import pytest

from server.archive88 import RULES
from server.exits88 import simulate, signals, QUARTER, MINUTE, DAY, profit
from server.phase88 import compare, passes, select, check_prior

PLAN = dict(style="swing",created=0,zone=[99,100],entry=100,stop=95,
            units=1,targets=[105,110,115],trail=5,resistance=107)


def run(rule,rows,ind=None):
    return simulate(rule,PLAN,0,np.asarray(rows),0,len(rows)*MINUTE,ind or {0:(1.,False)})


def test_split_and_stop_priority():
    x = run("split",[(100,106,100,104),(108,111,106,110),(93,103,92,102)])
    assert x["legs"]==3
    assert x["net"]==pytest.approx(profit(PLAN,100,(105+110+93)/3,1))
    assert x["stress"]<x["net"]
    for rule in RULES:
        assert run(rule,[(100,116,94,100)])["gross"]==-5


def test_fixed_resistance_even_and_volatility():
    rows = [(100,106,96,104),(104,112,99,105)]
    assert run("fixed",rows)["gross"]==10
    assert run("resistance",rows)["gross"]==7
    assert run("even",rows)["net"]==pytest.approx(0,abs=1e-8)
    assert run("atr",rows)["gross"]==4
    assert run("base",rows)["gross"]==1
    assert run("even",rows[:1]) is None


def test_trend_uses_completed_quarter_only():
    first = -15*QUARTER
    ix = pd.RangeIndex(first,2*QUARTER,MINUTE)
    frame = pd.DataFrame(dict(high=102.,low=99.,close=101.),index=ix)
    before = signals(frame,0,2*QUARTER)
    frame.loc[QUARTER:,"high"] = 1000.
    assert signals(frame,0,2*QUARTER)==before
    bars = [(100,102,99,100)]*15+[(101,120,90,99)]
    assert run("trend",bars,before)["gross"]==1
    with pytest.raises(ValueError,match="Incomplete"):
        signals(frame.drop(0),0,2*QUARTER)


def test_only_matched_plans_and_strict_validation():
    result = run("fixed",[(100,111,99,110)])
    complete = dict.fromkeys(RULES,result)
    rows = [dict(at=0,outcomes=complete),dict(at=1,outcomes=dict(complete,trend=None))]
    group = compare(rows,0,120*DAY,True)
    assert group["excluded"]==1
    assert group["scores"]["fixed"]["n"]==1
    assert not passes(group["scores"]["fixed"])
    valid = dict(n=100,cashBound=1,baseBound=1,halves=[[1,1],[1,1]])
    assert passes(valid) and not passes(dict(valid,halves=[[1,-1],[1,1]]))
    with pytest.raises(ValueError):
        check_prior(dict(slots=1,entries=[]),dict(records=[]))


def test_selection_ignores_extra_and_uses_worst_window():
    def period(fixed,split):
        scores = {k:dict(stress=0) for k in RULES}
        scores["fixed"]["stress"] = fixed
        scores["split"]["stress"] = split
        return dict(groups=dict(all=dict(scores=scores)))
    assert select({"2024":period(400,5),"2025":period(1,4),"extra":period(500,-500)})=="split"
