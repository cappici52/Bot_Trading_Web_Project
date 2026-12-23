import pandas as pd
from server.history25 import aggregate,STEP,MONTHS,END


def test_aggregate():
    x = pd.DataFrame({k:range(8) for k in ("open","high","low","close","volume","buy")},index=pd.RangeIndex(0,STEP*8,STEP))
    y = aggregate(x.drop(index=STEP),4)
    assert y.index.tolist()==[4*STEP]
    assert y.iloc[0].tolist()==[4,7,4,7,22,22]
    assert int((MONTHS[-1]+pd.DateOffset(months=1)).timestamp()*1000)==END
