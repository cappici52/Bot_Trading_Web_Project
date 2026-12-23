import pandas as pd
import pytest
from server.passive21 import passive


def test_hold_costs_and_boundary():
    b = pd.DataFrame(dict(open=[10,12],close=[12,15]))
    v = passive({"x":b},0,2,1)
    assert 0==v["cash"]<v["partial"]<v["stress"]<v["hold"]<.5
    with pytest.raises(ValueError):
        passive({"x":b},0,3,1)
