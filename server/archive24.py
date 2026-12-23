import math
import shutil
import sqlite3
from contextlib import closing
from .catalog24 import ROOT, DAY, get, httpx, atomic
from .runtime import execution_lock

START, END = 1609459200000, 1725062400000
PANEL = [s+"USDT" for s in """
BTC ETH SOL BNB XRP ADA DOT LTC BCH DOGE LINK XLM ETC ATOM EOS TRX
XMR DASH ZEC FIL XTZ ALGO VET UNI AAVE SUSHI COMP MKR SNX YFI MATIC
AVAX NEAR EGLD THETA IOTA NEO FTT SRM LUNA WAVES ZIL BAT ENJ
""".split()]
DB = ROOT/"daily.sqlite"


def parse(row, start, end):
    t = int(row[0])
    o,h,l,c,v,b = (float(row[i]) for i in (1,2,3,4,7,10))
    if not (start <= t < end and t%DAY == 0 and row[6]==t+DAY-1
            and 0 < l <= o <= h < math.inf and l <= c <= h
            and 0 <= b <= v < math.inf and v > 0 and row[8] > 0):
        raise ValueError("Invalid bar")
    return t,o,h,l,c,v,b


def build():
    ROOT.mkdir(parents=True,exist_ok=True)
    with execution_lock(ROOT/"build"), closing(sqlite3.connect(DB)) as db, httpx.Client(timeout=25) as client:
        db.executescript("""
        create table if not exists bars(s text,t integer,o real,h real,l real,c real,v real,b real,primary key(s,t));
        create table if not exists pages(s text,t integer,bad integer,primary key(s,t));
        """)
        audit = {}
        for s in PANEL:
            for start in range(START,END,1000*DAY):
                if db.execute("select 1 from pages where s=? and t=?",(s,start)).fetchone():
                    continue
                if shutil.disk_usage(ROOT).free < 512*1024**2 or DB.stat().st_size > 64*1024**2:
                    raise OSError("Disk budget")
                end = min(END,start+1000*DAY)
                rows = get(client,"klines",symbol=s,interval="1d",startTime=start,endTime=end-1,limit=1000)
                good = {}
                for r in rows:
                    try:
                        bar = parse(r,start,end)
                    except (IndexError,ValueError,TypeError):
                        continue
                    good[bar[0]] = bar if bar[0] not in good else None
                valid = [(s,*bar) for bar in good.values() if bar]
                with db:
                    db.executemany("insert into bars values(?,?,?,?,?,?,?,?)",valid)
                    db.execute("insert into pages values(?,?,?)",(s,start,len(rows)-len(valid)))
            n,first,last = db.execute("select count(*),min(t),max(t) from bars where s=?",(s,)).fetchone()
            audit[s] = dict(days=n,first=first,last=last,missing=(END-START)//DAY-n,
                            rejected=db.execute("select sum(bad) from pages where s=?",(s,)).fetchone()[0])
            atomic(ROOT/"audit.json",audit)


if __name__ == "__main__":
    build()
