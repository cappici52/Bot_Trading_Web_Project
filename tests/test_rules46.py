import pytest
from server.rules46 import DAY,HOUR,DAYS,signal,trial,summary,supported


def test_decision_excludes_gap_and_future():
    bars = {i*HOUR:(500+i,500+i) for i in range(-170,25)}
    row = trial(bars,{-2*HOUR:-1},0)
    assert row["combined"] and row["calm"] and not row["buying"]
    bars[-HOUR] = (1,1)
    bars[0] = (500,1)
    assert trial(bars,{-2*HOUR:-1},0) == row
    bars[DAY] = (400,400)
    changed = trial(bars,{-2*HOUR:-1},0)
    assert changed.pop("gross") < 0 < row.pop("gross")
    assert row == changed
    assert trial(bars,{},0) is None
    del bars[-3*HOUR]
    assert trial(bars,{-2*HOUR:-1},0) is None


def test_volatile_requires_buying_and_downtrend_stays_cash():
    assert not signal([100]*168+[110],-1)["combined"]
    assert signal([100]*168+[110],1)["combined"]
    assert not signal([100]*168+[90],1)["combined"]
    with pytest.raises(ValueError):
        signal([100]*168+[float("nan")],1)


def test_matched_denominator_and_costs():
    def case(g,up,keep):
        return dict(gross=g,trend=up,calm=keep,combined=keep,all=True,cash=False)
    group = [case(.02,True,True), case(-.01,True,False), case(-.01,False,False)]
    result = summary(group*60)
    s = result["strategies"]
    assert s["combined"]["mean"] == pytest.approx((1.02*.9985/1.0015-1)/3)
    assert s["combined"]["stress"] < s["combined"]["mean"]
    assert s["cash"]["total"] == 0 and supported(result)
    assert not supported(summary(group*50+[None]*30))
    assert not supported(summary([None]*DAYS))
    assert not supported(summary([group[0]]*DAYS))
