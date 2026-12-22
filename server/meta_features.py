"""Features visible at each decision boundary and Phase 16 technical proposals."""
import sqlite3
from contextlib import closing

import numpy as np
import pandas as pd

from .horizon_models import features
from .horizons import DAY, STYLES, SYMBOLS
from .meta_history import ROOT


def record_depth(state, now, root=ROOT):
    if not state.get("paper_only") or not state.get("fresh") or state.get("halted"):
        return 0
    values = []
    for row in state["rows"]:
        if row["role"]!="A":
            continue
        for p in row["plans"]:
            depth = p.get("depth")
            if (p["symbol"] in SYMBOLS and depth is not None and -100<=depth<=100
                    and 0<p["bid"]<p["ask"] and p["at"]<=now<p["expires"]<=p["at"]+5000):
                spread = 20000*(p["ask"]-p["bid"])/(p["ask"]+p["bid"])
                values.append((now,p["symbol"],p["at"],depth,spread))
    if values:
        with closing(sqlite3.connect(root/"depth.sqlite3")) as db, db:
            db.execute("CREATE TABLE IF NOT EXISTS depth(at INTEGER,symbol TEXT,quote INTEGER,imbalance REAL,"
                       "spread REAL,PRIMARY KEY(symbol,quote))")
            db.executemany("INSERT OR IGNORE INTO depth VALUES(?,?,?,?,?)",values)
            return db.total_changes
    return 0


def enrich(bars, btc, style):
    x = features(bars,btc,style)
    c,h,l,v = (bars[k] for k in ("close","high","low","volume"))
    def ema(s,n):
        return s.ewm(span=n,adjust=False).mean()
    macd = ema(c,12)-ema(c,26)
    x["macd"] = (macd-ema(macd,9))/c
    up,down = h.diff(),-l.diff()
    pos = ema(up.where((up>down)&(up>0),0),27)
    neg = ema(down.where((down>up)&(down>0),0),27)
    x["adx"] = ema((pos-neg).abs()/(pos+neg),27)
    x["stoch"] = (c-l.rolling(14).min())/(h.rolling(14).max()-l.rolling(14).min())
    x["bollinger"] = (c-c.rolling(20).mean())/(2*c.rolling(20).std())
    volume = v.rolling(24).sum()
    x["vwap"] = c/(((h+l+c)/3*v).rolling(24).sum()/volume)-1
    x["obv"] = (np.sign(c.diff())*v).rolling(24).sum()/volume
    x["flow"] = (2*bars.buy-v).rolling(24).sum()/volume
    phase = 2*np.pi*((c.index+style.step)%DAY)/DAY
    x["hour_sin"],x["hour_cos"] = np.sin(phase),np.cos(phase)
    x["weekend"] = ((c.index+style.step+7*3600000)//DAY+3)%7>=5
    x["regime"] = np.sign(x.trend)*(x.trend.abs()>.001)
    return x.replace([np.inf,-np.inf],np.nan)


def prepared(market, btc, role):
    style = STYLES[role]
    bars = market[role]
    bench = btc[role].reindex(bars.index)
    groups = (bars.index.to_series().diff()!=style.step).cumsum()
    x = pd.concat([enrich(chunk,bench.loc[chunk.index],style) for _,chunk in bars.groupby(groups)])
    at = bars.index+style.step
    aligned = []
    ready = np.ones(len(x),bool)
    for k in list(STYLES)[list(STYLES).index(role):]:
        step = STYLES[k].step
        close = market[k].close
        good = close.index.to_series().diff(49)==49*step
        # Exact indexing prevents carrying a previous EMA across a missing higher bar.
        segments = (close.index.to_series().diff()!=step).cumsum()
        avg = close.groupby(segments).transform(lambda v:v.ewm(span=20,adjust=False).mean())
        side = (close>avg).where(good)
        view = side.reindex(at//step*step-step)
        ready &= view.notna().to_numpy()
        aligned.append(view.eq(True).to_numpy(dtype=float))
    x["breadth"] = np.mean(aligned,axis=0)
    points = (x.trend>0).astype(int)+(x.ema>0).astype(int)+x.rsi.between(.45,.75).astype(int)
    points += (x.r3>0).astype(int)+(x.volume>=.8).astype(int)+(x.breadth>=.5).astype(int)
    ready &= (bars.index.to_series().diff(40*style.factor)==40*style.factor*style.step).to_numpy()
    ready &= bench.close.rolling(7).count().eq(7).to_numpy()
    ready &= x.notna().all(axis=1).to_numpy()
    buy = ready&(points>=5)&(x.trend>0)&(x.ema>0)&(x.rsi<=.75)
    sell = (x.ema<0)&(x.r3<0)
    return x.astype(float),buy.to_numpy(),sell.to_numpy()
