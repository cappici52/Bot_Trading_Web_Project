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
