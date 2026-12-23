import pandas as pd
import numpy as np
from server.budget23 import allocate,BUDGETS,tactical


def test_no_leverage_or_forced_fills():
    m = pd.Series(list(BUDGETS))
    c = pd.DataFrame(1/3,index=m.index,columns=list("abc"))
    w = allocate(m,c,c)
    np.testing.assert_allclose(w.sum(axis=1),[.95,.85,.5,.15,0,0])
    flat = tactical(c)
    assert flat.sum().sum()==0
    assert allocate(m,c,flat).sum(axis=1).iloc[0]==.8
