import numpy as np
import pandas as pd
import pytest

from server.exits73 import DAY, HOUR, MINUTE, TERM, CAPITAL
from server.selection85 import compare, replay, slots


def paths():
    matrix = {k:np.full((10*1440,4),100.) for k in ("a","b")}
    warm = {k:np.full(1442,99.) for k in matrix}
    for values in warm.values():
        values[-1] = 100.
    return matrix,warm


def test_peer_stop_independent_and_no_borrowed_exit_time():
    matrix,warm = paths()
    matrix["a"][1,2] = 90.
    matrix["b"][1+TERM//MINUTE:,0] = 120.
    events = [(MINUTE,"a",.25,"stop5")]
    result = compare(matrix,events,0,10,warm)
    scores = result["scores"]
    a,b = scores["selected"],scores["basket"]
    assert a["stops"]==b["stops"]==1
    assert a["spent"]==b["spent"]==1250
    assert a["net"]<0<b["net"]
    assert result["difference"]==pytest.approx((a["net"]-b["net"])*CAPITAL)
    assert b["curve"][1]<b["curve"][8]
    assert b["curve"]==scores["trend"]["curve"]
    assert scores["cash"]["net"]==0
    assert a["stress"]<a["net"]
    assert "count" in result["failed"]


def test_trend_only_uses_closed_prices_and_identical_peers_tie():
    matrix,warm = paths()
    for a in warm.values():
        a[-1] = 98.
    for b in matrix.values():
        b[0,3] = 150.
    scores,d = replay(matrix,[(MINUTE,"a",.25,"hold")],0,10,1.,warm)
    assert scores["trend"]["orders"]==0
    assert d==pytest.approx([0])
    assert scores["basket"]["cost"]==pytest.approx(scores["selected"]["cost"])


def test_invalid_peer_or_overlap_blocks_report():
    matrix,warm = paths()
    event = (MINUTE,"a",.25,"hold")
    with pytest.raises(ValueError,match="slot"):
        replay(matrix,[event,event],0,10,1.,warm)
    matrix["b"][123,0] = np.nan
    with pytest.raises(ValueError,match="peer"):
        replay(matrix,[event],0,10,1.,warm)


def test_future_gap_does_not_release_first_slot():
    start,end = 2*DAY,12*DAY
    idx = pd.RangeIndex(0,end,MINUTE)
    frame = pd.DataFrame(dict(open=100.,close=100.,high=110.,low=90.,volume=1.,buy=.5),index=idx)
    for cut in (start,start+30*HOUR):
        frame.loc[cut-HOUR-MINUTE,"close"] = 105.
        frame.loc[cut-MINUTE,"close"] = 103.
        frame.loc[cut-HOUR:cut-1,"volume"] = 2.
    assert slots(frame,start,end).tolist()==[start+MINUTE]
    changed = frame.drop(start+2*HOUR)
    assert slots(changed,start,end).tolist()==[start+MINUTE]
