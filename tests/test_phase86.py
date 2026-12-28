import json
import sqlite3

import numpy as np
import pandas as pd
import pytest

from server.phase86 import journal
from server.planner35 import context, propose, MINUTE, DAY, HOUR
from server.replay86 import aggregate, candidate, contexts, follow, summarize, window, STEP


def test_completed_frames_equal_live_and_future_mutation_is_invisible():
    start = 80*DAY
    end = start+STEP*2
    times = pd.RangeIndex(0,end,MINUTE)
    x = np.arange(len(times))*.001+100
    frame = pd.DataFrame(dict(open=x,high=x+1,low=x-1,close=x,volume=1.),index=times)
    _,c = next(contexts(frame,frame,start,end))
    frames = {k:aggregate(frame,v) for k,v in
              {"1h":HOUR,"4h":4*HOUR,"1d":DAY,"1m":MINUTE}.items() if k!="1m"}
    frames["1m"] = aggregate(frame.loc[start-250*MINUTE:],MINUTE)
    assert c==context(frames,frames["1h"],start)
    p = candidate(c,start)
    q = propose(c,c["close"],1,1,1,"quiet",start)
    for k in ("entry","zone","targets","stop","rr","expires","units"):
        assert p[k]==q[k]
    assert p["possible"]==(not q["blocks"])
    blocked = propose(c,c["close"],6,-1,None,"recent",start)
    assert blocked["blocks"][:3]==["cost","flow","news"]
    assert blocked["action"]=="HOLD"
    frame.loc[start:]*=2
    assert next(contexts(frame,frame,start,end))[1]==c
    with pytest.raises(ValueError):
        window(frame.drop(start),start,end)


def simulate(prices,**params):
    p = dict(created=0,expires=HOUR,stop=95,targets=[105,110,115],zone=[99,100],
             entry=100,units=1,trail=5,style="day",aligned=True,blocks=[],possible=True)
    p.update(params)
    return follow(p,{0:p},prices,0,len(prices)*MINUTE)


def test_delay_stop_priority_stress_and_pending():
    pre = (100,120,90,100)
    assert simulate([pre,(100,101,99,100)])[1]=="pending"
    assert simulate([pre,pre],aligned=False)[1]=="cancel"
    at,status,row = simulate([pre,pre])
    assert status=="closed" and at==2*MINUTE and row["reason"]=="stop"
    assert row["stress"]<row["net"]<row["gross"]==-5
    assert summarize([row])["wins"]==0


def test_trail_next_minute_and_gap_fill():
    _,_,r = simulate([(100,100,100,100),(100,109,96,106),(103,104,102,103)])
    assert r["reason"]=="gap" and r["gross"]==3
    assert simulate([(100,100,100,100),(100,101,99,101)],expires=MINUTE)[1]=="expired"


def test_interrupted_is_never_scored():
    with sqlite3.connect(":memory:") as db:
        db.execute("CREATE TABLE plans35(state,plan,progress)")
        for state,x in [("INTERRUPTED",dict(entry=100,cause="gap",pnl=55)),
                        ("CLOSED",dict(entry=100,pnl=-1)),("HOLD",{})]:
            db.execute("INSERT INTO plans35 VALUES(?,?,?)",(state,json.dumps(dict(blocks=["cost"])),json.dumps(x)))
        out = journal(db)
        assert out["wins"]==0 and out["net"]==-1 and out["entered"]==2
        assert out["causes"]=={"gap":1} and out["blocks"]=={"cost":1}
