from server.hub36 import portfolios,summarize


def test_units_and_rank():
    d = dict(fresh=True,at=1200,rows=[dict(role=k,equity=v,net=100) for k,v in
                                    zip("ABCD",[9900,10100,10100,None])])
    rows = portfolios("styles",d,1300)
    assert [r.get("rank") for r in rows]==[1,1,3,None]
    assert rows[0]["percent"]==1 and rows[0]["profit"]==100
    assert all(r["equity"] is None for r in portfolios("styles",d,9000))
    desk = dict(accounts=[dict(currency="USD",equity=501)],settings=dict(usd_capital=500))
    assert portfolios("desk",desk,0)[0]["currency"]=="USD"


def test_lab_and_preview():
    data = dict(quote=dict(event=1000,bid=50),failed=False,
                book={"flex.vote":dict(cash=9950,units=2,fees=1,cost=3)})
    r = portfolios("lab",data,1100)[0]
    assert r["profit"]==50 and r["friction"]==2 and r["percent"]==.5
    data["quote"]=None
    assert portfolios("lab",data,1100)[0]["profit"] is None
    result = summarize("plans",dict(scans={"BTC":dict(at=1,valid=50)},queue=[],news="missing",paused=True),100)
    assert not result["scans"] and result["paused"]
