import sqlite3
from server.impact34 import assess,evaluate,MINUTE,DAY
from server.horizons import SYMBOLS


def test_only_after_first_receipt_and_contiguous():
    db = sqlite3.connect(":memory:")
    db.execute("CREATE TABLE market_candles(source,venue,currency,symbol,timeframe,closed,time,open,high,low,close,received_at)")
    start = DAY*5
    s = SYMBOLS[0]
    seen = start-1000
    now = start+DAY
    def add(t):
        db.execute("INSERT INTO market_candles VALUES('Binance','Binance Spot','USDT',?,'1m',1,?,100,102,98,101,?)",
                   (s,t,t+MINUTE))
    for i in range(60):
        add(start+MINUTE*i)
    assert assess(db,seen,s,60,start+60*MINUTE)["status"]=="pending"
    assert assess(db,seen,s,60,now)["status"]=="single"
    for i in range(60):
        add(start-DAY+MINUTE*i)
    result = evaluate(db,[seen,seen,seen+1500],now)
    assert len(result["trials"])==1 and result["summary"][s]["extraRange"]==0
    db.execute("update market_candles set received_at=? where time=?",(now,start))
    assert assess(db,seen,s,15,now)["status"]=="gap"
    db.close()
