from decimal import Decimal
import pytest
from server.scalp33 import compare,measure,report,summarize


def sample(i,segment=0):
    return dict(book=.3,flow=.3,at=i*60000,segment=segment,mid=Decimal(100),
                sides=[[(Decimal("100.01"),Decimal(20))],[(Decimal("99.99"),Decimal(20))]])


def test_delay_gap_and_no_overlapping_positions():
    rows = [sample(i) for i in range(8)]
    rows[0]["sides"] = [[],[]]
    rows[6]["segment"] = rows[7]["segment"] = 1
    result = compare(rows,1000,1)
    assert result["both"]["n"]==2 and result["both"]["rejected"]==0
    assert result["all"]["gross"]==0 and result["both"]["net"] < -21
    rows[0]["flow"] = None
    assert compare(rows[:3],1000,1)["both"]["n"]==0
    assert compare(rows[:3],1000,1)["book"]["n"]==1
    assert compare(rows,10000,1)["both"]==dict(n=0,rejected=2)


def test_costs_and_depth():
    a,b = sample(0),sample(1)
    a["sides"][0] = [(Decimal("100.01"),Decimal(1)),(Decimal(102),Decimal(20))]
    small,big = (measure(a,b,n) for n in (100,1000))
    assert big["stress"]<big["net"]<big["book"]<small["book"]<0
    assert summarize([(1,small)],0)["ci"] is None
    assert summarize([(i*86400000,small) for i in range(5)],0)["ci"][1]==pytest.approx(small["net"])


def test_missing(tmp_path):
    r = report(tmp_path)
    assert not r["review"] and all(v is None for v in r["rows"].values())
    assert not list(tmp_path.iterdir())
