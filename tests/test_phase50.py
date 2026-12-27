import json
import pytest
from fastapi import HTTPException, Response
from server import phase28, phase50


def test_read_only_report_and_invalid_paths(tmp_path,monkeypatch):
    path = tmp_path/"dynamic.json"
    monkeypatch.setattr(phase50,"FILE",path)
    def unavailable():
        with pytest.raises(HTTPException) as e:
            phase28.phase50(Response())
        assert e.value.status_code==503
    unavailable()
    assert not path.exists()
    row = dict(open=100,end=125,trend7=True,trend14=True,trend28=True,combined=True)
    monkeypatch.setattr(phase50,"historical_panels",lambda: [("early",0,[row]),("late",1,[row])])
    phase50.replay()
    response = Response()
    result = phase28.phase50(response)
    assert response.headers["Cache-Control"]=="no-store"
    assert result["early"]["series"][0]["weight"]==pytest.approx(.25)
    assert result["late"]["stats"]["dynamic"]["net"]==pytest.approx(
        (.75+.25*1.25*.9985)/(1+.25*.0015)-1)
    result["late"]["paths"]["cash"].clear()
    path.write_text(json.dumps(result))
    unavailable()
