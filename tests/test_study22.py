import numpy as np
import pandas as pd
import pytest
from server.study22 import summary


def test_drawdown_from_initial_capital_and_drag():
    x = pd.DataFrame(dict(net=[.8,.9],stress=[.78,.88],gross=[.82,.93]))
    v = summary(x,1,np.array(["up","down"]),x)
    assert v["dd"]==pytest.approx(.2)
    assert v["drag"]==pytest.approx(.03)
    assert v["interval"] is None
