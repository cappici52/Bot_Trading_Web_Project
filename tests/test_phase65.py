import numpy as np
import pytest
from server import phase65 as study


def test_joint_bootstrap_uses_first_cost_and_matched_days():
    bound = study.bounds(90)
    flat = np.full(91,10000.)
    curve = flat*(1.001**np.arange(91))
    assert bound(curve,curve)==0
    assert bound(curve,flat)==pytest.approx(1.001**90-1)
    assert bound(flat*.99,flat)<0


def test_selection_frozen_before_test_and_no_reopening(tmp_path,monkeypatch):
    monkeypatch.setattr(study,"ROOT",tmp_path)
    monkeypatch.setattr(study,"FILE",tmp_path/"results.json")
    monkeypatch.setattr(study,"register",lambda:None)
    with pytest.raises(FileNotFoundError):
        study.report()
    (tmp_path/"protocol.json").write_text(study.RAW)
    log=[]
    def panel(key):
        log.append(key)
        best = "30/7" if key=="dev" else "90/30"
        return dict(rows={k:dict(stress=int(k==best),failed=[] if k==best else ["edge"])
                          for k in study.GRID})
    original = study.select
    monkeypatch.setattr(study,"select",lambda dev:log.append("pick") or original(dev))
    monkeypatch.setattr(study,"panel",panel)
    data = study.run()
    assert log[:3]==["dev","pick","test"]
    assert data["selected"]=="30/7" and not data["passed"]
    study.run()
    assert log.count("test")==1
    data["selected"]="90/30"
    study.atomic(study.FILE,data)
    with pytest.raises(ValueError):
        study.report()
