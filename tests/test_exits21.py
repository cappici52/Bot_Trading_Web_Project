import numpy as np
from server.exits21 import trade
from server.horizons import STYLES


def test_stop_first_and_trail_only_on_next_bar():
    style = STYLES["A"]
    o = np.full(31,100.)
    h,l = o.copy(),o.copy()
    h[0],l[0]=103,99
    data = np.arange(31),o,h,l
    assert trade(data,0,1,style,set())["reason"]=="stop"
    l[0]=100
    assert trade(data,0,1,style,set())["reason"]=="target"
    assert trade(data,0,1,style,set(),True)["exit"]==1
    h[0]=100
    assert trade(data,0,1,style,set(),True)["exit"]==30
