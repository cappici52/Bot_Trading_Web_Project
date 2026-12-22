"""Live top-ten liquidity and contiguous taker volume observations."""
from statistics import fmean, pstdev

from .horizons import MINUTE, SYMBOLS
from .league import eligible


class Flow:
    def __init__(self, db):
        self.db = db
        db.executescript("""
            CREATE TABLE IF NOT EXISTS liquidity(symbol TEXT, at INTEGER, sequence INTEGER,
                bid REAL, ask REAL, imbalance REAL, spread REAL, expires INTEGER,
                PRIMARY KEY(symbol,sequence));
            CREATE INDEX IF NOT EXISTS latest_depth ON liquidity(symbol,at);
            CREATE TABLE IF NOT EXISTS pressure(symbol TEXT, minute INTEGER, buy REAL, sell REAL,
                delta REAL, cvd REAL, streak INTEGER, volume_z REAL, PRIMARY KEY(symbol,minute));
        """)

    def sample(self, source, at):
        with self.db:
            for s in SYMBOLS:
                q = source.quote(s,at)
                if not eligible(q,s,at):
                    continue
                d = source.liquidity(q,at)
                if not d:
                    continue
                self.db.execute("INSERT OR IGNORE INTO liquidity VALUES(?,?,?,?,?,?,?,?)",
                    (s,at,q.sequence,d["bid_depth"],d["ask_depth"],d["imbalance"],d["spread_bps"],d["valid_until"]))
                if d["flow"]:
                    self.append(s,d["flow"])

    def append(self,s,f):
        rows = self.db.execute("SELECT minute,cvd,streak,buy+sell FROM pressure WHERE symbol=? "
                               "ORDER BY minute DESC LIMIT 30",(s,)).fetchall()
        t = f["minute"]
        if rows and t<=rows[0][0]:
            return
        cvd,n,z = 0.,0,None
        if rows and t==rows[0][0]+MINUTE:
            cvd,n = rows[0][1:3]
            volumes = [r[3] for r in rows]
            if n>=30 and (sd:=pstdev(volumes)):
                z = (f["buy"]+f["sell"]-fmean(volumes))/sd
        self.db.execute("INSERT INTO pressure VALUES(?,?,?,?,?,?,?,?)",
            (s,t,f["buy"],f["sell"],f["delta"],cvd+f["delta"],n+1,z))

    def status(self,source,at):
        result = []
        for s in SYMBOLS:
            q = source.quote(s,at)
            live = source.liquidity(q,at) if eligible(q,s,at) else None
            row = self.db.execute("SELECT * FROM pressure WHERE symbol=? ORDER BY minute DESC LIMIT 1",(s,)).fetchone()
            current = live and live["flow"] and row and live["flow"]["minute"]==row["minute"]
            result.append(dict(symbol=s,depth=live,pressure=dict(row) if current else None,
                               last=row["minute"] if row else None))
        return result
