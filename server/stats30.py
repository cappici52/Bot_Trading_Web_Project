import json
from .lab30 import DAY, CAPITAL, accounts

DAYS = (7,30,60,90)


def stats(db,end):
    start = db.execute("select started from config").fetchone()[0]
    peak = dict.fromkeys(accounts(db),CAPITAL)
    dd = dict.fromkeys(peak,0.)
    curve = []
    count,last = 0,None
    step = max(60000,(end-start)//400)
    point = None
    for at,raw in db.execute("select at,values_json from marks where at<? order by minute",(end,)):
        values = json.loads(raw)
        count += 1
        last = at
        for k,v in values.items():
            peak[k] = max(peak[k],v)
            dd[k] = max(dd[k],1-v/peak[k])
        point = dict(at=at,values=values)
        if not curve or at-curve[-1]["at"]>=step:
            curve.append(point)
    if point and point!=curve[-1]:
        curve.append(point)
    rows = {}
    for key in peak:
        tx = db.execute("select detail from journal where account=? and at<? order by slot desc limit 1",
                        (key,end)).fetchone()
        a = json.loads(tx[0]) if tx else {}
        rows[key] = dict(net=point["values"][key]-CAPITAL if point else None,
                         dd=dd[key] if point else None,cost=a.get("cost",0),fills=a.get("fills",0))
    return dict(last=last,end=end,coverage=count/max(1,(end-1)//60000-start//60000+1),rows=rows,curve=curve)


def checkpoints(db,t):
    start = db.execute("select started from config").fetchone()[0]
    done = dict(db.execute("select days,detail from reports"))
    for day in DAYS:
        end = start+day*DAY
        if day not in done and t>=end:
            snapshot = stats(db,end)
            del snapshot["curve"]
            with db:
                db.execute("insert or ignore into reports values(?,?)",(day,json.dumps(snapshot)))
    return {d:json.loads(raw) for d,raw in db.execute("select days,detail from reports")}
