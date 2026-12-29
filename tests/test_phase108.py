import json

import numpy as np
import pytest

from server import phase108 as study
from server.archive108 import FINAL, TICKS, MONTHS, PLAN, location
from server.phase107 import factor
from server.paths108 import BEGIN, END
from server.plans100 import DAY, M


def trade(t,kind="retest",market="up"):
    return dict(start=t,end=t+M,kind=kind,market=market,entry=100.,stop=95.,
                symbol="TEST",net=1.10*factor(-1,1)-factor(1,1),
                double=1.1*factor(-1,2)-factor(1,2),gross=.1,marks=np.array([110.]))


def test_disjoint_and_guarded_boundaries():
    assert len(study.DEV)==40 and len(set(FINAL))==10
    assert set(TICKS)==set(study.DEV).union(FINAL)
    assert set(study.DEV).isdisjoint(FINAL)
    assert MONTHS[0].year==2018 and END==1754006400000
    with pytest.raises(ValueError):
        location("BTCUSDT",MONTHS[-1]+MONTHS.freq)
    cut=study.jan(2024)
    rows=[trade(cut-3*DAY-1),trade(cut-3*DAY),trade(cut)]
    assert study.subset(rows,"btc",BEGIN,cut)==rows[:1]
    assert not study.subset([trade(cut,market="down")],"btc",BEGIN,END)


def test_scaled_cost_and_no_future_selection():
    cut=study.jan(2022)
    rows=[trade(cut-i*DAY) for i in range(4,36)]
    corr=study.correlations({"TEST":{str(cut-DAY):100.}})
    result=study.rank(rows,corr,cut)
    assert result==study.rank(rows+[trade(cut,"break")],corr,cut)
    assert result[0]["n"]==32
    tests=study.sensitivity(rows,corr,cut-40*DAY,cut)
    assert [r["scale"] for r in tests]==[1,1.5,2,3]
    assert all(a["net"]>b["net"] for a,b in zip(tests,tests[1:]))
    score,daily=study.evaluate(rows,corr,cut-40*DAY,cut)
    assert np.prod(1+daily)-1==pytest.approx(score["net"])


def test_block_bootstrap_reproducible():
    r=np.array([.01,-.02,.03,.01,0.,0.,-.015]*3)
    assert study.bootstrap(r)==study.bootstrap(r)
    assert study.bootstrap(np.zeros(10))==dict(quantiles=[0.,0.,0.],losing=0.,dd95=0.)


def test_lock_refuses_changed_selection_and_reuses_result(tmp_path,monkeypatch):
    monkeypatch.setattr(study,"ROOT",tmp_path)
    dev=dict(winner="btc",ranking=[])
    saved=dict(selection=dict(plan=PLAN,**dev),results=[])
    (tmp_path/"final.json").write_text(json.dumps(saved))
    assert study.final_test(dev)==saved
    with pytest.raises(ValueError):
        study.final_test(dict(dev,winner="break"))
