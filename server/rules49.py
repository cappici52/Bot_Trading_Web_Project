"""Initial BTC allocations. Both sleeves compound independently without transfers."""
import numpy as np

from .rules48 import simulate

WEIGHTS = (100,90,70,50,30,0)
PRIMARY = 70
CAPITAL = 10000


def curve(daily):
    values = np.asarray(daily,dtype=float)
    if np.isinf(values).any() or (values<=-1).any():
        raise ValueError("Invalid daily return")
    # Keep gaps on the calendar, with the account in cash between matched segments.
    return np.r_[1.,np.cumprod(1+np.nan_to_num(values,nan=0.))]


def mix(core, satellite, weight, cash=False):
    base, daily = core
    other, active = satellite
    if (weight not in WEIGHTS or daily.shape!=active.shape or
            not np.array_equal(np.isnan(daily),np.isnan(active))):
        raise ValueError("Unmatched sleeves")
    valid = ~np.isnan(daily)
    if not valid.any():
        raise ValueError("No matched days")
    share = weight/100
    held = share*curve(daily)
    nav = held+(1-share)*(1 if cash else curve(active))
    net = float(nav[-1]-1)
    def blended(key):
        return share*base[key]+(1-share)*(0 if cash else other[key])
    if not np.isclose(net,blended("net"),rtol=1e-10,atol=1e-10):
        raise ValueError("Inconsistent compound return")
    returns = nav[1:]/nav[:-1]-1
    def capture(mask):
        return float(returns[mask].sum()/daily[mask].sum()) if mask.any() else None
    windows = np.array([])
    if len(valid)>=30:
        complete = np.convolve(valid.astype(int),np.ones(30,dtype=int),"valid")==30
        windows = (nav[30:]/nav[:-30]-1)[complete]
    result = dict(weight=weight,cash=cash,net=net,stress=blended("stress"),
                  costs=blended("costs")*CAPITAL,ending=float(held[-1]/nav[-1]),
                  dd=float((nav/np.maximum.accumulate(nav)-1).min()),
                  worst=float(windows.min()) if windows.size else None,
                  up=capture(daily>0),down=capture(daily<0))
    return result, [float(v*CAPITAL) if ok else None for ok,v in zip(valid,nav[1:])]


def compare(rows):
    core = simulate(rows,"passive")
    active = simulate(rows,"trend14")
    stats, paths = {}, {}
    for w in WEIGHTS:
        stats[str(w)],paths[str(w)] = mix(core,active,w)
    stats["cash"],paths["cash"] = mix(core,active,PRIMARY,True)
    for key,ref in [("100",core),("0",active)]:
        if not np.isclose(stats[key]["dd"],ref[0]["dd"],atol=1e-10):
            raise ValueError("Drawdown mismatch")
    return dict(n=sum(r is not None for r in rows),total=len(rows),stats=stats,paths=paths)
