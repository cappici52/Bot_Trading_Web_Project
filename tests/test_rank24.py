from server.rank24 import rank


def test_rank():
    tick = (9000,dict(s="BTCUSDT",E=8800,b=9999,a=10000,P=2,q=7e6))
    y = dict(bids=[[9999-i,2] for i in range(10)],asks=[[10000+i,1] for i in range(10)])
    args = ("BTCUSDT",tick,(9100,y))
    assert rank(*args,9500)["skew"]>0
    assert not rank(*args,14000)
    assert not rank(*args,9000)
    y["asks"][0][0]=10001
    assert not rank(*args,9500)
