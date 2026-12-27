import numpy as np
import pytest
from fastapi import HTTPException, Response
from server import phase51 as p, phase28
from server.score51 import lower, evaluate, failures, TAIL


def test_paired_blocks_and_missing():
    assert TAIL==pytest.approx(.0025)
    assert lower(np.ones(30)) is None
    values = np.full(90,.002)
    values[22:25] = np.nan
    assert lower(values)==pytest.approx(.002)
    assert lower(-values)<0


def test_paired_dates_and_regimes():
    def day(state):
        return dict(open=100,end=100,combined=True,trend7=True,trend14=True,trend28=True,
                    hours=[(100,101,99,2)],atr=2,market=state)
    a,b,c = map(day,("bull","flat","bear"))
    r = evaluate("TEST",[a,b,None,c],[a,None,b,c],True)
    assert r["n"]==2 and r["total"]==4
    for method in r["methods"].values():
        assert "coverage" in method["failures"]
        assert "btc" in method["failures"]
        assert method["regimes"]["flat"]["mean"] is None
        assert method["regimes"]["bull"]["n"]==1
    with pytest.raises(ValueError):
        evaluate("TEST",[a],[a,b],False)


def test_every_asset_required():
    ref = dict(net=.01,stress=.005,dd=-.2)
    good = dict(net=.05,stress=.04,dd=-.15,bounds=dict(own=.001,btc=.002),failures=[])
    assert failures(good,ref,.89,True,good["bounds"])==["coverage"]
    assert failures(good,ref,.9,True,dict(own=0,btc=None))==["own","btc"]
    panels = []
    for symbol in (*p.SYMBOLS,*p.EXTRA):
        extra = symbol in p.EXTRA
        n = len(p.dates(extra))
        panels.append(dict(symbol=symbol,extra=extra,n=n,total=n,own=ref,
                           methods={k:good.copy() for k in p.MODES}))
    assert p.qualify(panels)==sorted(p.MODES)
    with pytest.raises(ValueError):
        p.qualify(panels[:-1])
    panels[-1]["methods"]["mix"].update(net=-.2,failures=["net"])
    assert "mix" not in p.qualify(panels)
    panels[-1]["methods"]["mix"]["failures"]=[]
    with pytest.raises(ValueError):
        p.qualify(panels)


def test_no_auto_generation(tmp_path,monkeypatch):
    monkeypatch.setattr(p,"FILE",tmp_path/"absent")
    with pytest.raises(HTTPException) as e:
        phase28.phase51(Response())
    assert e.value.status_code==503 and not list(tmp_path.iterdir())
