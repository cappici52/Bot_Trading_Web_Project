"""Sunday-only inputs and separate net outcome labels for Phase 57 entries."""
import hashlib
import json
import numpy as np
from .archive57 import BTC, DAY, WINDOWS, ID as PRIOR_ID, ROOT as PRIOR, history, verify_cutoff
from .signals56 import schedule, signals, outcomes

ROOT = PRIOR.parent / "phase58"
FEATURES = ("day", "week", "btcWeek", "volatility", "location", "falling")
PLAN = dict(version=1, source=PRIOR_ID, features=FEATURES,
            filters=["all", "skip three strictly declining closes", "close above daily midpoint"],
            label="Tuesday open to next Tuesday open, positive after 15 bp per side",
            concentration="top 1 and 3 positive contributions by asset and week, keep omitted slots cash",
            purpose="exploration only, all periods previously examined")
RAW = json.dumps(PLAN, sort_keys=True)
ID = hashlib.sha256(RAW.encode()).hexdigest()


def register():
    verify_cutoff()
    ROOT.mkdir(parents=True, exist_ok=True)
    path = ROOT/"protocol.json"
    if not path.exists():
        with path.open("x", encoding="utf8") as f:
            f.write(RAW)
    if path.read_text(encoding="utf8") != RAW:
        raise ValueError("Protocol changed")


def features(frame, btc, entry):
    days = entry + DAY*np.arange(-16, -1)
    x = frame.loc[days]
    close = x.close.to_numpy(float)
    ref = btc.loc[days, "close"].to_numpy(float)
    low, high = float(x.low.iloc[-1]), float(x.high.iloc[-1])
    position = (close[-1]-low)/(high-low) if high > low else .5
    values = (close[-1]/close[-2]-1, close[-1]/close[-8]-1, ref[-1]/ref[-8]-1,
              np.std(close[1:]/close[:-1]-1), position, int((np.diff(close[-4:]) < 0).all()))
    if not np.isfinite(values).all() or not 0 <= position <= 1:
        raise ValueError("Invalid input")
    return dict(zip(FEATURES, values, strict=True))


def samples(key):
    assets, start, end = WINDOWS[key]
    times = schedule(start, end)
    btc = history(key, BTC)
    rows = []
    for symbol in assets:
        frame = history(key, symbol)
        mask = signals(frame, btc, times)["revert"]
        valid, returns = outcomes(frame, times)
        for i in np.flatnonzero(mask & valid):
            t = int(times[i])
            net = float(returns["normal"][i])
            rows.append(dict(period=key, symbol=symbol, observed=t-DAY, entry=t, exit=t+7*DAY,
                             x=features(frame, btc, t),
                             y=dict(win=int(net > 0), net=net, stress=float(returns["stress"][i]))))
    return sorted(rows, key=lambda r: (r["entry"], r["symbol"]))


def dataset(groups):
    previous = None
    for key in WINDOWS:
        rows = groups[key]
        if not rows or (previous is not None and previous+7*DAY > min(r["observed"] for r in rows)):
            raise ValueError("Empty period or insufficient embargo")
        previous = max(r["exit"] for r in rows)
    return dict(id=ID, plan=PLAN, periods=groups)
