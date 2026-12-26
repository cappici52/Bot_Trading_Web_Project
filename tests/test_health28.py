import json
from server.health28 import progress,collectors
import sqlite3


def test_heartbeat_independent_of_feed(tmp_path,monkeypatch):
    monkeypatch.setattr("server.health28.now_ms",lambda:11000)
    path = tmp_path/"strategy-forward"
    path.mkdir()
    db = sqlite3.connect(path/"market.sqlite3")
    db.executescript("""CREATE TABLE study_protocol(started_at);
        INSERT INTO study_protocol VALUES(1);
        CREATE TABLE study_progress(checked_at,state);
        INSERT INTO study_progress VALUES(10999,'{"fresh":false}');""")
    db.close()
    r = progress(0,tmp_path,10998)
    assert r["stale"] and r["heartbeat"]


def test_missing_and_sealed(tmp_path):
    assert collectors(1,tmp_path)[15]["stale"]
    f = tmp_path/"phase23"
    f.mkdir()
    (f/"protocol.json").write_text(json.dumps(dict(start=100,end=200,release=300)))
    assert not progress(23,tmp_path,299)["stale"]
    assert progress(23,tmp_path,301)["stale"]
    (f/"confirmation.json").write_text("unreadable on purpose")
    assert not progress(23,tmp_path,301)["stale"]
