import sqlite3

import numpy as np
import pandas as pd
import pytest

from server.meta_study import windows, stats, reserve, confidence, DAY, STYLES


def test_all_windows_are_purged_and_sealed():
    events=pd.DataFrame({"at":np.arange(1000)*DAY})
    for r in "ABCDE":
        style=STYLES[r]
        parts=windows(events,0,800*DAY,1000*DAY,style)
        for a,b in zip(parts,parts[1:]):
            assert a["at"].max()+(style.bars+1)*style.step<b["at"].min()
    db=sqlite3.connect(":memory:")
    reserve(db,"E",10,20)
    for a,b in [(10,20),(5,11),(19,30),(11,15)]:
        with pytest.raises(ValueError):
            reserve(db,"E",a,b)
    reserve(db,"E",20,30)


def test_costs_and_empty_rejection():
    df=pd.DataFrame(dict(exit=np.arange(100)*DAY,net=.01,stress=.008,size=.1))
    r,curve=stats(df,0,100*DAY)
    assert r["net"]==pytest.approx(10) and r["costs"]==pytest.approx(8)
    ci,edge=confidence(df,curve,90)
    assert ci[0]>0 and edge>0
    empty,_=stats(df.iloc[:0],0,100*DAY)
    assert empty["mean"] is None and empty["count"]==0
