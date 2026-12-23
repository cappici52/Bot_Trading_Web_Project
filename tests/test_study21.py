import pandas as pd
from server.study21 import score
from server.replay21 import COLUMNS
from server.horizons import DAY


def test_sparse_rejected_and_purged_across_thirds():
    t = pd.DataFrame([["X",0,DAY,.1,"time",.09,.08,-.01,.15,"trend"]],columns=COLUMNS)
    m = score(t,0,3*DAY)
    assert m["folds"]==[0,0,0] and "sample" in m["blocked"]
    assert "sample" in score(t.iloc[:0],0,3*DAY)["blocked"]
