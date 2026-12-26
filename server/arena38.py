"""Common hourly simulation. No broker or live order interface."""
import json
import time
import numpy as np
import pandas as pd

from .contract38 import HOUR, ROOT, TEST, END, SYMBOLS, load
from .diagnostics38 import describe
from .horizon_models import features
from .horizon_scan import signal
from .horizons import STYLES
from .meta_history import atomic
from .runtime import execution_lock

REPORT = ROOT/"arena.json"
CAPITAL = 10000.
TEAMS = "ABCDEF"


def paper(part):
    # Same closed-bar features and decision routine as the Phase 16 hourly scanner.
    start = part.index[0]
    times = part.index+HOUR
    f = features(part, part, STYLES["D"])
    higher = {}
    for key in "EF":
        step = STYLES[key].step
        last = part.close.loc[times % step == 0]
        last = last.loc[last.index+HOUR-step >= start]
        gap = last/last.ewm(span=20, adjust=False).mean()-1
        higher[key] = gap.reindex(part.index, method="ffill").to_numpy()
    result = np.zeros(len(f), dtype=int)
    for i, row in enumerate(f.itertuples()):
        if i < 200 or not np.isfinite(row).all():
            continue
        at = int(times[i])
        context = dict(D=dict(momentum=row.r3, rsi=row.rsi*100, **{k:getattr(row,k) for k in
                       ("trend","ema","volume","support","resistance","atr")}),
                       E=dict(ema=higher["E"][i]), F=dict(ema=higher["F"][i]))
        scan = {k:dict(end=at//STYLES[k].step*STYLES[k].step, rows={"asset":v})
                for k,v in context.items()}
        action = signal(scan, "D", "asset", at)["action"]
        result[i] = {"BUY":1,"SELL":-1,"HOLD":0}[action]
    return pd.Series(result, index=part.index)


def inputs(symbol):
    x = load(symbol)
    sig = pd.read_csv(ROOT/(symbol+"-signals.csv"), index_col="t")
    if not sig.index.equals(x.index) or list(sig) != list("BCD") or not sig.isin([-1,0,1]).all().all():
        raise ValueError("Invalid signal alignment")
    segments = (x.index.to_series().diff() != HOUR).cumsum()
    sig["A"] = pd.concat([paper(part) for _,part in x.groupby(segments)])
    sig["F"] = sig.A.mask((sig.A == -1) & (sig.A.shift() != -1), 0)
    sig["E"] = 1
    # At open t only information through the close of t-1 is available.
    actions = sig.groupby(segments).shift().fillna(0).astype(int)
    return x.loc[TEST:], actions.loc[TEST:]


def simulate(x, actions, team, cost=.0015):
    cash = CAPITAL/len(SYMBOLS)
    qty = 0.
    trades, marks = [], []
    hold = team == "E"
    previous = None
    for i, (t,o,h,l,c) in enumerate(x[["open","high","low","close"]].itertuples(name=None)):
        interrupted = previous is not None and t-previous != HOUR
        previous = t
        reason = None
        price = o
        if qty and not hold:
            if interrupted:
                reason = "gap"
            elif o <= stop:
                reason = "stop"
            elif o >= entry*1.04:
                reason = "target"
            elif actions[i] == -1:
                reason = "reversal" if team in "AF" else "signal"
            elif i-first >= (6 if team == "D" else 72):
                reason = "timeout"
        if not qty and actions[i] == 1 and not interrupted:
            entry, first, stop = o, i, o*.98
            qty = cash/(entry*(1+cost))
            initial = cash
            cash = 0.
            best = worst = 0.
        if qty and not reason and not hold:
            if l <= stop:
                reason, price = "stop", stop
            elif h >= entry*1.04:
                reason, price = "target", entry*1.04
            else:
                stop = max(stop, h*.98)
        if qty and not reason and i == len(x)-1:
            reason, price = "end", c
        if reason:
            cash = qty*price*(1-cost)
            trades.append(dict(reason=reason, i=i, first=first, net=cash-initial,
                               costs=qty*(price+entry)*cost, best=max(best, price/entry-1),
                               worst=min(worst, price/entry-1), price=price))
            qty = 0.
        elif qty:
            best = max(best, h/entry-1)
            worst = min(worst, l/entry-1)
        marks.append(cash+qty*c)
    return np.array(marks), trades


def metrics(curve, daily_mask, trades):
    daily = curve[daily_mask]
    changes = np.diff(np.r_[CAPITAL, daily])/np.r_[CAPITAL, daily[:-1]]
    equity = np.r_[CAPITAL, curve]
    return dict(net=curve[-1]-CAPITAL, count=len(trades),
                wins=sum(int(t["net"]>0) for t in trades),
                cost=sum(t["costs"] for t in trades),
                drawdown=float((1-equity/np.maximum.accumulate(equity)).max()),
                sharpe=float(changes.mean()/changes.std(ddof=1)*np.sqrt(365))
                if len(changes)>1 and changes.std()>1e-12 else None)


def evaluate(data):
    index = next(iter(data.values()))[0].index
    daily = (index+HOUR) % (24*HOUR) == 0
    rows = []
    for key in TEAMS:
        total = np.zeros(len(index))
        all_trades, assets = [], {}
        stress = 0.
        for s,(x,actions) in data.items():
            a = actions[key].to_numpy()
            curve, trades = simulate(x, a, key)
            stressed, _ = simulate(x, a, key, .00225)
            stress += stressed[-1]
            total += curve
            assets[s] = curve[-1]-CAPITAL/len(SYMBOLS)
            all_trades.extend(dict(t, symbol=s) for t in trades)
        stats = metrics(total, daily, all_trades)
        regimes = {}
        price = data["BTCUSDT"][0].close.to_numpy()[daily]
        period = np.r_[np.full(30,np.nan),price[30:]/price[:-30]-1]
        pnl = np.diff(np.r_[CAPITAL,total[daily]])
        lag = np.r_[np.nan,period[:-1]]
        for name,mask in (("up",lag>.05),("down",lag<-.05),("flat",abs(lag)<=.05)):
            regimes[name] = dict(days=int(mask.sum()), net=float(pnl[mask].sum()))
        rows.append(dict(key=key, **stats, stress=stress-CAPITAL, assets=assets,
                         regimes=regimes, diagnostics=describe(data, all_trades)))
    return sorted(rows, key=lambda x:-x["net"])


def run():
    with execution_lock(ROOT/"simulation"):
        if REPORT.exists():
            return json.loads(REPORT.read_text(encoding="utf8"))
        data = {s:inputs(s) for s in SYMBOLS}
        result = dict(rows=evaluate(data), start=TEST, end=END, at=time.time_ns()//1000000,
                      bars=len(data[SYMBOLS[0]][0]), version=1)
        atomic(REPORT, result)
        return result


if __name__ == "__main__":
    for item in run()["rows"]:
        print(item["key"], item["count"], item["wins"], round(item["net"],2))
