import numpy as np
import pytest
from server import phase58 as study


def test_compounded_contributions_and_omitted_cash():
    matrix = np.array([[.1, 0], [0, .1], [-.02, 0]])
    coins = study.concentration(matrix, ["a", "b"], 0)
    assert coins["names"] == ["b", "a"]
    assert coins["withoutOne"] == pytest.approx(1.1*.98-1)
    assert coins["withoutThree"] == 0
    weeks = study.concentration(matrix, ["a", "b", "c"], 1)
    assert weeks["names"] == ["b", "a"]
    assert weeks["withoutThree"] == pytest.approx(-.02)
    assert study.concentration(-abs(matrix), ["a","b"], 0)["share"] is None


def test_filters_and_baseline_mismatch():
    assets, start, end = study.WINDOWS["early"]
    t = int(study.schedule(start,end)[0])
    rows = [dict(entry=t, symbol=assets[i], x={k: i for k in study.FEATURES},
                 y=dict(win=i, net=.2*i-.1, stress=.2*i-.11)) for i in range(2)]
    base, _ = study.metrics(rows, [t], assets)
    p = study.panel("early", rows, base)
    assert p["filters"]["pause"]["wins"] == 0
    assert p["filters"]["bounce"]["net"] == pytest.approx(.1/len(assets))
    assert p["profiles"]["1"]["falling"] == 1
    with pytest.raises(ValueError):
        study.panel("early", rows, dict(base, n=10))


def test_missing_or_modified_dataset(tmp_path, monkeypatch):
    monkeypatch.setattr(study, "ROOT", tmp_path)
    monkeypatch.setattr(study, "FILE", tmp_path/"results.json")
    monkeypatch.setattr(study, "DATA", tmp_path/"samples.json")
    with pytest.raises(FileNotFoundError):
        study.report()
    assert not list(tmp_path.iterdir())
    (tmp_path/"protocol.json").write_text(study.RAW)
    study.atomic(study.FILE, dict(id=study.ID, digest="changed"))
    study.atomic(study.DATA, {})
    with pytest.raises(ValueError):
        study.report()
