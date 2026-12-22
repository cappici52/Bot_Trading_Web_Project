from types import SimpleNamespace
from decimal import Decimal as D
from server.probes20 import Probe


def test_probe_latency_touch_through_and_gap():
    def event(at,ask):
        q = SimpleNamespace(bid=D(99),ask=D(ask),received_at=at,event_time=at,clock_offset_ms=0,sequence=at)
        return q,at,([(D(ask),D(3))],[(D(97),D(3))])
    p = Probe(event(0,100)[0],0)
    p.update(*event(249,98))
    assert not p.market and not p.crossed
    p.update(*event(300,99))
    assert p.market[100]["arrival"]==-100 and p.market[1000] is None and not p.crossed
    for t in range(1000,30001,1000):
        assert p.update(*event(t,98))=="wait"
    assert p.crossed=={100}
    assert p.update(*event(30001,98))=="complete"
    assert Probe(event(0,100)[0],0).update(*event(5500,100))=="gap"
