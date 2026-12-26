import pytest
from server.sources27 import BLIND,EXPLORE,FIRST,END,DAY,funding_file


def test_source_boundaries():
    assert not set(BLIND)&set(EXPLORE)
    assert len(set(BLIND+EXPLORE))==60
    assert (END-FIRST)%(7*DAY)==0
    with pytest.raises(ValueError,match="checksum"):
        funding_file(b"bad","0"*64,"2023-01")
