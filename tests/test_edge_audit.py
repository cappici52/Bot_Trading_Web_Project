import pandas as pd
import pytest

from server.edge_audit import diagnose, summarize
from server.edge_history import END, schedule, verify_cutoff
from server.horizons import STYLES
import sqlite3


def test_protected_period_rejected(tmp_path):
    assert max(start for start,_ in schedule())<END
    with sqlite3.connect(tmp_path/"sealed.sqlite3") as db:
        db.executescript("CREATE TABLE tests(start);INSERT INTO tests VALUES(1)")
    with pytest.raises(ValueError):
        verify_cutoff(tmp_path)


def test_excursions_cannot_see_exit_high():
    s = STYLES["A"]
    bars = pd.DataFrame(dict(open=100.,high=101.,low=99.,close=100.),index=[i*s.step for i in range(32)])
    bars.iloc[25,1]=999.
    trades = pd.DataFrame([dict(index=22,symbol="BTCUSDT",exit=25*s.step,reason="stop",net=-.008)])
    stats = summarize(pd.DataFrame(diagnose(trades,bars,s)))
    assert stats["mfe"]==pytest.approx(1)
    assert stats["mae"]==pytest.approx(-1)
    assert stats["gross"]>stats["net"]
