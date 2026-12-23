import numpy as np
import pandas as pd
from server.pool24 import predict, FIELDS


def test_train_only():
    x = pd.DataFrame(np.arange(120).reshape(-1,6),columns=FIELDS)
    x["target"] = np.arange(20)-10
    p = predict(x,x.iloc[:1])
    assert 0 < p[0] < .5
    assert np.allclose(p,predict(x,pd.concat([x,x*1e8]))[:1])
