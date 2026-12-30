import json

import numpy as np
import pytest

from server import phase113 as study
from server.archive108 import TICKS as previous
from server.archive113 import TICKS, MONTHS
from server.phase108 import jan, DAY


def test_fixed_expansion_is_asset_disjoint():
    assert len(TICKS) == 100
    assert not set(TICKS) & set(previous)
    assert all(s.endswith("USDT") and 0 < t <= 1 for s, t in TICKS.items())
    assert len(MONTHS) == 43


def test_yearly_split_preserves_cutoffs_and_purge():
    def signal(t, x):
        return dict(kind="retest", market="up", start=t, end=t+DAY, x=[x])
    model = dict(mean=[0], sd=[1], coef=[1], intercept=0., cutoff=.5)
    models = {str(y): model for y in range(2023, 2026)}
    models["2024"] = dict(model, cutoff=.9)
    rows = [signal(jan(2023), 1), signal(jan(2024), 1), signal(jan(2025), -1),
            signal(jan(2024)-3*DAY, 2), signal(study.END-3*DAY, 2)]
    folds, years, rejected = study.split(rows, models)
    assert [y["signals"] for y in years] == [1, 1, 1]
    assert [y["kept"] for y in years] == [1, 0, 0]
    assert rejected == rows[1:3]
    assert folds[-1][1] == study.END


def test_no_fill_days_include_edges_and_duplicates():
    assert study.gaps([], 0, 5*DAY) == dict(activeDays=0, longestIdle=5)
    events = [dict(end=d) for d in [DAY, DAY, 4*DAY, 4*DAY+1]]
    assert study.gaps(events, 0, 8*DAY) == dict(activeDays=3, longestIdle=3)


def test_refuse_unverified_path_or_partial_cohort(tmp_path, monkeypatch):
    monkeypatch.setattr(study, "ROOT", tmp_path)
    monkeypatch.setattr(study, "TICKS", {"ZILUSDT": .000001})
    with pytest.raises(FileNotFoundError):
        study.load_inputs()
    np.savez(tmp_path/"ZILUSDT.npz", meta=json.dumps(dict(symbol="BTCUSDT", tick=.000001)))
    with pytest.raises(ValueError, match="Unexpected inputs"):
        study.load_inputs()
