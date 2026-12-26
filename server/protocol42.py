"""Predeclared before opening Phase 42 data. No automatic parameter search."""
import hashlib
import json
import pandas as pd
from .selection41 import ROOT as PREVIOUS, BTC, DAY, DEV

ROOT = PREVIOUS.parent/"phase42"
REPORT = ROOT/"validation.json"
KNOWN = tuple(s+"USDT" for s in "ETH SOL BNB XRP ADA DOT LTC BCH DOGE LINK".split())
NEW = tuple(s+"USDT" for s in "AR GALA SAND INJ STX IMX AXS ENS ROSE CKB".split())
RULES = {"W2":("weekly",2,"buffer"),"M3":("monthly",3,"buffer"),
         "M5":("monthly",5,"buffer"),"M2":("monthly",2,"trend")}
WINDOWS = {"assets":("2022-08-01","2024-06-01",NEW),
           "time":("2024-07-01","2025-07-01",KNOWN),
           "both":("2024-07-01","2025-07-01",NEW)}
DESIGN = dict(version=1, rules=RULES, windows=WINDOWS, initial=10000, cost=.0015,
              stress=.00225, maxDD=.30, reserve=.5, draws=10000, block=4,
              gates="all windows: positive and beat BTC and basket both costs, "
                    "positive ex-best, DD <=30%, positive paired lower bounds vs both",
              candidates="full and half capital", comparisons=48)
FINGERPRINT = hashlib.sha256(json.dumps(DESIGN,sort_keys=True).encode()).hexdigest()


def utc(date):
    return int(pd.Timestamp(date,tz="UTC").timestamp()*1000)


def calendar(panel):
    start,end,names = WINDOWS[panel]
    return pd.RangeIndex(utc(start),utc(end)+DAY,DAY), (BTC,*names)


def register():
    if set(NEW).intersection(DEV) or not set(KNOWN).issubset(DEV):
        raise ValueError("Incorrect cohorts")
    ROOT.mkdir(parents=True,exist_ok=True)
    path = ROOT/"protocol.json"
    raw = json.dumps(DESIGN,sort_keys=True)
    if not path.exists():
        with path.open("x",encoding="utf8") as f:
            f.write(raw)
    if path.read_text(encoding="utf8")!=raw:
        raise ValueError("Changed research design")
