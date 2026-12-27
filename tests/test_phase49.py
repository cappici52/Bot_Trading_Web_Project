import json
import pytest
from fastapi import HTTPException, Response
from server import phase28, phase49, phase48


def test_dashboard_is_read_only_and_rejects_partial_reports(tmp_path,monkeypatch):
    path = tmp_path/"allocation.json"
    monkeypatch.setattr(phase49,"FILE",path)
    with pytest.raises(HTTPException) as err:
        phase28.phase49(Response())
    assert err.value.status_code==503 and not path.exists()
    rows = [dict(open=100,end=105,combined=True,trend14=True)]
    monkeypatch.setattr(phase49,"historical_panels",lambda: [("early",0,rows),("late",1,rows)])
    phase49.replay()
    response = Response()
    result = phase28.phase49(response)
    assert result["primary"] == 70 and response.headers["Cache-Control"]=="no-store"
    result["late"]["paths"]["cash"].clear()
    path.write_text(json.dumps(result))
    with pytest.raises(HTTPException):
        phase28.phase49(Response())


def test_phase48_still_checks_reference(tmp_path,monkeypatch):
    row = dict(open=100,end=101,combined=True,trend=True,trend7=True,trend14=True,
               trend28=True,hours=[(100,102,99,2)],atr=2,gross=.01)
    monkeypatch.setattr(phase48,"FILE",tmp_path/"exits.json")
    monkeypatch.setattr(phase48,"historical_panels",lambda: [("early",0,[row]),("late",1,[row])])
    assert phase48.replay()==phase48.report()
    row["gross"]=.25
    with pytest.raises(ValueError,match="Reference mismatch"):
        phase48.replay()
