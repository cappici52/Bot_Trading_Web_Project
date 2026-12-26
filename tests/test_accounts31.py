import sqlite3
from server.accounts31 import register,GATES


def test_require_both_and_persist():
    db = sqlite3.connect(":memory:")
    d = {k:dict(rows={"trend":dict(checks=dict.fromkeys(GATES,True))}) for k in ("dev","repeat")}
    d["passed"] = ["trend"]
    c = d["repeat"]["rows"]["trend"]["checks"]
    c["lower"] = False
    assert register(db,d)==[]
    c["lower"] = True
    assert register(db,d)==["trend"]
    db.execute("update accounts set cash=9900")
    register(db,d)
    assert db.execute("select * from accounts").fetchall()==[("trend",9900.)]
    db.close()
