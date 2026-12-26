import numpy as np
import pandas as pd
from .history29 import DAY,WEEK

CANDIDATES = ("vote","confirmed","dynamic","staged")


def move(previous,target):
    if target==0:
        return 0.
    return float(np.clip(target,previous-.25,previous+.25))


def policy(close,dates,previous=0.,confirmed=False):
    if not len(dates) or not (np.diff(close.index)==DAY).all() or not (np.diff(dates)==WEEK).all():
        raise ValueError("Discontinuous input")
    observed = dates-2*DAY
    slow = close.rolling(200).mean()
    votes = sum((close>close.rolling(n).mean()).astype(int) for n in (50,100,200))
    majority = votes>=2
    vol = close.pct_change(fill_method=None).rolling(20).std()
    crash = (vol>.07)|(close.pct_change(7,fill_method=None)<=-.15)
    regime = np.select([close>1.05*slow,close<.95*slow],["up","down"],default="range")
    tier = np.select([crash,(votes==3)&(regime=="up"),majority,votes==1],[0.,1.,.75,.4],default=.15)
    dynamic = np.where(vol>.04,np.minimum(tier,.4),tier)
    if slow.reindex(observed-7*DAY).isna().any():
        raise ValueError("Insufficient history")
    data = pd.DataFrame(dict(trend=close>slow,vote=majority,dynamic=dynamic,
                             crash=crash,regime=regime,votes=votes,vol=vol),index=close.index).loc[observed].copy()
    data.index = dates
    last = majority.loc[observed-WEEK].to_numpy()
    confirm,staged = [],[]
    for r,prior in zip(data.itertuples(),last):
        confirmed = bool(r.vote and (confirmed or prior))
        previous = move(previous,r.dynamic)
        confirm.append(confirmed)
        staged.append(previous)
    data["confirmed"] = confirm
    data["staged"] = staged
    return data
