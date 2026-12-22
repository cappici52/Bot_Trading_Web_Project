"""Read-only baseline audit. Excursion and post-exit fields are diagnostics only."""
from contextlib import closing

import numpy as np
import pandas as pd

from .edge_history import ROOT, LIMIT, frames, verify_cutoff
from .horizons import STYLES, SYMBOLS
from .meta_events import proposals, take
from .meta_history import atomic
from .strategy_forward import open_readonly


def diagnose(trades,bars,style):
    t = bars.index.to_numpy()
    o,h,l,c = [bars[k].to_numpy() for k in ("open","high","low","close")]
    highs = bars.high.rolling(20).max().to_numpy()
    cfg = style.settings()
    fee = cfg.fee_bps/10000
    half = (cfg.slippage_bps+cfg.spread_bps/2)/10000
    rows = []
    for row in trades.to_dict("records"):
        i = row["index"]+1
        j = np.searchsorted(t,row["exit"])
        # Include the exit execution but no unknown price path inside that candle.
        gross = (1+row["net"])*(1+half)*(1+fee)/((1-half)*(1-fee))-1
        realized = o[i]*(1+gross)
        peak = max(o[i],realized,max(h[i:j],default=o[i]))
        trough = min(o[i],realized,min(l[i:j],default=o[i]))
        later = j+3
        rebound = None
        if later<len(t) and t[later]-t[j]==3*style.step:
            rebound = float(c[later]>o[i])
        rows.append(dict(symbol=row["symbol"],hour=int(t[i]//3600000+7)%24,exit=row["reason"],
                         net=row["net"],gross=gross,drag=gross-row["net"],fee=fee*(1+gross),
                         near=float(o[i]>=highs[i-1]*.999),mfe=peak/o[i]-1,mae=trough/o[i]-1,
                         delay=o[i+1]/o[i]-1,after=rebound,loss=float(row["net"]<0)))
    return rows


def summarize(df):
    if df.empty:
        return dict(count=0)
    stops = df[df.exit.isin(["trail","stop"])]
    losses = df[df.loss==1]
    def mean(x):
        return float(x.mean()*100) if x.notna().any() else None
    def by(key):
        return {str(k):dict(n=len(g),mean=mean(g.net)) for k,g in df.groupby(key)}
    return dict(count=len(df),mfe=mean(df.mfe),mae=mean(df.mae),near=mean(df.near),delay=mean(df.delay),
                gross=mean(df.gross),net=mean(df.net),drag=mean(df.drag),fee=mean(df.fee),
                lostGains=mean((losses.mfe>losses.drag).astype(float)),rebound=mean(stops.after),
                stops=int(stops.after.count()),lossCount=len(losses),hours=by("hour"),exits=by("exit"),
                assets=by("symbol"),costFlips=int(((df.gross>0)&(df.net<=0)).sum()))


def audit(root=ROOT):
    verify_cutoff()
    with closing(open_readonly(root/"history.sqlite3")) as db:
        market = {s:{} for s in SYMBOLS}
        for r in STYLES:
            for s,bars in frames(db,r).items():
                market[s][r] = bars
    report = {}
    for r in "EDCBA":
        records = []
        for s in SYMBOLS:
            events,_ = proposals(market[s],market[SYMBOLS[0]],r,s)
            bars = market[s][r]
            boundary = bars.index[0]+(LIMIT-bars.index[0])*3//4
            view = events[events["at"]<boundary-(STYLES[r].bars+5)*STYLES[r].step]
            records.extend(diagnose(take(view),bars,STYLES[r]))
        report[r] = summarize(pd.DataFrame(records))
        print(r,len(records),flush=True)
    atomic(root/"audit.json",report)


if __name__=="__main__":
    audit()
