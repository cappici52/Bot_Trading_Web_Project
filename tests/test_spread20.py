import sqlite3
from server.edge_flow import Flow
from server.spread20 import observed,DAY


def test_only_observed_widths(tmp_path):
    path = tmp_path/"flow.db"
    assert not observed(DAY,path)
    db = sqlite3.connect(path)
    Flow(db)
    with db:
        for t,expiry in [(1,2),(2,1),(3,4),(4,6),(DAY+10,DAY+11)]:
            db.execute("INSERT INTO liquidity VALUES('BTCUSDT',?,?,10,20,0,?,?)",(t,t,t,expiry))
    rows = observed(DAY+2,path)
    assert rows["BTCUSDT"]["median"]==3.5
    assert rows["ETHUSDT"]["median"] is None
    db.close()
