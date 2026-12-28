"""Predeclared timeframe filters and two supplemental public archive windows."""
import json
import pandas as pd
from . import archive73, archive74
from .runtime import execution_lock
from .meta_history import atomic

ROOT = archive74.ROOT.parent/"phase75"
WINDOWS = {"q422":["2022-10-01","2023-01-01"],"q323":["2023-07-01","2023-10-01"]}
PLAN = dict(version=1,prior=archive74.PLAN,extra=WINDOWS,
            calendar="UTC Monday weeks and UTC days, complete BTC closes only",
            macro="skip if BTC last weekly close below SMA4 AND last daily close below SMA20",
            pullback="asset 1h signal close 0.5% to 5% below highest high of last six completed UTC 4h candles",
            hour="Phase74 fixed slots, regime, sizing, exits and costs",
            confirmation="last closed 15m candle has positive range and closes at or above midpoint",
            comparison="original, add macro, add pullback, add confirmation; no reselection; "
                       "skip incomplete data. Earlier rejections take priority.",
            gates="full policy in both primary periods: coverage >=99%, no missing signals, "
                  ">=50 trades and >=20 dates, positive halves and stress, DD<=30%, "
                  "positive stressed paired lower bounds vs cash and Phase74 at .05/28. "
                  "Six quarters diagnostic only.")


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
