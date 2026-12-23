import pandas as pd
import pytest
from server.audit23 import passive


def test_equal_initial_not_equal_final():
    b = {s:pd.DataFrame(dict(open=[v],close=[2.])) for s,v in zip("ab",[1.,2.])}
    assert passive(b,.8,0,0)==pytest.approx(.4)
    assert 0<passive(b,.8)<.4 and passive(b,0)==0
