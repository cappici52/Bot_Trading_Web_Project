"""Observed full bid/ask widths in basis points from Phase 18 only."""
from contextlib import closing
import numpy as np
from .research19 import EDGE, SYMBOLS, open_readonly
from .horizons import DAY


def summary(values):
    if not len(values):
        return dict(n=0,median=None,p95=None)
    med,p95 = np.quantile(values,[.5,.95])
    return dict(n=len(values),median=float(med),p95=float(p95))


def observed(at,path=EDGE/"forward"/"feed.sqlite3"):
    if not path.is_file():
        return {}
    with closing(open_readonly(path)) as db:
        result = {}
        for s in SYMBOLS:
            rows = db.execute("SELECT at,spread FROM liquidity WHERE symbol=? AND at BETWEEN ? AND ? "
                              "AND expires>=at AND bid>0 AND ask>0 AND spread>0 ORDER BY at",
                              (s,at-DAY,at)).fetchall()
            result[s] = dict(last=rows[-1][0] if rows else None,**summary([r[1] for r in rows]))
        return result
