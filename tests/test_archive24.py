import pytest
from server.archive24 import parse,DAY,START,END


def test_closed():
    r = [START,1,3,1,2,4,START+DAY-1,10,1,2,5]
    assert parse(r,START,END)[-1]==5
    for i,x in [(0,END),(6,START),(2,1),(7,0),(10,11),(4,"nan")]:
        copy = r.copy()
        copy[i] = x
        with pytest.raises(ValueError):
            parse(copy,START,END)
