from server.audit25 import summarize
import pytest


def test_weighted():
    a = summarize([dict(n=3,net=-.02,stress=-.023),dict(n=1,net=.02,stress=.017)])
    assert a["gross"] == pytest.approx(-.007)
    assert summarize([]) is None
