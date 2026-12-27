import pandas as pd
import pytest
from fastapi import HTTPException, Response
from server import phase28, phase48 as p


def test_gap_invalidates_atr_and_future_bar_cannot_change_it():
    frame = pd.DataFrame(dict(high=[102]*40,low=[98]*40,open=[100]*40,close=[100]*40),
                         index=[i*p.HOUR for i in range(40)])
    frame = frame.drop(20*p.HOUR)
    hours = p.prepare(frame)
    assert hours[14*p.HOUR][3]==4
    assert 34*p.HOUR not in hours and hours[35*p.HOUR][3]==4
    frame.loc[36*p.HOUR,"high"]=150
    assert p.prepare(frame)[35*p.HOUR]==hours[35*p.HOUR]


def test_signals_use_only_closed_data_and_missing_hour_drops_all():
    bars = {i*p.HOUR:(100,100+i/100) for i in range(-680,25)}
    hours = {i*p.HOUR:(100,101,99,2) for i in range(-2,24)}
    def get():
        return p.sample(0,bars,{-2*p.HOUR:1},hours)
    before = get()
    assert before["trend14"] and before["trend28"]
    bars[-p.HOUR] = (100,1)
    hours[-p.HOUR] = (100,200,1,90)
    assert get()==before
    del hours[17*p.HOUR]
    assert get() is None


def test_round_trips_after_stop_and_stress():
    row = dict(open=100,end=120,hours=[(100,120,90,1)],combined=True,
               trend7=True,trend14=True,trend28=True,atr=1)
    result = p.compare([row,row])["stats"]["trailing"]
    assert result["stops"] == result["trades"] == 2
    for key,fee in [("net",.0015),("stress",.00225)]:
        assert result[key]==pytest.approx((.92*(1-fee)/(1+fee))**2-1)


def test_missing_read_only_report(tmp_path,monkeypatch):
    path = tmp_path/"exits.json"
    monkeypatch.setattr(p,"FILE",path)
    with pytest.raises(HTTPException) as err:
        phase28.phase48(Response())
    assert err.value.status_code==503 and not path.exists()
