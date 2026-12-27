import pandas as pd
import pytest
from server.reentry53 import HOUR,features,simulate_mode,windows,compare,failures


def day(down=True,close=100,volume=True,buy=True,above=True,a=100,b=100):
    return dict(open=a,end=b,vol=.35,trend7=not down,trend14=not down,trend28=not down,
                close=close,rising=True,volumeOK=volume,buying=buy,above=above)


def test_closed_volume_only_and_incomplete_history():
    frame = pd.DataFrame(dict(close=range(1,173),volume=[1]*144+[2]*28),
                         index=[i*HOUR for i in range(-169,3)])
    expected = features(frame,0)
    assert expected==dict(close=168,above=True,rising=True,volumeOK=True)
    frame.loc[-HOUR:]=0
    assert features(frame,0)==expected
    with pytest.raises(ValueError):
        features(frame.drop(-50*HOUR),0)


def test_cooldown_volume_gate_and_one_attempt():
    rows = [day(False),day(),day(volume=False),day(buy=False),day(),
            day(close=110),day(above=False),day()]
    s,_,actions = simulate_mode(rows,"confirmed",.0015)
    assert actions=={1:"sold",4:"enter",5:"raise",6:"stop"}
    assert [x["weight"] for x in s]==pytest.approx([.25,0,0,0,.1,.2,0,0])
    event, = windows(s,actions)
    assert event["raised"] and not event["censored"] and event["net"]<0
    assert simulate_mode(rows,"price",.0015)[2][2]=="enter"
    assert simulate_mode(rows,"base",.0015)[2]=={}


def test_gaps_censor_and_reset_without_fabricating_entry():
    result = compare([day(),day(False),day(),day(),None,day(),day()])
    stats = result["methods"]["confirmed"]
    assert len(stats["events"])==1 and stats["events"][0]["censored"]
    assert stats["closed"]==0 and stats["mean"] is None
    assert "count" in stats["failures"]


def test_regular_recovery_ends_early_window_at_mark():
    rows = [day(False),day(),day(b=110),day(False,a=110,b=120)]
    s,_,actions = simulate_mode(rows,"confirmed",.0015)
    e, = windows(s,actions)
    assert e["end"]==3 and not e["censored"]
    assert e["net"]==pytest.approx((.9+.1*1.1*.9985)/(1+.1*.0015)-1)
    assert s[3]["weight"]>s[2]["weight"]


def test_gate_requires_evidence():
    base = dict(net=.1,stress=.05,dd=-.2)
    new = dict(net=.2,stress=.15,dd=-.15,closed=30,lower=.01)
    assert not failures(base,new,.9)
    assert failures(base,dict(new,closed=29,lower=0),.8)==["coverage","count","bound"]
