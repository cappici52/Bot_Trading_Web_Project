import numpy as np
import pandas as pd
from server.learning59 import (calendar, weights, fit, FEATURES, select, DAY, HELD, POOL)


def test_split_and_embargo():
    assert not set(HELD) & set(POOL)
    for a, b in [("train", "validation"), ("validation", "test")]:
        assert calendar(a)[-1]+14*DAY < calendar(b)[0]-DAY


def test_week_weights_and_selection():
    x = pd.DataFrame(dict(entry=[1, 1, 1, 2]))
    w = weights(x)
    assert w[:3].sum() == w[3]
    assert select(x.assign(net=.1), np.ones(4)) is None
    v = pd.DataFrame(dict(entry=np.arange(60)//6, net=[.1]*30+[-.1]*30))
    assert select(v, np.array([.51]*30+[.41]*30)) == .5


def test_scaler_and_models_only_fit_training():
    x = pd.DataFrame({k: np.arange(120)%7 for k in FEATURES})
    x = x.assign(win=np.arange(120)%2, entry=np.arange(120)//4, net=.01)
    valid = x.copy()
    valid["week"] += 500
    a = fit(x, valid)
    b = fit(x, x)
    assert np.allclose(a["logistic"][0][0].mean_, x[list(FEATURES)].mean())
    for k in a:
        assert np.allclose(a[k][0].predict_proba(x[list(FEATURES)]),
                           b[k][0].predict_proba(x[list(FEATURES)]))
