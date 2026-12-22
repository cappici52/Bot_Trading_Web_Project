"""Phase 19. Development trades only, isolated from all execution ledgers."""
from contextlib import closing
import sqlite3

import numpy as np
import pandas as pd

from .edge_history import ROOT as EDGE, LIMIT, verify_cutoff
from .edge_audit import diagnose
from .horizon_models import features
from .horizons import STYLES, SYMBOLS
from .meta_events import replay, take
from .runtime import execution_lock
from .strategy_forward import open_readonly

ROOT = EDGE.parent/"phase19"
ROLES = "ABCDE"


def development(db,role):
    start = db.execute("SELECT min(t) FROM bars WHERE role=?",(role,)).fetchone()[0]
    cut = start+(LIMIT-start)*3//4
    return {s:pd.read_sql_query("SELECT t,o AS open,h AS high,l AS low,c AS close,v AS volume "
            "FROM bars WHERE role=? AND symbol=? AND t<? ORDER BY t",db,
            params=(role,s,cut-STYLES[role].step+1),index_col="t") for s in SYMBOLS}


def opportunities(markets,role):
    style = STYLES[role]
    rows = []
    for s,b in markets.items():
        btc = markets[SYMBOLS[0]].reindex(b.index)
        segments = ((b.index.to_series().diff()!=style.step)|btc.close.isna()).cumsum()
        for _,bars in b.groupby(segments):
            if len(bars)<40*style.factor+style.bars+2:
                continue
            x = features(bars,btc.loc[bars.index],style)
            # Technical proposal independent of BTC direction. Close t, enter at next open.
            buy = (x.trend>0)&(x.ema>0)&x.rsi.between(.45,.75)&(x.r3>0)&(x.volume>=.8)
            ready = x.notna().all(axis=1)&(np.arange(len(x))>=40*style.factor)
            sell = (x.ema<0)&(x.r3<0)
            events = replay(bars,style,sell.to_numpy(),np.flatnonzero(ready&buy),np.full(len(x),style.stop/100))
            if events.empty:
                continue
            events["symbol"] = s
            samples = x.iloc[events["index"]].reset_index(drop=True)
            info = pd.DataFrame(diagnose(events,bars,style))
            for k in ["gross","mfe","mae","hour","drag"]:
                events[k] = info[k]
            events["cause"] = np.select([events.net>0,events.gross>0,events.mfe>events.drag],
                                         ["win","cost","giveback"],default="weak")
            rows.append(pd.concat([events,samples],axis=1))
    return pd.concat(rows,ignore_index=True).sort_values("at",kind="stable",ignore_index=True) if rows else pd.DataFrame()


def build(root=ROOT):
    verify_cutoff()
    root.mkdir(parents=True,exist_ok=True)
    with execution_lock(root/"build"),closing(open_readonly(EDGE/"history.sqlite3")) as db:
        path = root/"development.sqlite3"
        if path.exists():
            raise ValueError("Development already built")
        tmp = root/"building.sqlite3"
        with closing(sqlite3.connect(tmp)) as out:
            for role in ROLES:
                events = opportunities(development(db,role),role)
                if events.empty:
                    raise ValueError("No development history")
                events["baseline"] = events.index.isin(take(events).index)
                events.to_sql(role,out,if_exists="replace",index=False)
                print(role,len(events),int(events.baseline.sum()),flush=True)
        tmp.replace(path)


if __name__=="__main__":
    build()
