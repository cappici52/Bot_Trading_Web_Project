import pandas as pd
from server.models25 import split


def test_boundary():
    d = pd.DataFrame(dict(s=["BTCUSDT","BTCUSDT","SOLUSDT","XRPUSDT","BTCUSDT"],
                          entry=[1,2,1,5,8],end=[4,5,4,8,11]))
    train,test = split(d,5,10)
    assert list(train.index)==[0] and list(test.index)==[3]
