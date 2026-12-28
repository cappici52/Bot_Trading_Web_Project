import numpy as np
import pandas as pd
import pytest

from server.frames75 import DAY, HOUR, MINUTE, WEEK, MONDAY, STAGES, context, policy, trend, reason
from server.phase75 import impact


def test_week_and_day_only_change_at_utc_boundary():
    monday = MONDAY+10*WEEK
    closes = pd.Series(100.,index=np.arange(monday-40*DAY,monday+2*DAY,DAY))
    closes.loc[monday-DAY:] = 120.
    assert trend(closes,monday-HOUR)==(0.,0.)
    assert trend(closes,monday)==pytest.approx((120/105-1,120/101-1))
    closes.loc[monday:] = 10.
    assert trend(closes,monday+HOUR)==trend(closes,monday)
    assert trend(closes.drop(monday-26*DAY),monday)[0] is None


def test_closed_frames_ignore_future_and_unfinished_four_hour_high():
    cut = MONDAY+10*WEEK+2*HOUR
    idx = pd.RangeIndex(cut-26*HOUR,cut+HOUR,MINUTE)
    frame = pd.DataFrame(dict(high=102.,low=99.,close=101.,volume=1.),index=idx)
    closes = pd.Series(100.,index=(np.arange(-50,2)+cut//DAY)*DAY)
    frame.loc[cut-2*HOUR,"high"] = 150.
    before = context(frame,frame,closes,cut+MINUTE)
    assert before["dip"]==pytest.approx(1/102)
    assert before["position"]==pytest.approx(2/3)
    assert before["volume"]==1.
    frame.loc[cut:]=200.
    assert context(frame,frame,closes,cut+MINUTE)==before
    broken = frame.drop(cut-5*MINUTE)
    assert reason(context(broken,frame,closes,cut+MINUTE))=="missing"


def test_funnel_preserves_original_and_first_rejection():
    x = dict(state="up",week=-.01,day=-.02,dip=.1,hour=-.01,volume=2.,position=.3)
    def allowed():
        return [k for k in STAGES if policy(x,k)[0]>0]
    assert allowed()==["original"]
    x["day"] = 0.
    assert allowed()==["original","macro"]
    x["dip"] = .05
    assert allowed()==["original","macro","pullback"]
    x["position"] = .5
    assert allowed()==list(STAGES)
    x["state"] = "down"
    assert not allowed()
    x["state"] = "strong"
    assert policy(x,"full")==[.25,"hold"]


def test_avoided_and_missed_do_not_count_retained_or_skipped():
    rows = [dict(prior=x,result=y) for x,y in [(None,None),(20,None),(-30,None),(10,0),(-40,1)]]
    assert impact(rows)==dict(n=2,missed=20,avoided=30)
