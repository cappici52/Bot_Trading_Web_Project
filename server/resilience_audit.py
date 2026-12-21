"""Historical sensitivity analysis only. No strategy selection or order submission."""
import json
import math
from time import time

import numpy as np
import pandas as pd

from .allocation_audit import WEIGHTS, match, regimes, replay, summarize
from .entry_audit import load_window
from .market_data.binance import SYMBOLS
from .model_experiment import WORKSPACE, cost_stress, journal
from .models import Settings
from .research_history import HOUR, day_start
from .runtime import execution_lock

DAY = 6
START, END = day_start("2021-01-01"), day_start("2026-10-01")
OUTPUT = WORKSPACE / "phase14-resilience.json"
FILES = (
    ("phase13-binance.json", "2020-11-01", "2022-01-01"),
    ("phase14-2022-01-01.json", "2022-01-01", "2024-01-01"),
    ("phase14-2024-01-01.json", "2024-01-01", "2025-01-01"),
    ("phase14-2025-01-01.json", "2025-01-01", "2026-10-01"),
)


def load_panel(root):
    frames, hashes = [], []
    for name, start, end in FILES:
        part, digest = load_window(root/name, day_start(start), day_start(end), timeframe="4h")
        frames.append(part)
        hashes.append(digest)
    panel = {s:pd.concat([f[s][["time","open","close"]] for f in frames], ignore_index=True) for s in SYMBOLS}
    expected = np.arange(day_start(FILES[0][1]), END, 4*HOUR)
    if any(not np.array_equal(f.time, expected) for f in panel.values()):
        raise ValueError("Missing or overlapping market history")
    return panel, hashes


def windows(origin):
    for year in range(2021, 2027):
        start = day_start(f"{year}-01-01")
        end = min(END, day_start(f"{year+1}-01-01"))
        edges = np.linspace((start-origin)//(24*HOUR), (end-origin)//(24*HOUR),
                            7 if year < 2026 else 6, dtype=int)*DAY
        for a,b in zip(edges[:-1],edges[1:],strict=True):
            yield year,int(a),int(b)


def simulate(changes, paths=10_000):
    """Bootstrap entire weeks of net portfolio log returns, never prices."""
    rng = np.random.default_rng(1401)
    width = 7*DAY
    if len(changes) < width or len(changes)%DAY or not np.isfinite(changes).all():
        raise ValueError("Expected complete days of net returns")
    terminal, worst = np.empty(paths), np.empty(paths)
    for i in range(0,paths,100):
        n = min(100, paths-i)
        starts = rng.integers(0,len(changes)//DAY-6,size=(n,53,1))*DAY
        indices = (starts+np.arange(width)).reshape(n,-1)[:,:365*DAY]
        curve = np.cumsum(changes[indices], axis=1)
        peaks = np.maximum(0,np.maximum.accumulate(curve,axis=1))
        worst[i:i+n] = -100*np.expm1(np.min(curve-peaks,axis=1))
        terminal[i:i+n] = 100*np.expm1(curve[:,-1])
    return dict(paths=paths, loss=float(100*np.mean(terminal<0)), severe=float(100*np.mean(worst>=30)),
                drawdown95=float(np.percentile(worst,95)), percentiles=np.percentile(terminal,[5,50,95]).tolist())


def evaluate(frames, paths=10_000):
    btc = frames["BTCUSDT"]
    states = regimes(btc,DAY)
    prices = np.stack([frames[s][["open","close"]].to_numpy() for s in SYMBOLS],axis=1)
    spans = list(windows(int(btc.time.iloc[0])))
    first = spans[0][1]
    if first < 60*DAY or spans[-1][2] != len(states):
        raise ValueError("Unexpected evaluation boundaries")
    config = Settings()
    weights = [match(prices[a-30*DAY:a],states[a-30*DAY:a],config,DAY) for _,a,_ in spans]
    observed = states[first:]
    report = dict(start=START,end=END,days={k:int(np.sum(observed==k)//DAY) for k in WEIGHTS})
    for case, params in (("normal",config), ("stress",cost_stress(config))):
        rows = {"active":[], "passive":[]}
        excluded = {s:[] for s in SYMBOLS}
        for (_,a,b), weight in zip(spans,weights,strict=True):
            for name, fixed in (("active",None),("passive",weight)):
                rows[name].append(replay(prices[a:b],states[a:b],params,fixed,bars_per_day=DAY))
            for index,s in enumerate(SYMBOLS):
                pair = np.delete(prices[a:b],index,axis=1)
                excluded[s].append(replay(pair,states[a:b],params,bars_per_day=DAY)[0])
        result = {key:summarize(group,observed,DAY) for key,group in rows.items()}
        changes = np.concatenate([r[0] for r in rows["active"]])
        result["risk"] = simulate(changes,paths)
        result["years"] = []
        for year in sorted({y for y,_,_ in spans}):
            ids = [i for i,(y,_,_) in enumerate(spans) if y==year]
            subset = states[spans[ids[0]][1]:spans[ids[-1]][2]]
            annual = {name:summarize([group[i] for i in ids],subset,DAY) for name,group in rows.items()}
            result["years"].append(dict(year=year,**annual))
        pnl = np.sum([m["asset_pnl"] for _,m in rows["active"]],axis=0)
        result["assets"] = {s:dict(pnl=float(pnl[i]),without=100*math.expm1(np.concatenate(excluded[s]).sum()))
                            for i,s in enumerate(SYMBOLS)}
        result["after2021"] = 100*math.expm1(changes[365*DAY:].sum())
        report[case] = result
    return report


def run():
    with execution_lock(WORKSPACE/"study.sqlite3"):
        if OUTPUT.exists():
            raise FileExistsError("Use the saved Phase 14 report")
        if END > time()*1000:
            raise ValueError("Expected closed candles")
        ledger = WORKSPACE/"attempts.jsonl"
        events = [json.loads(line) for line in ledger.read_text(encoding="utf8").splitlines()] if ledger.exists() else []
        if any(e.get("phase")=="phase14" or (e["event"]=="holdout_opened" and
               e["start"]<END and e["end"]>day_start(FILES[0][1])) for e in events):
            raise ValueError("Already evaluated or overlapping a reserved holdout")
        frames,hashes = load_panel(WORKSPACE.parent)
        journal(WORKSPACE,"validation_started",phase="phase14",start=START,end=END,
                trials=4,data_sha256=hashes)
        report = evaluate(frames)
        with OUTPUT.open("x",encoding="utf8") as file:
            json.dump(report,file,allow_nan=False,indent=2)
        print(OUTPUT)


if __name__ == "__main__":
    run()
