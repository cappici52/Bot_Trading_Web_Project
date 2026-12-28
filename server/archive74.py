"""Frozen market policy and additional, pre-cutoff quarterly checks."""
import json
import pandas as pd
from . import archive73
from .phase73 import PLAN as PRIOR
from .runtime import execution_lock
from .meta_history import atomic

ROOT = archive73.ROOT.parent/"phase74"
WINDOWS = {"q322":["2022-07-01","2022-10-01"],"q123":["2023-01-01","2023-04-01"]}
POLICY = {"strong":[.25,"hold"], "up":[.25,"stop5"], "range":[.125,"stop5"],
          "down":[0,"skip"], "volatile":[0,"skip"], "missing":[0,"skip"]}
PLAN = dict(version=1,prior=PRIOR,extra=WINDOWS,policy=POLICY,
            regime="BTC 24 closed hourly simple returns before decision. Sample SD >=1% first, "
                   "then 24h >=3% strong, >=1% up, <=-1% down, else range. Freeze until exit.",
            controls="Phase73 hold and SL5 plus SL5 with identical timing and weights",
            gates="dev and test independently: coverage >=99%, no missing BTC regime, >=50 trades, "
                  ">=20 dates, positive halves and stress, DD<=30%, positive stressed bounds "
                  "vs cash and three controls using Phase73 14d paired bootstrap .05/28. "
                  "Two extra quarters reported separately. No tuning.")


def register():
    archive73.verify_cutoff()
    ROOT.mkdir(exist_ok=True,parents=True)
    with execution_lock(ROOT/"protocol"):
        path = ROOT/"protocol.json"
        if not path.exists():
            atomic(path,PLAN)
        if json.loads(path.read_text(encoding="utf8"))!=PLAN:
            raise ValueError("Protocol changed")


def months(key):
    return pd.date_range(*WINDOWS[key],freq="MS",inclusive="left",tz="UTC")


def load(key,symbol):
    if symbol not in archive73.SYMBOLS:
        raise ValueError("Outside study")
    return pd.concat([archive73.checked(archive73.location(symbol,m),m) for m in months(key)],
                     verify_integrity=True)


if __name__=="__main__":
    register()
    archive73.download([m for k in WINDOWS for m in months(k)])
