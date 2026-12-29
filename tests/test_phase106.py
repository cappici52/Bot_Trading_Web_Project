from datetime import datetime, timezone

import pytest

from server.phase106 import diagnose, risk


def row(year,month,coin,regime,net):
    start=int(datetime(year,month,1,tzinfo=timezone.utc).timestamp()*1000)
    return dict(start=start,end=start+1000,symbol=coin,market=regime,gross=net+.003,net=net)


def test_effects_reconcile_and_partial_year_is_separate():
    x=diagnose([row(2024,7,"B","range",-.02),row(2024,9,"A","strong",.06),
                row(2025,1,"B","up",.01)])
    assert x["years"]["2024 H7"]["net"]==-.02
    assert x["years"]["2024"]["net"]==pytest.approx(.02)
    for v in x["years"].values():
        assert sum(v["contribution"].values())==pytest.approx(v["net"])
    assert sum(v["contribution"] for v in x["coins"].values())==pytest.approx(x["overall"]["net"])


def test_losses_ordered_by_exit_and_removal_never_invents_trades():
    rows=[row(2024,i,"A","range",v) for i,v in enumerate([-.01,.05,-.02,0.],1)]
    rows[1]["end"]=rows[-1]["end"]+1
    x=risk(rows[::-1])
    assert x["longest"]==2
    assert x["without"]["1"]==pytest.approx(-.01)
    assert x["without"]["5"] is None and x["removeToZero"]==1
    assert risk(rows[:1])["removeToZero"]==0
