import pytest
from server import intel45 as m


def test_same_opportunities_cash_and_gaps():
    rows = [dict(net=.02, stress=.01, gate=True, up=True, gross=.03),
            dict(net=-.03, stress=-.04, gate=False, up=True, gross=-.02),
            dict(net=1, stress=1)]
    r = m.compare(rows, "gate")
    assert (r["n"], r["kept"], r["turns"], r["avoided"]) == (2,1,[0,1],[1,1])
    assert r["filtered"] == .01 and r["delta"] == .015 and r["stress"] == .02
    assert r["base"] == pytest.approx(-.005)
    assert m.compare(rows*25, "gate", True)["ci"][0] > 0
    assert m.compare(rows, "absent")["n"] == 0


def test_settled_only_unique_no_fill():
    assert m.settlements({31:.01, 8*m.HOUR+1000:.1}) == {0:.01}
    assert m.settlements({0:.01, 1:.1}) == {0:None}


def test_next_sample_only_and_missing_flow(monkeypatch):
    samples = [dict(segment=0, at=i*60000, flow=None, book=.3, spread=.8) for i in range(7)]
    def fill(entry,end,size):
        assert entry is samples[1] and end is samples[6] and size == 1000
        return dict(net=10, stress=0)
    monkeypatch.setattr(m, "measure", fill)
    r = m.micro(samples,460000)
    assert r["latest"] is None and r["tests"][0]["n"] == 0
    assert r["tests"][1]["filtered"] == .001
    samples[-1]["segment"] = 1
    assert m.micro(samples,360000)["tests"][1]["n"] == 0


def test_news_ignores_seen_minute_and_clusters(monkeypatch):
    import sqlite3
    def connection(path):
        db = sqlite3.connect(":memory:")
        db.execute("CREATE TABLE events(kind,seen)")
        db.executemany("INSERT INTO events VALUES (?,?)", [("new",10000001),("new",10001000),("late",20000000)])
        return db
    monkeypatch.setattr(m,"open_readonly",connection)
    def before(db,s,start,n,at):
        assert start == (10000001//60000-60)*60000 and n == 60
        return dict(change=0)
    monkeypatch.setattr(m.impact34,"window",before)
    monkeypatch.setattr(m.impact34,"assess",lambda *a: dict(status="gap"))
    assert m.news(30000000)["BTCUSDT"] == dict(n=0,total=1)
    point = dict(change=.01,amplitude=.02)
    monkeypatch.setattr(m.impact34,"assess",lambda *a: dict(status="paired",event=point,control=point))
    result = m.news(30000000)["BTCUSDT"]
    assert result["before"] < 0 < result["after"] and result["risk"] == 0


def test_unavailable_inputs_isolated(monkeypatch):
    def missing(*args):
        raise OSError()
    for name in ("weekly", "inputs", "news"):
        monkeypatch.setattr(m,name,missing)
    r = m.report()
    assert r["weekly"] == [] and r["news"] == {}
    assert all(v["latest"] is None for v in r["markets"].values())
