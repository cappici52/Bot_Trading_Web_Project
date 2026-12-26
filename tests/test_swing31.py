import pandas as pd
import pytest
from server.swing31 import COLUMNS,DATES,validate,liquid


def test_bad_bars():
    x = pd.DataFrame(1.,index=DATES,columns=COLUMNS)
    validate(x)
    with pytest.raises(ValueError):
        validate(x.iloc[1:])
    x.iloc[-1,1] = .5
    with pytest.raises(ValueError):
        validate(x)


def test_trailing_turnover():
    v = pd.DataFrame({i:[i*1e6]*70 for i in range(17)})
    before = liquid(v)
    assert not before.iloc[28].any()
    assert list(before.columns[before.iloc[29]])==list(range(7,17))
    v.iloc[30:] = 0
    assert liquid(v).iloc[:30].equals(before.iloc[:30])
    assert not liquid(v).iloc[-1].any()
