import sqlite3
from decimal import Decimal
from server.forward29 import journal,apply,Quote,SYMBOL,SOURCE,VENUE,previous,DAY
from server.study29 import CHECKS,PANELS


def test_gate_and_idempotence():
    db = sqlite3.connect(":memory:")
    journal(db)
    t = DAY*4
    panels = {k:dict(rows={"vote":dict(checks=dict.fromkeys(CHECKS,True))}) for k in PANELS}
    def tick(age):
        q = Quote(SYMBOL,SOURCE,VENUE,"USDT",t,t,1,*map(Decimal,[9999,10,10000,10]))
        apply(db,panels,q,t,t,t,dict(vote=1),t+age)
    tick(7000)
    assert previous(db,"vote")[2]==0
    future = panels.pop("future")
    tick(0)
    assert previous(db,"vote")[2]==0
    panels["future"] = future
    tick(0)
    tick(0)
    assert 0<previous(db,"vote")[2]<1
    assert db.execute("select count(*) from positions").fetchone()[0]==1
    db.close()
