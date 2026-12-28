import pytest

from server.phase90 import stopped
from server.quality90 import training, predict, MODELS, calibration, summary, bounds, DAY


def sample(i):
    return dict(created=i*DAY,at=i*DAY+1,until=(i+1)*DAY,x=[i%4,i%7],
                risk=10,net=15 if i%2 else -10,stop=i%5!=0,
                stress=13 if i%2 else -12,gross=1,symbol="BTCUSDT",stronger=False)


def test_training_excludes_full_horizon_at_boundary():
    a,b,c = [sample(i) for i in range(3)]
    assert training([a,b,c],2*DAY)==[a]
    with pytest.raises(ValueError):
        training([b,c],2*DAY)


@pytest.mark.parametrize("method",MODELS)
def test_test_labels_and_future_outliers_cannot_change_earlier_forecasts(method):
    pytest.importorskip("sklearn")
    train = [sample(i) for i in range(60)]
    r = sample(72)
    a = predict(method,train,[r])[0]
    b = predict(method,train,[dict(r,stop=not r["stop"],net=9999),dict(r,x=[1e8,-1e8])])[0]
    assert a==pytest.approx(b)
    assert a["gain"]==15 and a["loss"]==10
    assert a["ev"]==pytest.approx(a["win"]*15-(1-a["win"])*10)
    assert a["keep"]==(a["ev"]>0)
    assert 0<=a["stop"]<=1


def test_gap_stop_and_profitable_stop_are_distinct_from_target():
    p = dict(targets=[105,110,115],units=2)
    assert stopped(dict(reason="gap",gross=20),p,100)
    assert not stopped(dict(reason="gap",gross=30),p,100)
    assert stopped(dict(reason="stop",gross=4),p,100)
    assert not stopped(dict(reason="timeout"),p,100)


def test_calibration_counts_all_predictions_and_last_endpoint():
    rows = [dict(sample(i),logistic=dict(win=float(i),winRef=.5,keep=i==1)) for i in (0,1)]
    out = calibration(rows,"logistic","win")
    assert out["brier"]==out["ece"]==0
    assert out["reference"]==.25
    assert sum(b["n"] for b in out["bins"])==2
    assert summary(rows,"logistic")["n"]==1


def test_paired_draws_with_same_positions_and_empty_cash():
    rows = [dict(sample(i),boost=dict(keep=True)) for i in range(120)]
    values = bounds([dict(start=0,end=120*DAY,rows=rows)],"boost")
    assert values["all"]==0
    assert values["cash"]==values["relative"]==values["noBTC"]==60
