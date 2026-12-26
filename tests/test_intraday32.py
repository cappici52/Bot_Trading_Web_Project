import pandas as pd
import pytest
from server.intraday32 import (FIRST,START,LIMIT,STEP,DAY,COLUMNS,closed,validate,profile)


def test_bangkok_boundaries():
    x = pd.DataFrame(1.,index=pd.RangeIndex(START,LIMIT,STEP),columns=COLUMNS)
    y = validate(x)
    assert len(y)==364*288
    for m in (5,15,60,240,1440):
        assert closed(y,m).index[0]==FIRST+m*60000
    assert closed(y.iloc[:2],15).empty
    assert profile(y.iloc[:287]).empty
    assert profile(y.iloc[:288]).to_dict()=={FIRST+DAY:1.}
    with pytest.raises(ValueError):
        validate(x.drop(FIRST))
    x.loc[FIRST,"volume"]=0
    with pytest.raises(ValueError):
        validate(x)
