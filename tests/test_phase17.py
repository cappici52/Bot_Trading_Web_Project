import json

from server.phase17 import snapshot
from server.meta_features import record_depth


def test_readonly_view_does_not_start_studies(tmp_path):
    before = snapshot(tmp_path,tmp_path)
    assert before["reports"]=={} and not list(tmp_path.iterdir())
    state = dict(fresh=True,paper_only=True,rows=[dict(role="A",plans=[
        dict(at=5,expires=100,symbol="SOLUSDT",bid=10,ask=11,depth=0)])])
    assert record_depth(state,10,tmp_path)==1
    state["halted"] = True
    assert record_depth(state,20,tmp_path)==0
    for i in (1111,2222):
        (tmp_path/f"report-A-{i}.json").write_text(json.dumps({"end":i}))
    after = snapshot(tmp_path,tmp_path)
    assert after["depth"]==[dict(symbol="SOLUSDT",samples=1,last=10)]
    assert after["reports"]["A"]["end"]==2222
    assert after["previous"]["A"]["end"]==1111
