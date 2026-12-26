import pytest
from server.history29 import schedule,history,WEEK,DAY,FIRST,TRANSFER


def test_reserved_window(tmp_path):
    plan = schedule(FIRST,tmp_path)
    assert plan["start"]==FIRST+WEEK
    assert plan["end"]-plan["start"]==26*WEEK
    assert plan["release"]==plan["end"]+DAY
    assert (FIRST-TRANSFER)%WEEK==0
    with pytest.raises(ValueError,match="Embargo"):
        history("future",plan,plan["end"])
