import numpy as np
import pytest

from server import phase77
from server.patterns71 import net


def bars():
    return np.full((10081,4),100.)


def test_stop_excludes_same_minute_and_later_extremes():
    path = bars()
    path[0] = [100,180,80,170]
    path[1:]=200
    r = phase77.inspect_path(path,"stop5")
    assert r["minutes"]==0 and r["why"]=="stop"
    assert r["mfe"]==0 and r["mae"]==pytest.approx(-.05)
    assert r["best"] is None and not r["greenLoss"]
    assert r["day7"]==pytest.approx(net(1))
    assert r["early"]==pytest.approx(0)


def test_profit_requires_close_above_costs_and_gap_uses_open():
    path = bars()
    path[1]=[100,110,100,100.1]
    path[2]=[92,140,80,120]
    r = phase77.inspect_path(path,"stop5")
    assert r["sale"]==92 and r["mfe"]==pytest.approx(.1)
    assert r["best"]<0 and not r["greenLoss"]
    path[1,3]=102
    assert phase77.inspect_path(path,"stop5")["greenLoss"]


def test_fixed_deadline_and_earlier_exit_use_open_only():
    path = bars()
    path[60]=90
    path[1440]=110
    path[-1]=[98,300,5,250]
    r = phase77.inspect_path(path,"hold")
    assert r["mfe"]==pytest.approx(.1) and r["mae"]==pytest.approx(-.1)
    assert r["early"]==pytest.approx(net(.1)-net(-.02))
    assert r["delay"]==pytest.approx(net(98/90-1)-net(-.02))
    assert r["day7"]==r["net"]
    with pytest.raises(ValueError):
        phase77.inspect_path(path[:-1],"hold")


def test_delay_recomputes_stop_and_does_not_skip_early_losses():
    path = bars()
    path[1]=90
    path[60]=120
    r = phase77.inspect_path(path,"stop5")
    assert r["delay"]==pytest.approx(net(100/120-1)-net(90/100-1))


def test_changed_signal_window_rejected(monkeypatch):
    monkeypatch.setattr(phase77,"prepare",lambda *_:[])
    with pytest.raises(ValueError,match="Signal dates"):
        phase77.audit({},dict(start=0,end=1,rows=[dict(t=1,symbol="BTCUSDT")]))
