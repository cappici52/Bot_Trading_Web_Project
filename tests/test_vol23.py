import numpy as np
import pandas as pd
from server.vol23 import limit,TARGET


def test_target_only_reduces_and_is_causal():
    c = pd.DataFrame({"a":[100.,105.]*100})
    w = c*0+.8
    v,sigma,f = limit(c,w)
    assert f.iloc[0]==0 and f.max()<1 and np.isclose(f.iloc[-1]*sigma.iloc[-1],TARGET)
    c.iloc[-1]=1
    pd.testing.assert_frame_equal(limit(c,w)[0].iloc[:-1],v.iloc[:-1])
