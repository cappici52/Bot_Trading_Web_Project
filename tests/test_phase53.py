import pytest
from fastapi import HTTPException, Response
from server import phase28, phase53 as p


def test_unavailable_read_only(tmp_path,monkeypatch):
    monkeypatch.setattr(p,"FILE",tmp_path/"absent.json")
    with pytest.raises(HTTPException) as error:
        phase28.phase53(Response())
    assert error.value.status_code==503 and not p.FILE.exists()


def test_all_assets_and_stored_failures_checked():
    panels = []
    for symbol in p.NAMES:
        times = p.calendar(symbol)
        base = dict(net=.1,stress=.05,dd=-.2)
        new = dict(net=.2,stress=.15,dd=-.15,closed=30,lower=.01,failures=[])
        panels.append(dict(symbol=symbol,n=len(times),total=len(times),start=times[0],
                           methods=dict(base=base,price=new.copy(),confirmed=new.copy())))
    assert p.passed(panels)
    with pytest.raises(ValueError):
        p.passed(panels[1:])
    panels[-1]["methods"]["confirmed"]["closed"]=29
    with pytest.raises(ValueError):
        p.passed(panels)
    panels[-1]["methods"]["confirmed"]["failures"]=["count"]
    assert not p.passed(panels)
