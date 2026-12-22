"""Small CPU/GPU classifiers. Training, stopping and calibration are strictly ordered."""
import json
import sys
import time

import numpy as np

from .meta_history import ROOT, atomic

FAMILIES = ("logistic","lightgbm","forest","xgboost","catboost")
if (ROOT/"packages").is_dir():
    sys.path.insert(0,str(ROOT/"packages"))


def classifier(name, device, x, y, stop):
    z,t = stop
    if name=="logistic":
        from sklearn.linear_model import LogisticRegression
        return LogisticRegression(C=.1,max_iter=250).fit(x,y)
    if name=="forest":
        from sklearn.ensemble import RandomForestClassifier
        return RandomForestClassifier(n_estimators=70,max_depth=5,min_samples_leaf=20,
                                      random_state=17,n_jobs=2).fit(x,y)
    if name=="lightgbm":
        from .horizon_models import booster
        return booster(x,y,stop,device)
    if name=="xgboost":
        from xgboost import XGBClassifier
        model = XGBClassifier(n_estimators=100,max_depth=3,learning_rate=.06,reg_lambda=2,
                              tree_method="hist",early_stopping_rounds=12,n_jobs=2,
                              device="cuda" if device=="gpu" else "cpu",random_state=17)
        model.fit(x,y,eval_set=[(z,t)],verbose=False)
        actual = json.loads(model.get_booster().save_config())["learner"]["generic_param"]["device"]
        if device=="gpu" and not actual.startswith("cuda"):
            raise RuntimeError("CUDA unavailable")
        return model
    if name=="catboost":
        from catboost import CatBoostClassifier
        model = CatBoostClassifier(iterations=100,depth=4,learning_rate=.06,thread_count=2,
                                   random_seed=17,allow_writing_files=False,verbose=False,
                                   task_type=device.upper(),gpu_ram_part=.15,devices="0" if device=="gpu" else None)
        return model.fit(x,y,eval_set=(z,t),early_stopping_rounds=12)
    raise ValueError(name)


def benchmark(root,x,y,stop):
    path = root/"hardware.json"
    if path.exists():
        return json.loads(path.read_text())
    results = {}
    for name in FAMILIES:
        row = {}
        for device in (["cpu"] if name in ("logistic","forest") else ["cpu","gpu"]):
            try:
                # Exclude import costs. Compare repeated fits of the same training period.
                classifier(name,device,x,y,stop)
                start = time.perf_counter()
                for _ in range(2):
                    classifier(name,device,x,y,stop)
                row[device] = (time.perf_counter()-start)/2
            except Exception as exc:
                if device=="cpu":
                    raise
                row[device] = None
                row["error"] = type(exc).__name__
        row["chosen"] = "gpu" if row.get("gpu") and row["gpu"]<row["cpu"] else "cpu"
        results[name] = row
    atomic(path,results)
    return results


def matrix(frame, columns):
    return frame[columns].to_numpy(),(frame.net.to_numpy()>0).astype(int)


def calibrated(train,stop,cal,columns,hardware):
    from sklearn.linear_model import LogisticRegression
    from sklearn.preprocessing import StandardScaler
    x,y = matrix(train,columns)
    sx,sy = matrix(stop,columns)
    cx,cy = matrix(cal,columns)
    if any(len(target)<30 or len(np.unique(target))<2 for target in (y,sy,cy)):
        raise ValueError("Too few independent classes for calibration")
    scale = StandardScaler().fit(x)
    x = scale.transform(x)
    models,adjust,importance,devices = {},{},{},{}
    def raw(name,data):
        m = models[name]
        if name=="lightgbm":
            return m.predict(data,num_threads=1)
        return m.predict_proba(data)[:,1]

    for name in FAMILIES:
        device = hardware[name]["chosen"]
        try:
            m = classifier(name,device,x,y,(scale.transform(sx),sy))
        except Exception:
            if device!="gpu":
                raise
            device = "cpu"
            m = classifier(name,device,x,y,(scale.transform(sx),sy))
        if name=="xgboost" and device=="gpu":
            # Prediction inputs are NumPy arrays in host memory.
            m.set_params(device="cpu")
        models[name],devices[name] = m,device
        p = raw(name,scale.transform(cx))
        adjust[name] = LogisticRegression(C=10).fit(p[:,None],cy)
        if name=="logistic":
            weights = np.abs(m.coef_[0])
        elif name=="lightgbm":
            weights = m.feature_importance(importance_type="gain")
        else:
            weights = m.feature_importances_
        importance[name] = weights/max(1e-10,weights.sum())
    importance["ensemble"] = np.mean(list(importance.values()),axis=0)
    top = {k:[columns[i] for i in np.argsort(-w)[:5] if w[i]>0] for k,w in importance.items()}

    def predict(frame):
        data = scale.transform(frame[columns].to_numpy())
        result = {name:adjust[name].predict_proba(raw(name,data)[:,None])[:,1] for name in FAMILIES}
        result["ensemble"] = np.mean(list(result.values()),axis=0)
        return result
    return predict,top,devices
