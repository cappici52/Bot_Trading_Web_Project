import pytest
from server import phase64 as study
from server.filters64 import flags


def sample(key):
    start,_,assets,_ = study.window(key)
    return [dict(t=start+i*study.DAY, symbol=assets[i%6], state="up" if i%2 else "flat",
                 accept=flags("up" if i%2 else "flat",30,.03,.02),
                 normal=.03 if i%2 else -.01,stress=.02 if i%2 else -.02)
            for i in range(120)]


def test_matched_cash_and_paired_gates():
    p=study.evaluate("second",sample("second"),{})
    btc=p["scores"]["btc"]
    assert btc["n"]==60 and btc["opportunities"]==120
    assert btc["trade"]==pytest.approx(.03) and btc["net"]==pytest.approx(.015)
    assert btc["stress"]==pytest.approx(.01)
    assert btc["edge"]>0 and not btc["failed"]
    assert p["scores"]["adx"]["failed"] and p["scores"]["adx"]["edge"]==0
    assert p["states"]["down"]["all"]["net"] is None
    assert p["states"]["flat"]["btc"]["trade"] is None
    assert p["states"]["flat"]["btc"]["net"]==0
    assert study.bootstrap(study.np.array([0]),120)(study.np.array([.1])) is None


def test_cached_report_requires_both_panels(tmp_path,monkeypatch):
    monkeypatch.setattr(study,"ROOT",tmp_path)
    monkeypatch.setattr(study,"FILE",tmp_path/"report.json")
    monkeypatch.setattr(study,"register",lambda:None)
    with pytest.raises(FileNotFoundError):
        study.report()
    assert not list(tmp_path.iterdir())
    (tmp_path/"protocol.json").write_text(study.RAW)
    calls=[]
    def panel(key):
        calls.append(key)
        return sample(key),{}
    monkeypatch.setattr(study,"panel",panel)
    result=study.run()
    assert "btc" in result["passed"]
    result["panels"]["first"]["scores"]["btc"]["failed"]=["cash"]
    assert "btc" not in study.passed(result["panels"])
    study.run()
    assert calls==["first","second"]
    study.atomic(study.FILE,result)
    with pytest.raises(ValueError):
        study.report()
