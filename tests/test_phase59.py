import pandas as pd
import numpy as np
import pytest
from server import phase59 as study


def test_matched_cash_and_no_threshold():
    class Model:
        def predict_proba(self, x):
            return np.array([[.2,.8],[.8,.2]])
    x = pd.DataFrame({k: [0,1] for k in study.FEATURES})
    x = x.assign(symbol=study.HELD[:2], entry=study.calendar("test")[0],
                 win=[1,0], net=[.24,-.24], stress=[.22,-.26])
    rows = study.evaluate(x,1,{"one":(Model(),.5),"empty":(Model(),None)},.5)
    assert rows["all"]["net"] == 0
    assert rows["one"]["net"] == pytest.approx(.01)
    assert rows["one"]["active"] == 1
    assert rows["empty"]["n"] == 0 and "count" in rows["empty"]["failed"]


def test_holdout_after_selection_and_cache(tmp_path, monkeypatch):
    monkeypatch.setattr(study, "ROOT", tmp_path)
    monkeypatch.setattr(study, "FILE", tmp_path/"results.json")
    monkeypatch.setattr(study, "register", lambda: None)
    with pytest.raises(FileNotFoundError):
        study.report()
    (tmp_path/"protocol.json").write_text(study.RAW)
    log = []
    def examples(key):
        log.append(key)
        return pd.DataFrame(dict(symbol=["A"],entry=[1],win=[1])), 1
    monkeypatch.setattr(study,"examples",examples)
    monkeypatch.setattr(study,"fit",lambda *args: log.append("fit"))
    monkeypatch.setattr(study,"evaluate",lambda *args: {})
    study.run()
    study.run()
    assert log == ["train","validation","fit","test"]
