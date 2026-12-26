from server.insights28 import analyze


def test_missing_is_not_zero(tmp_path):
    assert analyze(tmp_path)=={}
    root = tmp_path/"phase26"
    root.mkdir()
    (root/"audit.json").write_text('{"rows":[{"name":"x","n":2}]}')
    (root/"x.csv").write_text("entry,end,net,gross,regime,votes\n1,2,.01,.013,up,4\n1,3,-.02,-.017,up,4\n")
    r = analyze(tmp_path)
    assert r["n"]==2 and r["dates"]==1 and r["costs"]==0
    assert r["regime"][0]["wins"]==1
