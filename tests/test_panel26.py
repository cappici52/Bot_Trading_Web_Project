from server.panel26 import DEV,NEW,END,PROTOCOL
from server.archive24 import PANEL


def test_protocol():
    assert len(set(DEV+NEW))==50 and not set(NEW).intersection(PANEL)
    assert END<=1725062400000
    assert PROTOCOL["count"]>=300 and PROTOCOL["draws"]==10000
