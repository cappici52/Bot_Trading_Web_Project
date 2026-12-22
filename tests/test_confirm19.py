import sqlite3
import pytest
from server.confirm19 import DAY,check,atomic


def test_locked_fresh_window(tmp_path):
    research = tmp_path/"research.json"
    atomic(research,{k:{} for k in "ABCDE"})
    src = tmp_path/"history.sqlite3"
    plan,result = check(tmp_path,src,DAY+100)
    assert plan["start"]==2*DAY and result is None and not src.exists()
    db = sqlite3.connect(src)
    db.execute("CREATE TABLE bars(symbol,interval,t,o,h,l,c,v)")
    db.close()
    _,result = check(tmp_path,src,plan["release"])
    assert result["A"]["blocked"]==["coverage"]
    assert check(tmp_path,tmp_path/"absent",plan["release"]+1)[1]==result
    atomic(research,{})
    with pytest.raises(ValueError):
        check(tmp_path,src,plan["release"])


def test_confirmation_with_complete_bars(tmp_path):
    import numpy as np
    from server.confirm19 import SYMBOLS,evaluate_role
    from server.filter19 import FIELDS
    db = sqlite3.connect(":memory:")
    db.execute("CREATE TABLE bars(symbol,interval,t,o,h,l,c,v)")
    for s in SYMBOLS:
        for i in range(1440):
            c = 100+i*.04+float(np.sin(i*.35))
            db.execute("INSERT INTO bars VALUES(?,?,?,?,?,?,?,1)",(s,"1m",i*60000,c,c+.15,c-.15,c))
    m = dict(fields=FIELDS,center=[0]*11,scale=[1]*11,weights=[0]*12,threshold=.4,prior=.45)
    v = dict(chosen=dict(stress=-.01))
    result = evaluate_role(db,"A",dict(start=0,end=DAY),dict(model=m,validation=v))
    assert result["metrics"]["n"]>0 and "validation" in result["blocked"]
    atomic(tmp_path/"result.json",result)
