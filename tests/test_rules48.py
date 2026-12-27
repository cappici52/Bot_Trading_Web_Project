import pytest
from server.rules48 import walk, simulate, compare


def test_prior_stop_first_and_gap_open():
    hours = [(100,120,95,2)]
    price, peak, stop = walk("trailing",100,92,hours)
    assert price is None and peak==120 and stop==pytest.approx(110.4)
    assert walk("trailing",peak,stop,[(105,111,99,1)])[0]==105
    assert walk("atr",100,94,[(100,130,90,5)])[0]==94


def test_atr_cannot_loosen():
    assert walk("atr",100,94,[(100,102,95,10)])[2]==94
    assert walk("atr",100,94,[(100,102,95,1)])[2]==99


def day(a,b,up=True):
    return dict(open=a,end=b,combined=True,trend7=up,trend14=up,trend28=up,
                atr=1,hours=[(a,max(a,b),min(a,b),1)])


def test_exits_accounting_and_reset():
    rows = [day(100,110),day(110,105),day(105,120,False)]
    result = compare(rows)["stats"]
    fee = .0015
    assert result["trend7"]["net"] == pytest.approx(1.05*(1-fee)/(1+fee)-1)
    assert result["trend7"]["costs"] == pytest.approx(205*fee/(100*(1+fee)))
    assert result["passive"]["net"] == pytest.approx(1.2*(1-fee)/(1+fee)-1)
    assert result["atr"]["stops"]==1 and result["atr"]["trades"]==2
    assert result["trailing"]["stops"]==0
    assert simulate([rows[0],None,rows[2]],"passive")[0]["trades"]==2
    assert simulate(rows,"trend7")[1][0]==simulate(rows[:1],"trend7")[1][0]
    with pytest.raises(ValueError):
        compare([None])
