"""Fixed protocol v1. Held-out symbols never enter model fitting or threshold selection."""
from contextlib import closing
import pandas as pd
import httpx
from .archive24 import DB, DAY, START, END, PANEL, parse, get
from .strategy_forward import open_readonly
from .audit26 import ROOT
from .meta_history import atomic
from .confirm19 import read
from .edge_history import verify_cutoff

DEV = tuple(s for s in PANEL if s not in {"LUNAUSDT","FTTUSDT","SRMUSDT","XMRUSDT"})
NEW = tuple(s+"USDT" for s in "KSM RUNE CRV GRT ONE ZRX QTUM ICX OMG KAVA".split())
CUTS = (1640995200000,1672531200000,1704067200000,END)
METHODS = ("trend","meta","ensemble","weekly")
PROTOCOL = dict(version=1,dev=DEV,held=NEW,years=CUTS,methods=METHODS,
                count=300,pf=1.5,dd=.12,threshold=.55,normal=.003,stress=.0045,
                draws=10000,hold=4,stop=1.5,target=3,trail=2,risk=.01,
                interval="14-day joint blocks, 2.5% / 4 lower tail",
                promotion="positive net and stress, every fold positive, adjusted bound >0, all gates on BOTH panels")


def download():
    ROOT.mkdir(exist_ok=True,parents=True)
    verify_cutoff()
    if not DB.exists():
        from .archive24 import build
        build()
    with httpx.Client(timeout=25) as client:
        for s in NEW:
            path = ROOT/(s+".json")
            if path.exists():
                continue
            rows = []
            invalid = []
            for start in range(START,END,1000*DAY):
                end = min(start+1000*DAY,END)
                raw = get(client,"klines",symbol=s,interval="1d",startTime=start,endTime=end-1,limit=1000)
                for r in raw:
                    if float(r[7])==0 and r[8]==0:
                        continue
                    try:
                        rows.append(parse(r,start,end))
                    except ValueError:
                        invalid.append(r[0])
            atomic(ROOT/(s+".rejected.json"),invalid)
            atomic(path,rows)


def daily(s):
    if s in DEV:
        with closing(open_readonly(DB)) as db:
            rows = db.execute("select t,o,h,l,c,v,b from bars where s=? and t>=? and t<? order by t",
                              (s,START,END)).fetchall()
    elif s in NEW:
        rows = read(ROOT/(s+".json"))
    else:
        raise ValueError("Outside panel")
    x = pd.DataFrame.from_records(rows,columns="t open high low close volume buy".split()).set_index("t")
    if not x.empty and (not x.index.is_monotonic_increasing or not x.index.is_unique
                        or x.index.min()<START or x.index.max()>=END or (x.index%DAY).any()):
        raise ValueError("Invalid day index")
    return x


if __name__=="__main__":
    download()
