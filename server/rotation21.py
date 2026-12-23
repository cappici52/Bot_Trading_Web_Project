import pandas as pd


def rotate(tables):
    scores = pd.concat({s:x.r24 for s,x in tables.items()},axis=1)
    best = scores.max(axis=1)
    eligible = scores.eq(best,axis=0)
    clear = scores.notna().all(axis=1)&best.gt(0)&eligible.sum(axis=1).eq(1)
    for s,x in tables.items():
        leader = (clear&eligible[s]).reindex(x.index,fill_value=False)&x.market.eq(True)
        x["rotate"] = leader&~leader.shift(fill_value=False)
        x["leave"] = ~leader
