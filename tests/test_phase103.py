import json
import sqlite3
from types import SimpleNamespace

import pandas as pd

from server.live103 import completed
from server.market_data.binance import remember_buy
from server.phase103 import compare, DAY, decide, KEY, WINDOW


def test_all_reasons_and_rolling():
    def gate(values):
        return decide("up",[1]*21,.6,3,1,2.5,values)
    assert gate([1]*19)["reasons"]==["warmup"]
    assert gate([-50]+[1]*WINDOW)["allowed"]
    assert gate([50]+[-1]*WINDOW)["reasons"]==["decay"]
    assert decide("down",[2]*20+[1],.5,3,1,2,[1]*20)["reasons"]==["btc","volume","buy","wick"]
    assert decide("up",[1]*21,None,3,1,3,[1]*20)["reasons"]==["missing"]


def test_cut_excludes_unclosed_outcomes_and_future_volumes():
    days=pd.DataFrame(dict(volume=[1]*50,buy=[.6]*50,high=[3]*50,low=[1]*50,close=[3]*50),
                      index=pd.RangeIndex(0,50*DAY,DAY))
    rows=[dict(start=i*DAY,end=(i+1)*DAY,net=.01,gross=.012,double=.008,stress=.009,
               market="up",hit=1,reason="trail") for i in range(21,42)]
    expected=compare(rows,days)
    assert expected["kept"]["n"]==1
    days.loc[41*DAY:,"buy"]=0
    assert compare(rows,days)==expected
    rows[-2]["end"]+=1
    assert compare(rows,days)["base"]["n"]==0


def test_forward_never_counts_old_late_gap_or_future():
    db=sqlite3.connect(":memory:")
    db.execute("CREATE TABLE samples(k,cut,stage,data)")
    for stage,late,end,version in [("closed",False,8,1),("closed",True,8,1),("gap",False,8,1),
                                   ("closed",False,11,1),("closed",False,8,0)]:
        p=dict(late=late,result=dict(end=end),gate103=dict(version=version))
        db.execute("INSERT INTO samples VALUES(?,?,?,?)",("X/"+KEY,1,stage,json.dumps(p)))
    assert len(completed(db,"X",10))==1
    db.close()


def test_missing_taker_volume_drops_prior_reading():
    engine=SimpleNamespace(daily_buy={})
    remember_buy(engine,"X",1,"1.2")
    assert engine.daily_buy["X"]==(1,1.2)
    remember_buy(engine,"X",2,None)
    assert not engine.daily_buy
