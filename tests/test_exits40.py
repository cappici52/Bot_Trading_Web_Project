import numpy as np
import pandas as pd
from server.exits40 import HOUR, paths, matched, indicators


def test_matched_stop_first_and_no_same_bar_trail():
    prices = np.array([[100,105,99,104],[104,106,102,103],[101,102,99,100]])
    out = paths(prices,[False]*3,0,2)
    assert out["tightFixed"] == (0,104,"target")
    assert out["wideTrail"] == (2,101,"stop")
    prices[0,2] = 95
    assert paths(prices,[False]*3,0,2)["wideFixed"] == (0,96,"stop")


def test_gap_and_entry_lock():
    frame = pd.DataFrame(dict(open=[100,103,80,100],high=[105,104,81,101],low=[99,102,79,99],
                              close=[102,103,80,100],gap=[False,False,True,False],atr=2,desk=True))
    signals = matched(frame,"desk")
    assert [r[0] for r in signals] == [0,3]
    assert signals[0][-1]["wideTrail"] == (2,80,"gap")
    assert signals[0][-1]["wideFixed"] == (0,104,"target")
    assert signals[1][2]*80 < signals[0][2]*100


def test_future_prices_and_channel_excludes_current_bar():
    close = np.arange(600)+100.
    x = pd.DataFrame(dict(close=close,open=close,low=close-.5,high=close+.5,volume=10.),
                     index=pd.RangeIndex(0,600*HOUR,HOUR))
    before = indicators(x)
    assert before.turtle.iloc[480] and not before.turtle.iloc[479]
    x.iloc[500:] *= 10
    assert indicators(x).iloc[:500].equals(before.iloc[:500])
