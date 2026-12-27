import pytest
from itertools import product
from server.rules50 import CAPITAL, adjust, compare, regime, simulate


def day(bits="111",start=100,end=100):
    flags = {f"trend{n}":v=="1" for n,v in zip((7,14,28),bits)}
    return dict(**flags,combined=flags["trend7"],open=start,end=end)


def test_all_sign_patterns():
    assert [regime(day("".join(b))) for b in product("01",repeat=3)] == [
        "down","sideways","sideways","fading","recovery","fading","recovery","strong"]


def test_rebalance_after_fee_and_emergency_cash():
    for cash,qty,goal,target in [(1000,0,1,.25),(100,9,.4,.65),(0,10,0,0),(500,5,.53,.5)]:
        c,q,fee = adjust(cash,qty,100,goal,.0015)
        assert min(c,q)>=0
        assert c+q*100+fee==pytest.approx(1000)
        assert q*100/(c+q*100)==pytest.approx(target)
        assert fee==pytest.approx(abs(q-qty)*100*.0015)


def test_costs_and_gaps():
    rows = [day()]*5+[day("000"),None,day()]
    series,stats = simulate(rows,.0015)
    assert [s["weight"] for s in series if s]==pytest.approx([.25,.5,.75,1,1,0,.25])
    assert stats["trades"]==7
    assert stats["net"]==pytest.approx(-stats["costs"]/CAPITAL)
    assert series[4]["cost"]==0
    assert series[6] is None


def test_no_future_price_in_target_and_no_rolling_gap():
    a = simulate([day(),day()],.0015)[0][0]
    b = simulate([day(end=50),day("000",50,30)],.0015)[0][0]
    assert a["weight"]==b["weight"] and a["change"]==b["change"]
    result = compare([day()]*20+[None]+[day()]*30)
    stats = result["stats"]["dynamic"]
    assert result["n"]==50 and result["groups"]["strong"]["n"]==50
    assert stats["stress"] < stats["net"] < 0
    assert stats["worst"]==pytest.approx(simulate([day()]*30,.0015)[1]["net"])
    assert compare([day()]*20+[None]+[day()]*20)["stats"]["dynamic"]["worst"] is None
