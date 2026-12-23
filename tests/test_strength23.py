import pandas as pd
import numpy as np
from server.strength23 import strength


def test_ties_and_missing_rank():
    c = pd.DataFrame(100.,index=range(170),columns=list("ABC"))
    c.loc[168,"C"]=120
    c.loc[169,"B"]=np.nan
    v = strength(c)
    np.testing.assert_allclose(v.iloc[168],[.25,.25,.5])
    assert not v.iloc[169].any() and not v.iloc[167].any()
