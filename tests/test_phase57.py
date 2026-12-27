import pytest
from server import phase57 as study


def test_read_only_before_run_and_cached_after(tmp_path, monkeypatch):
    monkeypatch.setattr(study, "ROOT", tmp_path)
    monkeypatch.setattr(study, "FILE", tmp_path/"results.json")
    monkeypatch.setattr(study, "register", lambda: None)
    with pytest.raises(FileNotFoundError):
        study.report()
    assert not list(tmp_path.iterdir())
    calls = []

    def panel(key):
        calls.append(key)
        return {"rows": {state: {"scores": {
            rule: {"failed": ["count"] if key == "early" and rule == "revert" else []}
            for rule in study.RULES}} for state in study.STATES}}

    monkeypatch.setattr(study, "panel", panel)
    path = tmp_path/"protocol.json"
    path.write_text(study.RAW)
    assert study.run()["passed"] == [[state, "breakout"] for state in study.STATES]
    study.run()
    assert calls == list(study.WINDOWS)
    path.write_text("changed")
    with pytest.raises(ValueError):
        study.report()
