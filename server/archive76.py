"""Register the one additional historical comparison before fetching prices."""
import json
import pandas as pd

from . import archive73, archive74, archive75
from .runtime import execution_lock
from .meta_history import atomic

ROOT = archive75.ROOT.parent/"phase76"
MONTHS = pd.date_range("2020-12-01","2022-03-01",freq="MS",tz="UTC")
PLAN = dict(version=1, prior=archive74.PLAN, macro=archive75.PLAN["macro"],
            assets=list(archive73.SYMBOLS), warmup="2020-12-01", start="2021-01-05", end="2022-04-01",
            design="One continuous UTC replay, exclusive end. Phase 75 original vs macro only. "
                   "Use complete BTC daily candles for trend. No resizing or reselection. "
                   "New window for this filter, not globally unseen. No forward activation.",
            gates="Macro >=50 trades on >=20 dates, both halves and stressed return positive, "
                  "DD <=30%, >=99% coverage per asset and no missing decisions. "
                  "Positive stressed lower bounds vs cash AND original, paired circular "
                  "14-day blocks, 20000 draws seed 73, tail .05/28.")


def register():
    archive73.verify_cutoff()
    ROOT.mkdir(exist_ok=True,parents=True)
    with execution_lock(ROOT/"protocol"):
        path = ROOT/"protocol.json"
        if not path.exists():
            atomic(path,PLAN)
        if json.loads(path.read_text(encoding="utf8")) != PLAN:
            raise ValueError("Protocol changed")


def load(symbol):
    if symbol not in archive73.SYMBOLS:
        raise ValueError("Outside study")
    return pd.concat([archive73.checked(archive73.location(symbol,m),m) for m in MONTHS],
                     verify_integrity=True)


if __name__ == "__main__":
    register()
    archive73.download(MONTHS)
