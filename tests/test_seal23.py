import sqlite3
from server.seal23 import check,DAY,atomic


def test_wait_beyond_other_experiments(tmp_path):
    root = tmp_path/"phase23"
    atomic(tmp_path/"phase15.review.json",dict(started=DAY))
    src = tmp_path/"future.db"
    p,v = check(root,src,DAY*3)
    assert p["warm"]>DAY*91 and v is None and not src.exists()
    with sqlite3.connect(src) as db:
        db.execute("CREATE TABLE bars(t,o,c,symbol,interval)")
    db.close()
    _,r = check(root,src,p["release"])
    assert r["insufficient"] and check(root,tmp_path/"missing",p["release"]+DAY)[1]==r
