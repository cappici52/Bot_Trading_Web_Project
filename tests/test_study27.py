import numpy as np
import pytest
import server.study27 as lab


def test_adjustment():
    assert lab.lower(np.full(127,.01))==pytest.approx(.01)
    # Every four-week block cancels perfectly for alternating signs.
    assert lab.lower(np.array([-.1,.1]*63))==0
    assert lab.lower(np.array([-.1]*63+[.1]*63))<0


def test_cache(monkeypatch,tmp_path):
    monkeypatch.setattr(lab,"ROOT",tmp_path)
    monkeypatch.setattr(lab,"REPORT",tmp_path/"study.json")
    monkeypatch.setattr(lab,"download",lambda:pytest.fail("holdout reopened"))
    lab.atomic(lab.REPORT,{"passed":[]})
    assert lab.run()=={"passed":[]}
