import numpy as np
import pandas as pd
import pytest
from fastapi import HTTPException,Response
from server import phase28,phase55 as p


def test_skips_count_as_cash():
    x = pd.DataFrame(dict(win=[1,0],fee=[.04,-.05],stress=[.03,-.06]))
    stats = p.performance(x,np.array([True,False]))
    assert stats==dict(n=2,accepted=1,wins=1,net=.02,stress=.015,perTrade=.04)
    assert p.performance(x,np.array([False,False]))["perTrade"] is None


def test_unavailable_report_is_not_generated(tmp_path,monkeypatch):
    monkeypatch.setattr(p,"FILE",tmp_path/"missing.json")
    with pytest.raises(HTTPException) as error:
        phase28.phase55(Response())
    assert error.value.status_code==503 and not list(tmp_path.iterdir())


def test_holdout_labels_do_not_affect_fit(monkeypatch,tmp_path):
    pytest.importorskip("sklearn")
    from server.learning55 import FEATURES,fit
    rng=np.random.default_rng(123)
    frame=pd.DataFrame(rng.normal(size=(900,len(FEATURES))),columns=FEATURES)
    frame["win"]=np.arange(len(frame))%2
    frame["fee"]=frame.win*.02-.01
    def trained():
        return fit(frame.iloc[:250],frame.iloc[250:500],frame.iloc[500:750])
    first=trained()
    frame.loc[750:,"win"]=1
    frame.loc[750:,"fee"]=.5
    second=trained()
    for k,(model,mapper,threshold) in first.items():
        assert second[k][2]==threshold
        for a,b in zip(p.calibrated(model,mapper,frame.iloc[750:]),p.calibrated(*second[k][:2],frame.iloc[750:])):
            assert a==pytest.approx(b)
