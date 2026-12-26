from server.gaps29 import MINUTE as M,classify


def test_evidence():
    x = classify([1,2,8,9,20,21,25],[(2*M,7*M)],[10*M],[])
    assert x["total"]==18
    assert [r["kind"] for r in x["rows"]]==["unknown","feed","session"]
    assert classify([1,2,3],[],[],[])["total"]==0
