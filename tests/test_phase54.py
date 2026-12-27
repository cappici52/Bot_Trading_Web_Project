import pytest
from fastapi import HTTPException,Response
from server import phase28,phase54
from server.filter54 import evaluate,boundary,DAY


def test_report_never_trains(tmp_path,monkeypatch):
    monkeypatch.setattr(phase54,"FILE",tmp_path/"absent")
    with pytest.raises(HTTPException) as err:
        phase28.phase54(Response())
    assert err.value.status_code==503 and not list(tmp_path.iterdir())


def test_year_routing_and_replay():
    import numpy as np
    class Fixed:
        def __init__(self,x):
            self.x=x
        def predict_proba(self,x):
            return np.array([[1-self.x,self.x]])
    times = [boundary(2024)+(i-4)*DAY for i in range(8)]
    rows = [dict(at=t,trend7=i%4==0,trend14=False,trend28=False,above=True,rising=True,
                 close=10,volumeOK=True,buying=True,vol=.2,open=10,end=10,
                 momentum=.01,distance=.03,calm=True) for i,t in enumerate(times)]
    models = {y:dict(logistic=Fixed(y-2023),boost=Fixed(0)) for y in (2023,2024)}
    result = evaluate(rows,times,models)
    assert [x["accepted"] for x in result.values()]==[2,1,0]
    assert result["boost"]["net"]>result["price"]["net"]
