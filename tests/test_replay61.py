import numpy as np
import pandas as pd
from server.replay61 import levels, outcome, examples, MINUTE


def test_future_candles_cannot_change_levels():
    x = pd.DataFrame({"open":100., "close":101., "high":102., "low":98.},
                     index=np.arange(200)*MINUTE)
    first = levels(x,5)
    x.loc[150*MINUTE:] *= 3
    assert first.loc[:150*MINUTE].equals(levels(x,5).loc[:150*MINUTE])
    assert first.atr.iloc[-1]==4
    assert not any(examples(x,"BTCUSDT").values())


def test_collision_stops_first_and_costs_both_sides():
    for side in (1,-1):
        assert outcome([[105,95,101]],100,side,2)<-.02
        assert outcome([[100,100,100]],100,side,2)==-.003
    assert 0<outcome([[105,99,101]],100,1,2)<.04
    assert 0<outcome([[101,95,99]],100,-1,2)<.04
    assert outcome([[100,97,99]],100,-1,2)==0
    assert outcome([[103,100,101]],100,1,2)==0
