import sqlite3
from server.ledger44 import reconcile, SCALE


def test_exact_partial_sale_and_tampering():
    db = sqlite3.connect(":memory:")
    db.row_factory = sqlite3.Row
    db.executescript("""
    CREATE TABLE control(id,config);
    INSERT INTO control VALUES(1,'{"usdt_capital":1000,"fee_bps":10}');
    CREATE TABLE paper_orders(id,eligible_at,expires_at,quantity,remaining,symbol,side);
    CREATE TABLE paper_fills(id,order_id,symbol,side,quantity,price,fee,time,received_at,quote_id,friction,pnl);
    CREATE TABLE study_quotes(fill_id,order_id,recorded_at,event_time,received_at,bid,ask,venue,sequence);
    CREATE TABLE paper_accounts(currency,cash);
    CREATE TABLE paper_positions(symbol,quantity,cost,entry_fee);
    """)
    for i,side,q,p in [(1,"BUY",2,100),(2,"SELL",1,110)]:
        db.execute("INSERT INTO paper_orders VALUES(?,500,2000,?,0,'X',?)",(i,q*SCALE,side))
        db.execute("INSERT INTO paper_fills VALUES(?,?,'X',?,?,?,?,1000,1000,?,0,?)",
                   (i,i,side,q*SCALE,p*SCALE,q*p*100000,f"Binance:1000:{i}",None if i==1 else 979000000))
        db.execute("INSERT INTO study_quotes VALUES(?,?,1100,1000,1000,?,?,'Binance Spot',?)",
                   (i,i,p-int(i==1),p+int(i==2),i))
    db.execute("INSERT INTO paper_accounts VALUES('USDT',90969000000)")
    db.execute("INSERT INTO paper_positions VALUES('X',100000000,10000000000,10000000)")
    db.commit()
    assert reconcile(db)["ok"]
    db.execute("UPDATE paper_fills SET fee=0 WHERE id=1")
    db.execute("DELETE FROM study_quotes WHERE fill_id=2")
    db.execute("UPDATE paper_accounts SET cash=cash+1")
    db.commit()
    assert reconcile(db)["issues"]=={"fee":1,"proof":1,"cash":1}
    db.close()
