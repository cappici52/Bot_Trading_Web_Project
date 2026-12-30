import numpy as np
import pandas as pd
import pytest

from server import phase109
from server.inputs109 import aggregate
from server.phase109 import BEGIN, DAY, FINAL, rank, select
from server.plans100 import M


def test_daily_timestamp_is_availability_and_gaps_are_excluded():
    frame=pd.DataFrame({4:np.arange(2880)+1,7:np.ones(2880)},index=pd.RangeIndex(0,2*DAY,M))
    days=aggregate(frame.drop(M))
    assert list(days.index)==[2*DAY]
    assert days.iloc[0].to_dict()==dict(close=2880,volume=1440,close4=2640)
    with pytest.raises(ValueError):
        aggregate(pd.concat([frame,frame]))


def observations():
    index=pd.RangeIndex(BEGIN+DAY,BEGIN+91*DAY,DAY)
    prices=np.where(np.arange(90)%2,103.,100.)
    return pd.DataFrame(dict(close=prices,close4=prices-.1,volume=2e6),index=index)


def test_ranking_invariant_to_future_changes_and_unlisted_coins():
    x=observations()
    cut=BEGIN+70*DAY
    before=rank({"BTCUSDT":x,"ETHUSDT":x.copy()})
    assert before.cut.min()==BEGIN+60*DAY
    changed=x.copy()
    changed.loc[changed.index>cut,"close"]*=100
    after=rank({"ETHUSDT":changed,"BTCUSDT":x,"NEW":x.loc[x.index>cut]})
    pd.testing.assert_frame_equal(before[before.cut<=cut].reset_index(drop=True),
                                  after[after.cut<=cut].reset_index(drop=True))
    assert list(before[before.cut==cut].symbol)==["BTCUSDT","ETHUSDT"]
    with pytest.raises(ValueError):
        rank({"BTCUSDT":x,FINAL[0]:x})


def test_liquidity_and_volatility_filters_use_only_valid_days():
    x=observations()
    bad=x.copy()
    bad.loc[bad.index[-2],"volume"]=0
    frame=rank({"BTCUSDT":x,"thin":x.assign(volume=100),
                "flat":x.assign(close=10.),"missing":x.drop(x.index[-5]),"bad":bad})
    assert list(frame[frame.cut==frame.cut.max()].symbol)==["BTCUSDT"]


def test_size_cut_market_guard_and_purge():
    end=BEGIN+100*DAY
    def trade(n,t=BEGIN,market="range"):
        return dict(start=t,end=t+M,market=market,rank=n,kind="retest")
    rows=[trade(1),trade(4),trade(None),trade(2,end-3*DAY),trade(1,market="down")]
    assert select(rows,3,BEGIN,end)==rows[:1]
    assert select(rows,5,BEGIN,end)==rows[:2]
    assert select(rows,0,BEGIN,end)==rows[:3]


def test_walk_selection_uses_prior_rows_only(monkeypatch):
    cut=phase109.jan(2023)
    def evaluate(rows,*args):
        return dict(n=len(rows),score=len(rows)),[]
    monkeypatch.setattr(phase109,"evaluate",evaluate)
    rows=[dict(start=cut-i*DAY,end=cut-i*DAY+M,rank=1,kind="retest",market="up") for i in range(4,35)]
    result=phase109.choose(rows,None,cut)
    assert result[2]==31
    assert phase109.choose(rows+[dict(rows[0],start=cut,end=cut+M,rank=5)],None,cut)==result
