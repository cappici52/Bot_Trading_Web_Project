import pandas as pd
from .scenarios20 import after,SCENARIOS


def sleeve(bars,trades,fraction=1.):
    # Equity is net liquidation value. Each trade pays both sides exactly once.
    paths = pd.DataFrame(1.,index=bars.index,columns=["net","stress","gross"])
    paths["exposure"] = 0.
    previous = 0
    wealth = pd.Series(1.,index=["net","stress","gross"])
    for r in trades.sort_values("at").to_dict("records"):
        a,z = bars.index.get_loc(r["at"]),bars.index.get_loc(r["exit"])
        if a<previous or z<a:
            raise ValueError("Overlapping positions")
        paths.iloc[previous:a,:3] = wealth.to_numpy()
        if z>a:
            gross = bars.close.iloc[a:z]/bars.open.iloc[a]-1
            for i,(k,scenario) in enumerate(zip(wealth.index,("base","stress","gross"))):
                paths.iloc[a:z,i] = wealth[k]*(1+fraction*after(gross.to_numpy(),*SCENARIOS[scenario]))
            paths.iloc[a:z,3] = fraction
        wealth *= 1+fraction*pd.Series({k:r[k] for k in wealth.index})
        paths.iloc[z,:3] = wealth.to_numpy()
        previous = z+1
    paths.iloc[previous:,:3] = wealth.to_numpy()
    return paths


def portfolio(detail,trades,fraction=1.):
    return sum(sleeve(b,trades[trades.symbol==s],fraction) for s,b in detail.items())/len(detail)


def mix(core,satellite):
    if not core.index.equals(satellite.index):
        raise ValueError("Mismatched markets")
    p = .5*core+.3*satellite
    p[["net","stress","gross"]] += .2
    return p
