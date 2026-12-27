import pytest
from server import phase63 as study


def entries(best):
    scores = {k:dict(reason="target",normal=.03,stress=.02 if k==best else .01)
              for k in study.RULES}
    return [dict(t=study.SPLIT+i*study.DAY,symbol="A",state="flat",scores=scores)
            for i in range(0,240,3)]


def test_paired_bounds_and_missing_groups():
    rows = entries("two15")
    assert study.evidence(rows,"two15")["failed"]==[]
    assert "edge" in study.evidence(rows,"mean1")["failed"]
    assert study.overview(rows)["states"]["down"]["mean1"]["mean"] is None
    sparse = study.evidence(rows[:1],"two15")
    assert sparse["cash"] is None and "count" in sparse["failed"]


def test_selection_before_test_and_no_rerun(monkeypatch,tmp_path):
    monkeypatch.setattr(study,"ROOT",tmp_path)
    monkeypatch.setattr(study,"FILE",tmp_path/"report.json")
    monkeypatch.setattr(study,"register",lambda:None)
    with pytest.raises(FileNotFoundError):
        study.report()
    assert not list(tmp_path.iterdir())
    path = tmp_path/"protocol.json"
    path.write_text(study.RAW)
    calls = []
    choose = study.choose
    def panel(held):
        calls.append(held)
        return entries("two15" if held else "two1")
    monkeypatch.setattr(study,"panel",panel)
    monkeypatch.setattr(study,"choose",lambda rows:calls.append("choose") or choose(rows))
    assert study.run()["selected"]=="two1"
    study.run()
    assert calls==[False,"choose",True]
    path.write_text("modified")
    with pytest.raises(ValueError):
        study.report()
