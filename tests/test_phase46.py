import sqlite3
from contextlib import closing
import pytest
from server import phase46 as p


def test_late_receipts_locked_outcome_and_restart(tmp_path):
    db, src = tmp_path/"46.sqlite", tmp_path/"src.sqlite"
    state = p.update(0,db,src)
    assert not state["available"] and not src.exists()
    t = state["start"]
    at = t+p.DAY+p.HOUR
    with closing(sqlite3.connect(src)) as con, con:
        con.executescript("""
          CREATE TABLE pressure(symbol,minute,buy,sell);
          CREATE TABLE market_candles(symbol,timeframe,source,venue,currency,closed,time,received_at,open,close);
        """)
        def candle(kind,h,delivery):
            con.execute("INSERT INTO market_candles VALUES ('BTCUSDT',?,'Binance','Binance Spot','USDT',1,?,?,100,100)",
                        (kind,h,delivery))
        for h in range(t-170*p.HOUR,t+p.DAY+1,p.HOUR):
            candle("1h",h,h+p.HOUR)
        for i in range(60):
            h = t-2*p.HOUR+i*p.MINUTE
            candle("1m",h,h+p.MINUTE+(6000 if i==0 else 0))
            con.execute("INSERT INTO pressure VALUES ('BTCUSDT',?,2,1)",(h,))
    assert p.update(at-1,db,src)["due"] == 0
    assert p.update(at,db,src)["n"] == 0
    with closing(sqlite3.connect(src)) as con, con:
        con.execute("UPDATE market_candles SET received_at=time+60000 WHERE timeframe='1m'")
    row = p.update(at,db,src)
    assert row["n"] == 1 and row["final"] is None and row["start"] == t
    assert p.update(state["end"]-1,db,src)["final"] is None
    final = p.update(state["end"],db,src)["final"]
    assert final["n"] == 1 and not final["supported"]
    assert p.update(state["end"]+1,db,tmp_path/"absent")["final"] == final
    with closing(sqlite3.connect(db)) as con, con:
        con.execute("UPDATE protocol SET rules='{}'")
    with pytest.raises(ValueError):
        p.update(at,db,src)


def test_invalid_history_unavailable(monkeypatch,tmp_path):
    path = tmp_path/"report.json"
    monkeypatch.setattr(p,"FILE",path)
    for body in ("bad",'{"rules":{}}'):
        path.write_text(body)
        assert p.report(None) == dict(forward=None,history=None)
