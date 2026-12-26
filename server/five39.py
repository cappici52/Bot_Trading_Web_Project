"""Isolated local Freqtrade signal research with the strategies' five-minute parameters."""
from contextlib import closing
import hashlib
from importlib.metadata import version
import json
import sqlite3
import numpy as np
import pandas as pd

from .allocation39 import ROOT, PRIOR, CAPITAL, COST, DAY, SPLIT, END, measures
from .contract38 import DIGEST

NAMES = ("BTCUSDT","ETHUSDT","SOLUSDT")
STEP = 300000
START = SPLIT+DAY


def candles(db, symbol):
    x = pd.read_sql_query("""SELECT t,o AS open,h AS high,l AS low,c AS close,v AS volume
        FROM bars WHERE role='B' AND symbol=? AND t>=? AND t<? ORDER BY t""",
        db, params=(symbol,SPLIT,END), index_col="t")
    if (not x.index.equals(pd.RangeIndex(SPLIT,END,STEP)) or not np.isfinite(x.to_numpy()).all()
            or not x.open.between(x.low,x.high).all() or not x.close.between(x.low,x.high).all()
            or not (x.low>0).all() or not (x.volume>0).all()):
        raise ValueError("Incomplete or invalid 5m history")
    return x


def actions(strategy, frame, symbol):
    x = frame.reset_index(drop=True).copy()
    x["date"] = pd.to_datetime(frame.index, unit="ms", utc=True)
    meta = dict(pair=symbol[:-4]+"/USDT")
    for fn in (strategy.populate_indicators, strategy.populate_entry_trend, strategy.populate_exit_trend):
        x = fn(x, meta)
    buy, sell = x.enter_long.eq(1), x.exit_long.eq(1)
    return np.select([buy & ~sell, sell & ~buy],[1,-1],default=0)


def simulate(frame, signals, rules, cost, initial):
    hold = rules is None
    if not hold:
        thresholds = sorted(((int(m),v) for m,v in rules["roi"].items()), reverse=True)
    cash, qty, costs, wins, count = initial, 0., 0., 0, 0
    reasons = {}
    daily = []
    for i,(t,o,h,l,c) in enumerate(frame[["open","high","low","close"]].itertuples(name=None)):
        action = signals[i]
        reason = None
        price = o
        if not qty and action==1:
            first, entry, principal = i,o,cash
            qty = cash/(o*(1+cost))
            costs += qty*o*cost
            cash = 0.
        if qty and not hold:
            stop = entry*(1+rules["stop"])
            roi = next(v for m,v in thresholds if m<=(i-first)*5)
            target = principal*(1+roi)/(qty*(1-cost))
            if o<=stop:
                reason = "stop"
            elif action==-1 and (not rules["profitOnly"] or qty*o*(1-cost)>principal):
                reason = "signal"
            elif o>=target:
                reason = "roi"
            elif l<=stop:
                reason, price = "stop", stop
            elif h>=target:
                reason, price = "roi", target
        if qty and not reason and i==len(frame)-1:
            reason, price = "end", c
        if reason:
            cash = qty*price*(1-cost)
            costs += qty*price*cost
            wins += int(cash>principal)
            count += 1
            reasons[reason] = reasons.get(reason,0)+1
            qty = 0.
        if (t+STEP)%DAY==0:
            daily.append(cash+qty*c)
    return dict(curve=np.array(daily), costs=costs, wins=wins, count=count, reasons=reasons)


def strategies():
    from freqtrade.enums import RunMode
    from freqtrade.templates.sample_strategy import SampleStrategy
    raw = (PRIOR/"Strategy001.py").read_bytes()
    if version("freqtrade")!="2026.11" or hashlib.sha256(raw).hexdigest()!=DIGEST:
        raise ValueError("Unreviewed version")
    ns = {"__name__":"reviewed_strategy001"}
    exec(compile(raw,"Strategy001.py","exec"),ns)
    config = dict(dry_run=True,runmode=RunMode.BACKTEST,timeframe="5m")
    return dict(sample=SampleStrategy(config),community=ns["Strategy001"](config))


def run():
    path = ROOT.parent/"phase18"/"history.sqlite3"
    with closing(sqlite3.connect(path.resolve().as_uri()+"?mode=ro",uri=True)) as db:
        data = {s:candles(db,s) for s in NAMES}
    rows = []
    for key,strategy in {"hold":None,**strategies()}.items():
        base, stress, rules = [], [], None
        if strategy is not None:
            if strategy.timeframe!="5m" or strategy.trailing_stop or not strategy.use_exit_signal:
                raise ValueError("Unsupported strategy")
            rules = dict(roi=strategy.minimal_roi, stop=strategy.stoploss, profitOnly=strategy.exit_profit_only)
        for symbol,x in data.items():
            if strategy is None:
                signals = np.ones(len(x),dtype=int)
            else:
                raw = actions(strategy,x,symbol)
                n = len(x)//2
                if not np.array_equal(actions(strategy,x.iloc[:n],symbol),raw[:n]):
                    raise ValueError("Signal prefix changed")
                signals = np.r_[0,raw[:-1]]
            for rate, dest in ((COST,base),(1.5*COST,stress)):
                dest.append(simulate(x.loc[START:],signals[DAY//STEP:],rules,rate,CAPITAL/len(data)))
        sums = {k:sum(a[k] for a in base) for k in ("costs","wins","count")}
        reasons = {k:sum(a["reasons"].get(k,0) for a in base) for k in ("signal","stop","roi","end")}
        rows.append(dict(key=key, **measures(sum(a["curve"] for a in base)), **sums,
                         reasons=reasons,rules=rules,stress=sum(a["curve"][-1] for a in stress)/CAPITAL-1))
    return dict(start=START,end=END,rows=rows)


if __name__=="__main__":
    print(json.dumps(run(),allow_nan=False))
