from server.phase24 import save, DAY, closing, sqlite3, app


def test_retention(tmp_path):
    p = tmp_path/"sample.db"
    save([(1,"BTCUSDT","[]")]*2,1,p)
    save([(9*DAY,"ETHUSDT","[]")],9*DAY,p)
    with closing(sqlite3.connect(p)) as db:
        assert db.execute("select s from samples").fetchall()==[("ETHUSDT",)]
    assert [r.path for r in app.routes if getattr(r,"methods",None)]==["/api/scanner"]
