"""Contemporaneous book and taker agreement. Never an execution signal."""
from contextlib import closing
from .research19 import EDGE, open_readonly, SYMBOLS
from .horizons import MINUTE


def pressure(db,s,at):
    # Only fully elapsed minute buckets with at least six valid snapshots.
    end = at//MINUTE*MINUTE
    rows = db.execute("""
        SELECT p.minute,p.delta,p.cvd,p.streak,p.volume_z,avg(l.imbalance) AS book,
               avg(l.spread) AS spread FROM pressure p JOIN liquidity l
        ON l.symbol=p.symbol AND l.at>=p.minute AND l.at<p.minute+60000 AND l.expires>=l.at
        WHERE p.symbol=? AND p.minute>=? AND p.minute<?
        GROUP BY p.minute HAVING count(*)>=6 ORDER BY p.minute
    """,(s,end-1440*MINUTE,end)).fetchall()
    both = [r for r in rows if r["book"] and r["delta"]]
    agreement = sum(r["book"]*r["delta"]>0 for r in both)/len(both) if len(both)>=100 else None
    return dict(symbol=s,n=len(both),agreement=agreement,last=dict(rows[-1]) if rows else None)


def observe(at,path=EDGE/"forward"/"feed.sqlite3"):
    if not path.is_file():
        return []
    with closing(open_readonly(path)) as db:
        return [pressure(db,s,at) for s in SYMBOLS]
