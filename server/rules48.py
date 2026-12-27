"""Fixed BTC exit comparison. Hourly stops use only previously closed bars."""
import math
import numpy as np

from .rules46 import PROTOCOL

TRENDS = (7,14,28)
MODES = ("passive","trend7","trend14","trend28","trailing","atr")
TRAIL = .08
MULTIPLE = 3
PERIOD = 14


def level(mode, peak, atr):
    return peak*(1-TRAIL) if mode=="trailing" else peak-MULTIPLE*atr


def walk(mode, peak, stop, hours):
    for opening, high, low, atr in hours:
        # Test the old stop first. The current high and ATR affect only later bars.
        if low <= stop:
            return min(opening,stop), peak, stop
        peak = max(peak,high)
        stop = max(stop,level(mode,peak,atr))
    return None, peak, stop


def simulate(rows, mode):
    if mode not in MODES:
        raise ValueError(mode)
    fee, extra = PROTOCOL["cost"], PROTOCOL["stress"]
    value = stressed = high = 1.
    costs = drawdown = units = 0.
    trades = wins = stops = 0
    daily = []
    for i,row in enumerate(rows):
        if row is None:
            daily.append(np.nan)
            continue
        previous = value
        if units and mode.startswith("trend") and not row[mode]:
            costs += fee*units*row["open"]
            wins += int(value>basis)
            units = 0.
        elif not units and (mode=="passive" or row["combined"]):
            trades += 1
            basis = value
            peak = row["open"]
            units = value/(peak*(1+fee))
            stress_units = stressed/(peak*(1+extra))
            costs += fee*units*peak
            if mode in ("trailing","atr"):
                stop = level(mode,peak,row["atr"])
        if units:
            fill = None
            if mode in ("trailing","atr"):
                fill, peak, stop = walk(mode,peak,stop,row["hours"])
                stops += int(fill is not None)
            price = row["end"] if fill is None else fill
            value = units*price*(1-fee)
            stressed = stress_units*price*(1-extra)
            if fill is not None or i+1==len(rows) or rows[i+1] is None:
                costs += fee*units*price
                wins += int(value>basis)
                units = 0.
        high = max(high,value)
        drawdown = min(drawdown,value/high-1)
        daily.append(value/previous-1)
    return dict(trades=trades,stops=stops,costs=costs,win=wins/trades if trades else None,
                net=value-1,stress=stressed-1,dd=drawdown),np.array(daily)


def compare(rows):
    n = sum(r is not None for r in rows)
    if not n:
        raise ValueError("No complete dates")
    stats, daily = {}, {}
    for mode in MODES:
        stats[mode],daily[mode] = simulate(rows,mode)
    base = daily["passive"]
    # Capture is the ratio of summed daily returns on the same BTC up/down days.
    for mode,s in stats.items():
        for key,mask in (("up",base>0),("down",base<0)):
            s[key] = float(daily[mode][mask].sum()/base[mask].sum()) if mask.any() else None
    intervals = {}
    if n>=50:
        starts = np.random.default_rng(48).integers(len(rows),size=(5000,math.ceil(len(rows)/7)))
        idx = ((starts[:,:,None]+np.arange(7))%len(rows)).reshape(len(starts),-1)[:,:len(rows)]
        for mode in MODES[1:]:
            delta = (daily[mode]-base)[idx]
            means = np.nanmean(delta[np.isfinite(delta).any(axis=1)],axis=1)
            intervals[mode] = np.quantile(means,[.025,.975]).tolist()
    return dict(n=n,total=len(rows),stats=stats,intervals=intervals)
