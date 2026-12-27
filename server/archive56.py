"""Frozen weekly comparison, no trading access."""
import hashlib
import json
import httpx
import pandas as pd
from .archive55 import ROOT as PRIOR, DEV, TEST as PREVIOUS, parse, DAY, get, atomic, verify_cutoff, execution_lock, daily

ROOT = PRIOR.parent/"phase56"
BTC = "BTCUSDT"
TEST = tuple(s+"USDT" for s in "OGN RLC KNC BNT RSR ASTR LPT CHR".split())
RULES = ("trend","breakout","revert","relative","volatility","multi")
DATES = ("2021-04-01","2024-01-01","2025-08-01")
START,SPLIT,END = [int(pd.Timestamp(x,tz="UTC").timestamp()*1000) for x in DATES]
DESIGN = dict(version=1,dev=DEV,test=TEST,dates=DATES,rules=RULES,normal=.0015,stress=.00225,
              signals=["close>SMA20>SMA60","close>previous 20 highs",
                       "close<SMA20-2 population SD","positive 28d return above BTC",
                       "close>prior close+1.5 prior ATR14","close>SMA20 and weekly close>SMA10 weeks"],
              schedule="Sunday close, Tuesday open to Tuesday open, equal slots, cash if skipped",
              gates="Both panels: coverage >=90%, >=50 entries, positive both halves and stress, "
                    "beat weekly unfiltered at both costs, DD <=30%, positive 4-week block lower bounds "
                    "against cash and unfiltered at .05/24")
RAW = json.dumps(DESIGN,sort_keys=True)
ID = hashlib.sha256(RAW.encode()).hexdigest()


def register():
    verify_cutoff()
    if set(TEST)&set(DEV+PREVIOUS) or len(set(TEST))!=8:
        raise ValueError("Invalid test panel")
    ROOT.mkdir(exist_ok=True,parents=True)
    path = ROOT/"protocol.json"
    if not path.exists():
        with path.open("x",encoding="utf8") as out:
            out.write(RAW)
    if path.read_text(encoding="utf8")!=RAW:
        raise ValueError("Protocol changed")


def download():
    register()
    first = SPLIT-90*DAY
    with execution_lock(ROOT/"download"), httpx.Client(timeout=30) as client:
        for s in (BTC,*TEST):
            path = ROOT/(s+".json")
            if path.exists():
                continue
            raw = get(client,"klines",symbol=s,interval="1d",startTime=first,endTime=END-1,limit=1000)
            rows = [parse(r,first,END) for r in raw if float(r[7])>0]
            if not rows:
                raise ValueError("Unavailable "+s)
            atomic(path,rows)
            print(s,len(rows),flush=True)


def history(s,held):
    if not held and s in DEV:
        return daily(s)
    if not held or s not in (BTC,*TEST):
        raise ValueError("Outside protocol")
    return pd.DataFrame(json.loads((ROOT/(s+".json")).read_text()),
                        columns="t open high low close volume buy".split()).set_index("t")


if __name__=="__main__":
    download()
