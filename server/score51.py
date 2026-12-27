"""Paired daily comparisons with fixed calendar blocks across instruments."""
import math
import numpy as np
from .archive51 import DESIGN, MODES, EXTRA
from .rules46 import PROTOCOL
from .rules48 import simulate
from .rules49 import mix, PRIMARY, CAPITAL
from .rules50 import simulate as dynamic

TAIL = DESIGN["family"]/(len(MODES)*len(EXTRA)*2)


def paths(rows):
    results = {k:simulate(rows,k) for k in ("passive","trend7","trend14","trailing")}
    stats,values = mix(results["passive"],results["trend14"],PRIMARY)
    nav = np.array([CAPITAL,*values],dtype=float)
    prior = np.maximum.accumulate(np.where(np.isfinite(nav),np.arange(len(nav)),0))
    results["mix"] = (stats,nav[1:]/nav[prior[:-1]]-1)
    series,stats = dynamic(rows,PROTOCOL["cost"])
    stats["stress"] = dynamic(rows,PROTOCOL["stress"])[1]["net"]
    curve = np.r_[CAPITAL,[x["nav"] for x in series if x]]
    stats["dd"] = float((curve/np.maximum.accumulate(curve)-1).min())
    results["dynamic"] = (stats,np.array([x["daily"] if x else np.nan for x in series]))
    return results


def lower(delta):
    # Missing observations stay on the calendar with zero weight, including in the last partial block.
    width = DESIGN["block"]
    n = len(delta)
    valid = np.isfinite(delta)
    if valid.sum()<2*width:
        return None
    starts = np.random.default_rng(51).integers(n,size=(DESIGN["draws"],math.ceil(n/width)))
    ends = starts+np.minimum(width,n-np.arange(starts.shape[1])*width)
    def sums(x):
        prefix = np.r_[0.,np.cumsum(np.tile(x,2))]
        return (prefix[ends]-prefix[starts]).sum(axis=1)
    counts = sums(valid)
    if not counts.all():
        return None
    return float(np.quantile(sums(np.where(valid,delta,0.))/counts,TAIL))


def failures(stats,ref,coverage,extra,bounds):
    result = []
    if coverage<DESIGN["coverage"]:
        result.append("coverage")
    if stats["net"]<=max(0,ref["net"]):
        result.append("net")
    if stats["stress"]<=max(0,ref["stress"]):
        result.append("stress")
    if stats["dd"]<max(-DESIGN["maxDD"],ref["dd"]):
        result.append("dd")
    if extra:
        for key in ("own","btc"):
            if bounds[key] is None or not bounds[key]>0:
                result.append(key)
    return result


def evaluate(symbol,rows,btc,extra):
    paired = [(x,b) if x is not None and b is not None else (None,None)
              for x,b in zip(rows,btc,strict=True)]
    local,market = map(list,zip(*paired))
    n = sum(x is not None for x in local)
    if not n:
        raise ValueError("No matched observations")
    sims = paths(local)
    ref,own = sims["passive"]
    btc_stats,btc_daily = simulate(market,"passive")
    states = np.array([x["market"] if x else "" for x in local])
    outcomes = {}
    for key in MODES:
        stats,daily = sims[key]
        if not (np.array_equal(np.isnan(daily),np.isnan(own)) and
                np.array_equal(np.isnan(daily),np.isnan(btc_daily)) and
                np.isclose(np.nanprod(1+daily)-1,stats["net"])):
            raise ValueError("Inconsistent path")
        bounds = dict(own=lower(daily-own),btc=lower(daily-btc_daily)) if extra else {}
        regimes = {}
        for state in ("bull","flat","bear"):
            mask = states==state
            regimes[state] = dict(n=int(mask.sum()),**{k:float(v[mask].mean()) if mask.any() else None
                for k,v in (("mean",daily),("own",own),("btc",btc_daily))})
        outcomes[key] = dict(net=stats["net"],dd=stats["dd"],stress=stats["stress"],
                             bounds=bounds,regimes=regimes,
                             failures=failures(stats,ref,n/len(rows),extra,bounds))
    return dict(symbol=symbol,extra=extra,n=n,total=len(rows),own=ref,btc=btc_stats,methods=outcomes)
