import numpy as np
import pandas as pd
import pytest

from server.features79 import HOUR, MINUTE, TERM, features, fit, auc
from server import phase79


def test_decision_uses_only_full_prior_minutes():
    cut = 25*HOUR
    index = pd.RangeIndex(0,cut+HOUR,MINUTE)
    asset = pd.DataFrame(dict(close=100.,volume=2.,buy=1.),index=index)
    btc = asset.copy()
    asset.loc[cut-HOUR:,"volume"]=6
    asset.loc[cut-MINUTE,"close"]=105
    btc.loc[cut-HOUR:,"buy"]=1.5
    btc.loc[cut-MINUTE,"close"]=110
    x = features(asset,btc,cut+MINUTE)
    assert x==pytest.approx([.05,3.,np.std([0]*23+[.05],ddof=1),.1,.75])
    asset.loc[cut:] = 1000
    btc.loc[cut:] = 2000
    assert features(asset,btc,cut+MINUTE)==x
    assert features(asset.drop(cut-MINUTE),btc,cut+MINUTE) is None
    btc.loc[cut-HOUR:]=0
    assert features(asset,btc,cut+MINUTE) is None
    with pytest.raises(ValueError):
        features(asset,btc,cut)


def test_training_only_scaler_threshold_and_purge():
    rows = [dict(t=i,x=[i,1.,2.,3.,4.],net=n)
            for i,n in enumerate([-.1,.10,.11,.2])]
    model = fit(rows,TERM+4)
    phase79.rank(rows,model)
    assert model["mean"]==[1.5,1,2,3,4]
    assert model["cut"]==pytest.approx(np.median([r["score"] for r in rows]))
    assert phase79.describe(rows)["original"]==dict(n=4,big=2,losses=1)
    assert auc(rows)==1
    saved = repr(model)
    evaluation = [dict(x=[1000]*5,net=-1),dict(x=None,net=.2)]
    phase79.rank(evaluation,model)
    assert not evaluation[1]["keep"] and repr(model)==saved
    with pytest.raises(ValueError,match="overlaps"):
        fit(rows,TERM+3)


def test_auc_counts_ties_and_small_wins_as_negatives():
    rows = [dict(net=.11,score=1),dict(net=.10,score=2),dict(net=-.1,score=1)]
    assert auc(rows)==.25
    assert auc(rows[1:]) is None


def test_locked_model_cannot_be_replaced(tmp_path,monkeypatch):
    monkeypatch.setattr(phase79,"ROOT",tmp_path)
    phase79.freeze("model.json",dict(cut=1))
    with pytest.raises(ValueError):
        phase79.freeze("model.json",dict(cut=0))
