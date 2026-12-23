import json
import sqlite3
from contextlib import closing
import numpy as np
from .history25 import STEP, ROOT, SYMBOLS
from .strategy_forward import open_readonly

FIELDS = ["strength","support","resistance","momentum","vol","pressure","relative"]
RULES = ("trend","breakout","bounce","flow")
HOLD = 4


def signals(x):
    x = x.copy()
    c = x.close
    x["vol"] = c.pct_change().rolling(20).std()
    x["strength"] = (c.rolling(8).mean()/c.rolling(32).mean()-1)/x.vol
    x["regime"] = np.select([x.strength>1,x.strength< -1],["up","down"],default="range")
    x["support"] = c/x.low.shift().rolling(20).min()-1
    x["resistance"] = c/x.high.shift().rolling(20).max()-1
    x["relative"] = x.volume/x.volume.rolling(20).mean()
    x["momentum"] = c.pct_change(4)
    x["pressure"] = 2*x.buy.rolling(4).sum()/x.volume.rolling(4).sum()-1
    x["trend"] = (x.regime=="up") & (x.momentum>0)
    x["breakout"] = (x.resistance>0) & (x.relative>1)
    x["bounce"] = (x.regime=="range") & x.support.between(0,x.vol) & (c>x.open)
    x["flow"] = (x.pressure>.1) & (x.relative>1) & (x.regime!="down")
    return x.replace([np.inf,-np.inf],np.nan)


def examples(bars,n,s):
    x = signals(bars)
    x["entry"] = x.index+n*STEP
    x["end"] = x.entry+HOLD*n*STEP
    x["s"] = s
    x["gross"] = x.close.shift(-HOLD)/x.open.shift(-1)-1
    x["worst"] = x.low.rolling(HOLD).min().shift(-HOLD)/x.open.shift(-1)-1
    return x[x.entry%(HOLD*n*STEP)==0].dropna(subset=FIELDS+["gross","worst"])


def depth(path=ROOT.parent/"phase24"/"depth.sqlite"):
    if not path.is_file():
        return []
    rows = []
    try:
        with closing(open_readonly(path)) as db:
            for s in SYMBOLS:
                values = []
                for t,raw in db.execute("select at,levels from samples where s=? order by at desc limit 120",(s,)):
                    try:
                        y = json.loads(raw)
                        sides = [np.array(y[k],float) for k in ("bids","asks")]
                        if not all(a.shape==(10,2) and np.isfinite(a).all() and (a>0).all() for a in sides):
                            continue
                        if not (sides[0][0,0]<sides[1][0,0] and (np.diff(sides[0][:,0])<0).all()
                                and (np.diff(sides[1][:,0])>0).all()):
                            continue
                        b,a = [z.prod(1).sum() for z in sides]
                        values.append((t,(b-a)/(b+a)))
                    except (ValueError,KeyError,TypeError):
                        continue
                if values:
                    rows.append(dict(s=s,n=len(values),at=values[0][0],mean=float(np.mean([i for _,i in values]))))
    except sqlite3.Error:
        return []
    return rows
