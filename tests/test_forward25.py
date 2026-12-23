import sqlite3
from decimal import Decimal
from server.forward25 import journal, observe, CHECKS, Quote, SOURCE, VENUE, STEP, HOLD


def test_only_passed_fresh_and_open(tmp_path):
    db = sqlite3.connect(tmp_path/"paper")
    journal(db)
    row = dict(frame="15m",method="flow",passed=True,checks=dict.fromkeys(CHECKS,True))
    t = STEP*HOLD
    def tick(event,at,session):
        q = Quote("BTCUSDT",SOURCE,VENUE,"USDT",event,at,1,*map(Decimal,[99,50,100,50]))
        observe(db,row,q,at,session,t)
    row["checks"]["factor"] = False
    tick(t,t,t)
    row["checks"]["factor"] = True
    tick(t,t+6000,t)
    tick(t,t,t-40000)
    assert not db.execute("select * from trades").fetchall()
    tick(t,t,t)
    tick(t,t,t)
    tick(t*2,t*2,t*2)
    assert 0<db.execute("select proceeds from trades").fetchone()[0]<1000
    assert db.execute("select count(*) from trades").fetchone()[0]==1
    db.close()
