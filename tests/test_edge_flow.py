import sqlite3
from types import SimpleNamespace

from server.edge_flow import Flow, MINUTE


def test_cvd_gap_duplicate_and_unavailable():
    db = sqlite3.connect(":memory:")
    flow = Flow(db)
    for i in [*range(31),30,23]:
        flow.append("BTCUSDT",dict(minute=i*MINUTE,buy=i,sell=1,delta=i-1))
    assert db.execute("SELECT count(*) FROM pressure").fetchone()[0]==31
    cvd,n,z = db.execute("SELECT cvd,streak,volume_z FROM pressure ORDER BY minute DESC").fetchone()
    assert n==31 and cvd==434 and z>1
    flow.append("BTCUSDT",dict(minute=32*MINUTE,buy=1,sell=4,delta=-3))
    assert db.execute("SELECT cvd,streak,volume_z FROM pressure ORDER BY minute DESC").fetchone()==(-3,1,None)
    db.row_factory = sqlite3.Row
    offline = SimpleNamespace(quote=lambda *args: None)
    flow.sample(offline,33*MINUTE)
    assert all(not row["pressure"] and not row["depth"] for row in flow.status(offline,33*MINUTE))
