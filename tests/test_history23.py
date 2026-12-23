import pandas as pd
import pytest
from server.history23 import SYMBOLS,HOUR,align


def test_drop_missing_hour_and_exclude_future():
    m = {s:pd.DataFrame(dict(open=1.,close=1.),index=pd.RangeIndex(4)*HOUR) for s in SYMBOLS}
    m[SYMBOLS[0]]=m[SYMBOLS[0]].drop(HOUR)
    assert list(align(m,0,3*HOUR)[0].index)==[0,2*HOUR]
    with pytest.raises(ValueError):
        align(m,0,2*HOUR)
