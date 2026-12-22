"""Purged, pooled horizon experiments. No model promotion or execution here."""
import json
import os
import time
from contextlib import closing

import numpy as np
import pandas as pd

from .engine import now_ms
from .horizon_history import archive, frame, widths, sample_count
from .horizons import ROOT, STYLES, SYMBOLS
from .runtime import execution_lock
from .walkforward import protective_exit


def features(bars, btc, style):
    if not bars.index.equals(btc.index):
        raise ValueError("Misaligned markets")
    close = bars.close
    diff = close.diff()
    previous = close.shift()
    tr = pd.concat([bars.high-bars.low,(bars.high-previous).abs(),(bars.low-previous).abs()],axis=1).max(axis=1)
    higher = close[(close.index+style.step)%(style.step*style.factor)==0]
    higher_gap = (higher.ewm(span=10,adjust=False).mean()/higher.ewm(span=30,adjust=False,min_periods=30).mean()-1)
    out = pd.DataFrame({f"r{k}":close.pct_change(k) for k in (1,3,6,24)})
    out["btc"] = btc.close.pct_change(6)
    out["trend"] = higher_gap.reindex(close.index,method="ffill")
    out["ema"] = close/close.ewm(span=20,adjust=False).mean()-1
    out["atr"] = tr.rolling(14).mean()/close
    out["vol"] = out.r1.rolling(24).std()
    out["rsi"] = diff.clip(lower=0).rolling(14).sum()/diff.abs().rolling(14).sum()
    out["volume"] = bars.volume/bars.volume.rolling(24).mean()
    out["support"] = close/bars.low.rolling(20).min()-1
    out["resistance"] = bars.high.rolling(20).max()/close-1
    return out.replace([np.inf,-np.inf],np.nan)


def labels(bars, style):
    cfg = style.settings()
    o,h,l = (bars[k].to_numpy() for k in ("open","high","low"))
    values = np.full(len(o),np.nan)
    for i in range(len(o)-style.bars-1):
        peak = o[i+1]
        entry = cfg.fill_price(peak,"BUY")
        sell = o[i+style.bars+1]
        for j in range(i+1,i+style.bars+1):
            exit_at = protective_exit(cfg,entry,peak,o[j],l[j],h[j])
            if exit_at:
                sell = exit_at[0]
                break
            peak = max(peak,h[j])
        price = cfg.fill_price(sell,"SELL")
        values[i] = (price-cfg.fee(price))/(entry+cfg.fee(entry))-1
    return values


def splits(style):
    # Last observation's outcome must finish strictly before the next split.
    cuts = [0,3000,3600,4200,4200+widths(style)[0],sample_count(style)]
    return [(a,b-style.bars-1) for a,b in zip(cuts,cuts[1:])]


def publish(path, payload):
    temp = path.with_suffix(f".{os.getpid()}.tmp")
    temp.write_text(json.dumps(payload,allow_nan=False),encoding="utf8")
    temp.replace(path)


def booster(x,y,stop,device):
    from lightgbm import LGBMClassifier, early_stopping
    model = LGBMClassifier(n_estimators=120,max_depth=3,num_leaves=7,n_jobs=1,reg_lambda=2,
                           learning_rate=.04,verbosity=-1,random_state=16,device_type=device,max_bin=63)
    model.fit(x,y,eval_X=stop[0],eval_y=stop[1],callbacks=[early_stopping(12,verbose=False)])
    return model.booster_


def benchmark(x,y,stop):
    from lightgbm.basic import LightGBMError
    times = {}
    for device in ("cpu","gpu"):
        try:
            samples = []
            for _ in range(2):
                start = time.perf_counter()
                booster(x,y,stop,device)
                samples.append(time.perf_counter()-start)
            times[device] = sum(samples)/len(samples)
        except (LightGBMError,OSError):
            times[device] = None
    return times


def score(y, prob, cutoff, style, trials):
    # Non-overlapping decisions within asset. Resample synchronized time blocks.
    stride = style.bars+1
    y,prob = y[::stride],prob[::stride]
    valid = np.isfinite(y) & np.isfinite(prob)
    trades = valid & (prob>=cutoff)
    pnl = y[trades]
    net = np.where(trades,y,0).sum(axis=1)
    excess = net-np.where(valid,y,0).sum(axis=1)
    count = trades.sum(axis=1)
    ci = None
    edge = None
    if len(pnl)>=30 and len(net)>=15:
        rng = np.random.default_rng(16)
        starts = rng.integers(0,len(net),(5000,(len(net)+2)//3))
        ix = ((starts[:,:,None]+np.arange(3))%len(net)).reshape(len(starts),-1)[:,:len(net)]
        means = net[ix].sum(axis=1)/np.maximum(1,count[ix].sum(axis=1))
        ci = (100*np.quantile(means,[.025,.975])).tolist()
        edge = float(100*np.quantile(excess[ix].mean(axis=1),.025/trials))
    mean = float(pnl.mean()*100) if len(pnl) else None
    return dict(count=len(pnl),mean=mean,ci=ci,edge=edge,stress=None if mean is None else mean-.2,
                passed=bool(ci and ci[0]>0 and edge>0 and mean>.2 and trials<=125))


def fit(frames, style, root, trials):
    from sklearn.linear_model import LogisticRegression
    from sklearn.preprocessing import StandardScaler
    fs = [features(f,frames[0],style) for f in frames]
    x = np.stack([f.to_numpy() for f in fs],axis=1)
    y = np.stack([labels(f,style) for f in frames],axis=1)
    train,early,cal,tune,test = splits(style)

    def sample(bounds,neutral=False):
        a,b = bounds
        good = np.isfinite(x[a:b]).all(axis=2)&np.isfinite(y[a:b])
        if neutral:
            good &= abs(y[a:b])>=.001
        data = x[a:b][good]
        target = (y[a:b][good]>0).astype(int)
        if len(data)<50 or len(np.unique(target))<2:
            raise ValueError("Insufficient classes")
        return data,target

    tx,ty = sample(train,True)
    stop = sample(early)
    cx,cy = sample(cal)
    scaler = StandardScaler().fit(tx)
    lr = LogisticRegression(C=.25,max_iter=300).fit(scaler.transform(tx),ty)
    bench = root/"benchmark.json"
    if not bench.exists():
        publish(bench,benchmark(tx,ty,stop))
    times = json.loads(bench.read_text())
    device = "gpu" if times["gpu"] and times["gpu"]<times["cpu"] else "cpu"
    tree = booster(tx,ty,stop,device)
    def raw(data):
        return [lr.decision_function(scaler.transform(data)),
                tree.predict(data,raw_score=True,num_threads=1)]
    calibrators = [LogisticRegression().fit(z[:,None],cy) for z in raw(cx)]

    def predict(bounds):
        a,b = bounds
        good = np.isfinite(x[a:b]).all(axis=2)
        results = {}
        for key,model,z in zip(("logistic","lightgbm"),calibrators,raw(x[a:b][good])):
            pred = np.full(good.shape,np.nan)
            pred[good] = model.predict_proba(z[:,None])[:,1]
            results[key] = pred
        results["ensemble"] = (results["logistic"]+results["lightgbm"])/2
        return results

    candidates = []
    for family,p in predict(tune).items():
        for cutoff in (.4,.5,.6):
            stats = score(y[slice(*tune)],p,cutoff,style,trials)
            candidates.append(dict(family=family,cutoff=cutoff,**stats))
    def rank(c):
        return (c["passed"],c["count"]>=30,c["mean"] if c["mean"] is not None else -999)
    chosen = max(candidates,key=rank)
    p = predict(test)[chosen["family"]]
    net = y[slice(*test)]
    result = score(net,p,chosen["cutoff"],style,trials)
    result["brier"] = float(np.nanmean((p-(net>0))**2))
    def weights(model):
        return [model.coef_[0].tolist(),float(model.intercept_[0])]
    artifact = dict(mean=scaler.mean_.tolist(),scale=scaler.scale_.tolist(),logistic=weights(lr),
                    tree=tree.model_to_string(),calibration=list(map(weights,calibrators)))
    report = dict(device=device,seconds=times,training=len(tx),trials=trials,validation=candidates,
                  family=chosen["family"],cutoff=chosen["cutoff"],test=result,
                  qualified=bool(chosen["passed"] and result["passed"]))
    return report,artifact


def train(root=ROOT):
    with execution_lock(root/"training"), closing(archive(root)) as db:
        db.execute("CREATE TABLE IF NOT EXISTS attempts(role TEXT,end INTEGER,PRIMARY KEY(role,end))")
        for role,style in list(STYLES.items())[:-1]:
            last = [db.execute("SELECT max(t) FROM bars WHERE interval=? AND symbol=?",
                               (style.interval,s)).fetchone()[0] for s in SYMBOLS]
            if None in last:
                continue
            end = min(last)+style.step
            prev,n = db.execute("SELECT max(end),count(*) FROM attempts WHERE role=?",(role,)).fetchone()
            if prev and end-prev < widths(style)[1]*style.step:
                continue
            try:
                frames = [frame(db,s,style,end,sample_count(style)) for s in SYMBOLS]
            except ValueError:
                # A historical gap may be filling while the live scanner catches up.
                continue
            with db:
                db.execute("INSERT INTO attempts VALUES(?,?)",(role,end))
            report,artifact = fit(frames,style,root,(n+1)*9)
            report.update(end=end,version=n+1,created=now_ms(),widths=widths(style))
            folder = root/role
            folder.mkdir(exist_ok=True)
            publish(folder/f"{end}.json",dict(report=report,model=artifact))
            publish(folder/"latest.json",report)
            print(role,report["family"],report["device"],report["test"],flush=True)


if __name__=="__main__":
    train()
