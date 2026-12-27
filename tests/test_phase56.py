import numpy as np
import pytest
from server import phase56 as study


def test_weekly_gates_and_cash_slots():
    x = np.full((60, 2), .02)
    x[:, 1] = -.04
    mask = x > 0
    def check(coverage):
        return study.score(mask, x, x-.005, x.mean(1), x.mean(1)-.005, study.blocks(60), coverage)
    result = check(.9)
    assert result["failed"] == [] and result["n"] == 60
    assert result["net"] == pytest.approx(1.01**60-1)
    assert check(.89)["failed"] == ["data"]
    mask[49:] = False
    assert "count" in check(1)["failed"]
    x[-31:] = -.05
    assert {"halves","drawdown","stress","cashCI"} <= set(check(1)["failed"])


def test_cache_only_and_both_panels(tmp_path, monkeypatch):
    monkeypatch.setattr(study, "ROOT", tmp_path)
    monkeypatch.setattr(study, "FILE", tmp_path/"results.json")
    monkeypatch.setattr(study, "register", lambda: None)
    with pytest.raises(FileNotFoundError):
        study.report()
    assert not list(tmp_path.iterdir())
    (tmp_path/"protocol.json").write_text(study.RAW)
    calls = []
    def fake(held):
        calls.append(held)
        return {"scores": {k: {"failed": ["count"] if held and k=="trend" else []}
                           for k in study.RULES}}
    monkeypatch.setattr(study, "panel", fake)
    assert study.run()["passed"] == list(study.RULES[1:])
    study.run()
    assert calls == [False, True]
    (tmp_path/"protocol.json").write_text("{}")
    with pytest.raises(ValueError):
        study.report()
