import sqlite3
import pytest

from server import archive81, phase81, phase79
from server.exits73 import DAY


def test_selection_cannot_use_training_assets_future_or_incomplete_history(monkeypatch):
    db = sqlite3.connect(":memory:")
    db.execute("CREATE TABLE bars(s TEXT,t INTEGER,v REAL)")
    monkeypatch.setattr(archive81,"SIZE",2)
    for s,days,volume in [("BTCUSDT",30,100),("ETHUSDT",30,99),("SOLUSDT",30,98),
                          ("DOGEUSDT",29,90),("XRPUSDT",30,12),("ADAUSDT",30,12),
                          ("BNBUSDT",30,9)]:
        db.executemany("INSERT INTO bars VALUES(?,?,?)",
                       [(s,i*DAY,volume*1e6) for i in range(days)])
    db.execute("INSERT INTO bars VALUES(?,?,?)",("BNBUSDT",30*DAY,1e12))
    assert archive81.select(db,30*DAY)==[["ADAUSDT",12e6],["XRPUSDT",12e6]]
    db.execute("DELETE FROM bars WHERE s='ADAUSDT'")
    with pytest.raises(ValueError,match="Insufficient"):
        archive81.select(db,30*DAY)
    db.close()


def test_training_and_evaluation_cannot_cross():
    with pytest.raises(ValueError,match="Test symbol"):
        phase81.source_models(dict(plan=phase79.PLAN,panels=dict(
            train=dict(rows=[]),dev=dict(rows=[dict(symbol="BNBUSDT")]))))
    with pytest.raises(ValueError,match="Training asset"):
        phase81.sleeve("BTCUSDT",None,None,0,0,None)


def test_equal_capital_aggregates_before_drawdown_and_counts_dates_once():
    def part(curve,actual):
        row = dict(t=DAY,net=actual,fixed=actual,fixedKeep=True)
        return dict(rows=[row],scores=dict(fixed=dict(curve=curve,stress=curve,
                                                    net=actual,cost=10)))
    parts = [part([10000,12000,11500],.15),part([10000,8000,9500],-.05)]
    result,curve = phase81.combine(parts,"fixed")
    assert curve.tolist()==[10000,10000,10500]
    assert result["cost"]==10 and result["dd"]==0
    assert result["n"]==2 and result["dates"]==1
    assert result["net"]==pytest.approx(.05)
    assert result["auc"]==1 and result["big"]==1


def test_transfer_requires_both_periods_for_each_model():
    def panel(failed):
        return dict(scores=dict(fixed=dict(failed=failed),walk=dict(failed=[])))
    assert phase81.verdict(dict(first=panel([]),second=panel(["edge"])))==dict(fixed=False,walk=True)
