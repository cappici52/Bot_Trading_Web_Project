import numpy as np
import pandas as pd
import pytest

from server.meta_models import calibrated


def test_unseen_rows_do_not_change_training_or_calibration(monkeypatch):
    pytest.importorskip("sklearn")
    import server.meta_models as models
    monkeypatch.setattr(models,"FAMILIES",("logistic",))
    x = np.arange(360)
    df = pd.DataFrame(dict(a=x%13,b=np.cos(x),net=x%13-6+np.sin(x)))
    predict,_,devices = calibrated(df[:120],df[120:200],df[200:300],["a","b"],{"logistic":{"chosen":"cpu"}})
    before = predict(df[300:])["ensemble"]
    df.loc[340:,"a"] = 1000
    after = predict(df[300:])["ensemble"]
    assert devices=={"logistic":"cpu"}
    np.testing.assert_allclose(before[:40],after[:40])
    assert not np.allclose(before,after)
