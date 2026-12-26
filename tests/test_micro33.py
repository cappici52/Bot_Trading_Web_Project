import json
import pytest
from server.micro33 import align,snapshot


def raw(i):
    return json.dumps(dict(lastUpdateId=i,bids=[[str(99-j),"1"] for j in range(10)],
                           asks=[[str(101+j),"1"] for j in range(10)]))


def test_order_and_gaps():
    x,invalid,gaps = align([(61000,raw(1)),(121000,raw(2)),(181000,raw(2)),(241000,raw(5))],{0:.5})
    assert invalid==gaps==1
    assert [r["flow"] for r in x]==[None,.5,None]
    assert [r["segment"] for r in x]==[0,0,1]
    assert x[0]["mid"]==100
    for bad in ("0","NaN","200"):
        with pytest.raises(ValueError):
            snapshot(raw(1).replace('"99"','"'+bad+'"'))
