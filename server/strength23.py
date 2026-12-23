def strength(c):
    changes = c.pct_change(168,fill_method=None)
    # Ranks 3, 2, 1. Average tied ranks and require the full cross section.
    rank = changes.rank(axis=1,method="average")
    weights = rank.div(rank.sum(axis=1),axis=0)
    weights.loc[changes.isna().any(axis=1)] = 0.
    return weights
