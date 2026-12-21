"""Costs and timing of completed trades. No execution or promotion path."""
import argparse
import json
import math
from collections import defaultdict
from contextlib import closing
from decimal import Decimal

import numpy as np

from .decisions import decide
from .model_experiment import WORKSPACE, cost_stress, excess_lower_bound, journal, load_frames
from .models import Settings
from .paper.ledger import amount
from .research_history import HOUR, day_start
from .runtime import execution_lock
from .strategy_audit import efficiency_actions, entry_actions
from .strategy_forward import open_readonly
from .walkforward import score

RULES = ("original", "delay", "tight", "wide", "trend", "trend_cooldown", "trend_cooldown_and_cost_floor")
HISTORY = WORKSPACE.parent / "ml-binance-2026.json"
OUTPUT = WORKSPACE / "loss-audit.json"


def totals(rows):
    result = {key:math.fsum(r[key] for r in rows) for key in ("gross","fees","friction","net")}
    return dict(result, count=len(rows), wins=sum(r["net"]>0 for r in rows),
                flipped=sum(r["gross"]>0 and r["net"]<=0 for r in rows),
                mean=result["net"]/len(rows) if rows else None)


def breakdown(rows):
    groups = {}
    for row in rows:
        hour = (row["entry"]//HOUR+7)%24
        row["session"] = f"{hour//6*6:02d}:00–{hour//6*6+5:02d}:59"
        minutes = (row["exit"]-row["entry"])/60000
        row["duration"] = "< 1h" if minutes<60 else "1–6h" if minutes<360 else "≥ 6h"
    for key in ("symbol","reason","regime","session","duration"):
        buckets = defaultdict(list)
        for row in rows:
            buckets[row[key]].append(row)
        groups[key] = [{"name":name,**totals(items)} for name,items in sorted(buckets.items())]
    return {"total":totals(rows),"groups":groups}


def live_report(path):
    # Reassemble one round trip even for partial fills. Only use midpoint evidence
    # from the actual fill quotes. Never estimate a missing side from a candle.
    positions, rows = {}, []
    with closing(open_readonly(path)) as db:
        for fill in db.execute("""SELECT f.*,q.bid,q.ask FROM paper_fills f
            LEFT JOIN study_quotes q ON q.fill_id=f.id AND q.order_id=f.order_id ORDER BY f.id"""):
            s = fill["symbol"]
            buy = fill["side"]=="BUY"
            trade = positions.setdefault(s,dict(symbol=s,entry=fill["time"],regime=fill["reason"],
                                                held=0,net=0,fees=0,gross=Decimal(0)))
            if fill["bid"] is None or fill["ask"] is None or (not buy and fill["pnl"] is None):
                raise ValueError("Missing fill evidence")
            change = fill["quantity"] if buy else -fill["quantity"]
            trade["held"] += change
            trade["gross"] -= amount(change)*(Decimal(fill["bid"])+Decimal(fill["ask"]))/2
            trade["fees"] += fill["fee"]
            trade["net"] += fill["pnl"] or 0
            if not trade["held"]:
                net, fees = amount(trade["net"]), amount(trade["fees"])
                reason = fill["reason"]
                if reason not in {"Stop loss","Take profit","Trailing stop"}:
                    reason = "Strategy signal"
                trade.update(exit=fill["time"],reason=reason,net=float(net),fees=float(fees),
                             friction=float(trade["gross"]-fees-net),gross=float(trade["gross"]))
                rows.append(positions.pop(s))
    return {**breakdown(rows),"open":len(positions)}


def closed_rows(symbol, frame, report, settings):
    times = frame.time.to_numpy()
    for i,trade in enumerate(report["trades"]):
        buy,sell = report["fills"][2*i:2*i+2]
        entry,exit_at = np.searchsorted(times,[trade["entry_time"],trade["exit_time"]])
        signal = entry-1-int(settings.latency_ms>0)
        reason = trade["exit_reason"]
        if reason=="Protective stop":
            peak = max([buy["base_price"], *frame.high.iloc[entry:exit_at].tolist()])
            floor,_,trailing = settings.exit_levels(buy["price"],peak)
            reason = "Trailing stop" if trailing and trailing>floor else "Stop loss"
        yield dict(symbol=symbol, entry=int(trade["entry_time"]), exit=int(trade["exit_time"]),
                   regime="Trending" if frame.adx.iloc[signal]>=25 else "Ranging",reason=reason,
                   gross=(sell["base_price"]-buy["base_price"])*trade["quantity"],
                   fees=buy["fee"]+sell["fee"],friction=buy["friction"]+sell["friction"],net=trade["net_pnl"])


def variants(frame, settings):
    actions = [decide(row,settings.strategy)[0] for row in frame.itertuples()]
    delayed = ["SELL" if side=="SELL" else "BUY" if i and actions[i-1]=="BUY" else "HOLD"
               for i,side in enumerate(actions)]
    return {"original":actions,"delay":delayed,"tight":actions,"wide":actions,
            "trend":entry_actions(frame,actions,"trend"),
            **{key:efficiency_actions(frame,actions,key,settings) for key in RULES[-2:]}}


def replay(frames, trials):
    settings = Settings()
    times = next(iter(frames.values())).time
    edges = np.linspace(len(times)//2,len(times),4,dtype=int)
    actions = {s:variants(f,settings) for s,f in frames.items()}
    runs = []
    reference = {}
    for key in RULES:
        distance = {"tight":1.5,"wide":3.0}.get(key,2.0)
        config = settings.model_copy(update={"stop_loss_pct":distance,"trailing_stop_pct":distance})
        run = {"rule":key}
        for label,params in (("normal",config),("stress",cost_stress(config))):
            trades, folds, drawdowns = [],[],[]
            for a,b in zip(edges[:-1],edges[1:],strict=True):
                returns = []
                for s,frame in frames.items():
                    result = score(frame,actions[s][key],int(a),int(b),params,"USDT","1h")
                    trades.extend(closed_rows(s,frame,result,params))
                    drawdowns.append(result["max_drawdown_pct"])
                    curve = [params.usdt_capital,*(p["equity"] for p in result["curve"])]
                    returns.append(np.diff(np.log(curve)))
                folds.append(np.mean(returns,axis=0))
            if key=="original":
                reference[label] = folds
            diff = [x-y for x,y in zip(folds,reference[label],strict=True)]
            run[label] = dict(net_pct=100*math.expm1(sum(x.sum() for x in folds)),
                              worst=max(drawdowns),closed=len(trades),
                              better=sum(int(x.sum()>0) for x in diff),
                              lower=excess_lower_bound(diff,2*trials) if key!="original" else None)
            if label=="normal":
                run["results"] = breakdown(trades)
        runs.append(run)
    return dict(start=int(times.iloc[edges[0]]),end=int(times.iloc[-1])+HOUR,trials=trials,runs=runs)


def run():
    cutoff = day_start("2026-10-01")
    frames,digest = load_frames(HISTORY)
    training = {s:f.loc[f.time<cutoff].copy() for s,f in frames.items()}
    if any(len(f)<1500 or f.time.iloc[-1]+HOUR!=cutoff for f in training.values()):
        raise ValueError("Incomplete validation window")
    with execution_lock(WORKSPACE/"study.sqlite3"):
        if OUTPUT.exists():
            raise FileExistsError("Validation already saved")
        ledger = WORKSPACE/"attempts.jsonl"
        events = [json.loads(line) for line in ledger.read_text(encoding="utf8").splitlines()] if ledger.exists() else []
        if any(e["event"]=="holdout_opened" and e["start"]<cutoff and e["end"]>next(iter(training.values())).time.iloc[0]
               for e in events):
            raise ValueError("Previously opened holdout")
        count = len(RULES)-1
        journal(WORKSPACE,"validation_started",phase="loss_audit",trials=count,data_sha256=digest,end=cutoff)
        result = replay(training,count+sum(e.get("trials",0) for e in events))
        with OUTPUT.open("x",encoding="utf8") as file:
            json.dump(dict(result,data_sha256=digest),file,allow_nan=False,indent=2)
    print(OUTPUT)


if __name__=="__main__":
    argparse.ArgumentParser(description="Run the fixed local hourly loss audit once").parse_args()
    run()
