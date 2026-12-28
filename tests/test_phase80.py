import pandas as pd
import pytest

from server.walk80 import DAY, MINUTE, TERM, market, train_at, monthly, association, describe


def row(t,n,x):
    return dict(t=t,net=n,x=[float(x),1.,0.,2.,3.])


def test_market_uses_finished_utc_days_and_rejects_incomplete_week():
    close = pd.Series(100.,index=pd.RangeIndex(0,10*DAY,DAY))
    close.loc[7*DAY]=103
    entry = 8*DAY+MINUTE
    assert market(close,entry)=="up"
    close.loc[8*DAY:]=1
    assert market(close,entry)=="up"
    close.loc[7*DAY]=97
    assert market(close,entry)=="down"
    close.loc[7*DAY]=99
    assert market(close,entry)=="flat"
    assert market(close.drop(DAY),entry)=="missing"


def test_walk_ignores_unfinished_labels_even_at_exact_boundary():
    history = [row(DAY,.2,2),row(2*DAY,-.1,0)]
    cut = 31*DAY
    expanded = history+[row(cut-TERM,.7,200),row(cut+1,-.7,-500)]
    assert train_at(expanded,cut)==train_at(history,cut)
    assert train_at(expanded,cut+1)[1]==3


def test_monthly_no_future_scaler_or_threshold_and_year_rollover():
    cut = int(pd.Timestamp("2024-12-01",tz="UTC").timestamp()*1000)
    history = [row(cut-20*DAY,.2,2),row(cut-15*DAY,-.1,0)]
    fixed,_ = train_at(history,cut)
    rows = [row(cut+DAY,.15,1),row(cut+30*DAY,-.1,3),row(cut+32*DAY,.3,10)]
    result = monthly(rows,history+rows,cut,cut+62*DAY,fixed,.5)
    assert [m["month"] for m in result]==["2024-12","2025-01"]
    assert [m["train"] for m in result]==[2,3]
    assert rows[0]["walk"]==rows[0]["fixed"]
    before = [(r["walk"],r["walkKeep"]) for r in rows]
    rows[1]["net"]=.8
    rows[2]["net"]=-.2
    monthly(rows,history+rows,cut,cut+62*DAY,fixed,.5)
    assert before==[(r["walk"],r["walkKeep"]) for r in rows]


def test_missing_and_constant_drift_not_reported_as_skill():
    empty = describe([],{},.2)
    assert empty["shift"] is None and empty["walk"]["auc"] is None
    assert association([empty]*5,"fixed") is None
    monthly_rows = [dict(shift=[i,-i],fixed=dict(error=.1*i)) for i in range(4)]
    assert association(monthly_rows,"fixed")==pytest.approx(1)
    assert association([monthly_rows[0]]*5,"fixed") is None
