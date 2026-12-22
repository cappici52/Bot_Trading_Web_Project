"""Reproducible event tables for research. No ledger or live quote writes."""
import json
import sqlite3
from contextlib import closing

import numpy as np
import pandas as pd

from .horizons import STYLES, SYMBOLS
from .meta_events import replay
from .meta_features import prepared
from .meta_history import load, ROOT
from .runtime import execution_lock

POLICIES = ("fixed","atr","zones","scale")


def table(market,btc,role,symbol):
    style = STYLES[role]
    bars = market[role]
    x,buy,sell = prepared(market,btc,role)
    ids = np.flatnonzero(buy)
    fixed = style.stop/100
    adaptive = np.clip(2*x.atr.to_numpy(),fixed*.5,fixed*1.75)
    levels = np.column_stack([bars.low.rolling(20).min(),bars.high.rolling(20).max()])
    events = replay(bars,style,sell,ids,np.full(len(x),fixed))
    for policy in POLICIES[1:]:
        result = replay(bars,style,sell,ids,adaptive,policy,levels)
        if not result["index"].equals(events["index"]):
            raise ValueError("Unmatched setups")
        for col in ("exit","size","net","stress","reason"):
            events[f"{policy}_{col}"] = result[col]
    sample = x.iloc[events["index"].astype(int)].reset_index(drop=True)
    events["symbol"] = symbol
    return pd.concat([events,sample],axis=1),list(x.columns)


def build(root=ROOT):
    manifest = (root/"manifest.json").read_text()
    with execution_lock(root/"dataset"):
        tmp = root/"events.partial.sqlite3"
        with closing(sqlite3.connect(tmp)) as db:
            btc = load(SYMBOLS[0],root)
            for symbol in SYMBOLS:
                market = btc if symbol==SYMBOLS[0] else load(symbol,root)
                for role in "EDCBA":
                    events,cols = table(market,btc,role,symbol)
                    events.to_sql(role+symbol,db,index=False,if_exists="replace")
                    print(symbol,role,len(events),flush=True)
            with db:
                db.execute("CREATE TABLE IF NOT EXISTS config(id INTEGER PRIMARY KEY,manifest TEXT,columns TEXT)")
                db.execute("INSERT OR REPLACE INTO config VALUES(1,?,?)",(manifest,json.dumps(cols)))
        tmp.replace(root/"events.sqlite3")


if __name__=="__main__":
    build()
