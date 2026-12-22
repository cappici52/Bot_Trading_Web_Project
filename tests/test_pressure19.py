import sqlite3
from server.edge_flow import Flow
from server.pressure19 import pressure,MINUTE


def test_matched_minutes_only():
    db = sqlite3.connect(":memory:")
    db.row_factory = sqlite3.Row
    flow = Flow(db)
    for i in range(101):
        t = i*MINUTE
        flow.append("X",dict(minute=t,buy=2,sell=1,delta=1))
        for j in range(6):
            db.execute("INSERT INTO liquidity VALUES('X',?,?,2,1,33,1,?)",(t+j,t+j,t+100 if i else t-1))
    assert pressure(db,"X",100*MINUTE)["agreement"] is None
    assert pressure(db,"X",101*MINUTE)["agreement"]==1
