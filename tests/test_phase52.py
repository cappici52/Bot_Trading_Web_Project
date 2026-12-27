import pytest
from fastapi import HTTPException, Response
from server import phase28, phase52 as p


def test_missing_report_is_read_only(tmp_path,monkeypatch):
    monkeypatch.setattr(p,"FILE",tmp_path/"absent.json")
    with pytest.raises(HTTPException) as error:
        phase28.phase52(Response())
    assert error.value.status_code==503 and not p.FILE.exists()


def test_all_instruments_and_bounds_required():
    assert not set(p.HOLDOUT).intersection((*p.SYMBOLS,*p.EXTRA))
    panels = []
    for symbol in p.NAMES:
        times = p.calendar(symbol)
        ref = dict(net=.1,stress=.08,dd=-.25)
        panels.append(dict(symbol=symbol,start=times[0],total=len(times),n=len(times),
                           validation=symbol in p.HOLDOUT,base=ref,hold=ref,
                           scaled=dict(net=.2,stress=.15,dd=-.2,without=.1),
                           bounds=dict(base=.01,hold=.01),failures=[]))
    assert p.qualify(panels)
    with pytest.raises(ValueError):
        p.qualify(panels[:-1])
    panels[-1]["bounds"]["base"]=0
    with pytest.raises(ValueError):
        p.qualify(panels)
    panels[-1]["failures"]=["base"]
    assert not p.qualify(panels)
