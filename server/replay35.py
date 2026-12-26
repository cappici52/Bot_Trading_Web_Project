"""Technical-only diagnostic. Fixed daily observation, never used for approval."""
from contextlib import closing
from .edge_history import ROOT as PRIOR, LIMIT, open_readonly, verify_cutoff
from .planner35 import MINUTE,HOUR,DAY,Bar,context,levels,FEE,SLIP
from .league import SYMBOLS
from .rules31 import exit_price
from .sources27 import read,atomic,execution_lock

ROOT = PRIOR.parent/"phase35"
REPORT = ROOT/"technical.json"


def historical(db,s,role,at,n):
    rows = db.execute("""SELECT t,o,h,l,c,v FROM bars WHERE role=? AND symbol=? AND t<?
                         ORDER BY t DESC LIMIT ?""",(role,s,at,n))
    return [Bar(*row) for row in reversed(rows.fetchall())]


def inspect_path(c,path,at):
    if len(path)!=180 or any(b.time!=at+i*MINUTE for i,b in enumerate(path)):
        return None
    # Next open only, no retroactive entry at an intrabar low.
    entry = path[0].open
    anchor = min(c["close"],c["support"]+.5*c["atr"]) if c["state"]=="range" else c["close"]
    if not anchor-.15*c["atr"]<=entry<=anchor or c["state"] in ("volatile","down"):
        return None
    p = levels(entry,c["atr"])
    if p["rr"]<1.25:
        return None
    for i,b in enumerate(path):
        sale = exit_price(dict(stop=p["stop"],target=p["targets"][2]),b.open,b.high,b.low,b.close,i+1,180)
        if sale:
            return float(sale[0]*(1-FEE)*(1-SLIP)/(entry*(1+SLIP)*(1+FEE))-1)
        if b.high>=p["targets"][0]:
            p["stop"] = max(p["stop"],b.high-p["trail"])


def run():
    ROOT.mkdir(exist_ok=True,parents=True)
    with execution_lock(ROOT/"technical"):
        if REPORT.exists():
            return read(REPORT)
        verify_cutoff()
        start = LIMIT-180*DAY
        out = {}
        with closing(open_readonly(PRIOR/"history.sqlite3")) as db:
            for s in SYMBOLS:
                results = []
                for at in range(start,LIMIT,DAY):
                    frames = {k:historical(db,s,role,at,n) for k,role,n in
                              (("1m","A",250),("1h","D",80),("4h","E",80),("1d","F",80))}
                    c = context(frames,historical(db,"BTCUSDT","D",at,49),at)
                    ret = inspect_path(c,historical(db,s,"A",at+3*HOUR,180),at)
                    if ret is not None:
                        results.append(ret)
                out[s] = dict(n=len(results),wins=sum(r>0 for r in results),
                              mean=sum(results)/len(results) if results else None)
        result = dict(start=start,end=LIMIT,rows=out)
        atomic(REPORT,result)
        return result


if __name__=="__main__":
    print(run())
