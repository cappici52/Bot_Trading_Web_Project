from server.forward26 import journal,observe,Quote,SOURCE,VENUE,DAY,Decimal,sqlite3,closing
from server.lab26 import promoted,P
import json


def test_promotion():
    yes = dict(name="trend",passed=True,checks=dict.fromkeys(
        ["count","factor","dd","profit","stress","interval","periods"],True))
    r = dict(protocol=json.loads(json.dumps(P)),dev=[yes],held=[])
    assert promoted(r)==[]
    r["held"] = [yes]
    assert promoted(r)==["trend"]
    yes["checks"]["stress"] = False
    assert promoted(r)==[]


def test_only_fresh(tmp_path):
    with closing(sqlite3.connect(tmp_path/"virtual")) as db:
        journal(db)
        t = 4*DAY
        s = "BTCUSDT"
        signals = {s:dict(day=t,yes=["trend"],size=.3,atr=.02,ready=t)}
        def tick(dt,bid,age=0,allowed=("trend",)):
            q = Quote(s,SOURCE,VENUE,"USDT",t+dt-age,t+dt,1,*map(Decimal,[bid,10,bid+1,10]))
            observe(db,allowed,q,t+dt,t,{s},signals)
        tick(0,99,allowed=())
        tick(7000,99,6000)
        assert not db.execute("select * from trades").fetchall()
        tick(8000,99)
        tick(9000,96)
        tick(10000,99)
        assert db.execute("select amount,pnl from trades").fetchone()[1]<0
        assert db.execute("select count(*) from trades").fetchone()[0]==1
