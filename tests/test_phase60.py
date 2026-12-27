import json
import sqlite3
import numpy as np
import pandas as pd
import pytest
from server import phase60 as p


def test_sunday_plan_and_missing_symbols(monkeypatch):
    slot = 5*p.DAY
    class Model:
        def predict_proba(self,x):
            assert x.iloc[0]["day"] < 0
            return np.array([[.58,.42]])
    def history(client,symbol,t):
        assert t == slot
        c = np.full(70,100.)
        if symbol != p.BTC:
            c[-1] = 70
        return pd.DataFrame(dict(close=c, low=c-1, high=c+1),
                            index=t+np.arange(-71,-1)*p.DAY)
    monkeypatch.setattr(p,"history",history)
    monkeypatch.setattr(p,"now_ms",lambda:slot-p.DAY)
    models = dict(logistic=(Model(),.4),boost=(Model(),.45))
    s = p.HELD[0]
    result = p.plan(slot,models,{p.BTC,s})
    assert result["targets"] == dict(A=[s],B=[s],C=[],D=[s],E=[p.BTC])
    assert len(result["missing"])==23
    with pytest.raises(ValueError):
        p.plan(slot+p.DAY,models,{p.BTC})


def test_stream_identity_and_unavailable_mark(monkeypatch,tmp_path):
    x = dict(s=p.BTC,e="24hrTicker",E=500,L=1,b="99",B="1",a="100",A="1")
    with pytest.raises(ValueError):
        p.decode(json.dumps(dict(stream="other",data=x)),500)
    q = p.decode(json.dumps(dict(stream="btcusdt@ticker",data=x)),500)
    assert p.current(q,501,400,{p.BTC})
    db = sqlite3.connect(":memory:")
    monkeypatch.setattr(p,"STOP",tmp_path/"PAUSE")
    worker = p.Worker(db)
    worker.quotes[p.BTC] = q
    p.STOP.touch()
    report = worker.report()
    assert report["paused"] and report["fresh"]==[]
    assert len(report["books"])==5
    db.close()
