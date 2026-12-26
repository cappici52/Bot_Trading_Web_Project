import json
from server.health28 import progress,collectors


def test_missing_and_sealed(tmp_path):
    assert collectors(1,tmp_path)[15]["stale"]
    f = tmp_path/"phase23"
    f.mkdir()
    (f/"protocol.json").write_text(json.dumps(dict(start=100,end=200,release=300)))
    assert not progress(23,tmp_path,299)["stale"]
    assert progress(23,tmp_path,301)["stale"]
    (f/"confirmation.json").write_text("unreadable on purpose")
    assert not progress(23,tmp_path,301)["stale"]
