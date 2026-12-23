from server.catalog24 import select


def test_select():
    names = ["USDC","XRP","BAD","OLD","LOW","HALT","XYZDOWN"]
    info = dict(symbols=[dict(symbol=n+"USDT",baseAsset=n,quoteAsset="USDT",
        isSpotTradingAllowed=True,status="BREAK" if n=="HALT" else "TRADING") for n in names])
    ticks = [dict(symbol=n+"USDT",bidPrice=100,askPrice=101 if n=="BAD" else 100.01,
        quoteVolume=1 if n=="LOW" else 6e6,closeTime=0 if n=="OLD" else 100000) for n in names]
    assert select(info,ticks,100000)["symbols"] == ["XRPUSDT"]
