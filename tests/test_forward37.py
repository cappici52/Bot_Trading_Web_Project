import json
import sqlite3
from contextlib import closing

from server import forward37 as f, lab30, journal35


def test_windows_and_restart(tmp_path):
    path, lab, plans = [tmp_path/x for x in ("study", "lab", "plans")]
    start = f.MINUTE
    end = start+7*f.DAY
    assert f.update(0, path, lab, plans)["current"]["plans"] is None
    assert not plans.exists() and not lab.exists()
    with closing(sqlite3.connect(lab)) as db, db:
        lab30.init(db, 0)
        for i, value in enumerate([200, 100, 80, 120]):
            values = {k:value for k in lab30.accounts(db)}
            values["flex.vote"] = 100
            db.execute("INSERT INTO marks VALUES(?,?,?,?,?)",
                       (i, i*f.MINUTE, 1, 2, json.dumps(values)))
        lab30.record(db,"flex.vote",0,1,"BUY",dict(cost=5))
        lab30.record(db,"flex.vote",1,2*f.MINUTE,"SELL",dict(cost=7))
    with closing(sqlite3.connect(plans)) as db:
        journal35.init(db)
        journal35.create(db,"B",dict(created=1,bar=0,action="HOLD"))
        row = journal35.create(db,"B",dict(created=start,bar=1,action="WAIT_CONFIRM",units=1))
        def quote(at, seq, price):
            return dict(at=at,seq=seq,received=at,event=at,offset=0,bid=price,ask=price+1)
        journal35.transition(db,row,"TRACKING",start+250,entryQuote=quote(start+250,1,99),
                             entry=100.05)
        journal35.transition(db,row,"EXIT_PENDING",end-250,trigger=quote(end-250,2,110))
        journal35.transition(db,row,"CLOSED",end,exitQuote=quote(end,3,110),
                             exit=109.945,pnl=109.945*.999-100.05*1.001)
    data = f.update(end+f.MINUTE,path,lab,plans)
    old = data["reports"][7]
    assert old["plans"]["pending"] == 1 and not old["plans"]["closed"]
    assert data["current"]["plans"]["closed"] == 1 and not old["plans"]["holds"]
    btc = old["btc"]
    assert btc["minutes"] == 3 and len(btc["rows"]) == 12
    assert round(btc["rows"][0]["drawdown"],3) == .2
    assert btc["rows"][-1]["cost"] == 2 and btc["rows"][-1]["fills"] == 1
    with closing(sqlite3.connect(plans)) as db, db:
        db.execute("UPDATE events35 SET detail='{}' WHERE state='CLOSED'")
    final = f.update(start+100*f.DAY,path,lab,plans)
    assert final["start"] == start and final["reports"][7] == old
    assert final["current"]["plans"]["invalid"] == 1
    assert final["current"]["plans"]["status"] == "incomplete"
    assert set(final["reports"]) == set(f.DAYS)


def test_fixed_gates_and_stress():
    sample = [(i, 1., 1.) for i in range(60)]
    assert f.summarize(sample,60,0,0,0)["status"] == "collecting"
    assert f.summarize(sample,90,0,0,0)["status"] == "positive"
    assert f.summarize(sample,90,1,0,0)["status"] == "incomplete"
    assert f.summarize(sample[:49],90,0,0,0)["status"] == "incomplete"
    assert f.summarize([(i,1.,3.) for i in range(60)],90,0,0,0)["status"] == "unproven"
    assert f.summarize([],90,0,0,0)["mean"] is None
