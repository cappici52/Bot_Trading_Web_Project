"""Isolated forward accounts. Historical results authorize rules, never fills."""
import json
from contextlib import closing
from decimal import Decimal

import httpx

from .edge_regime import filtered, PARENT
from .edge_replay import sizing, floor_price, target_price, POLICIES
from .edge_rules import PERIODS, RULES
from .edge_study import digest, blockers, LIMIT, TRIALS
from .engine import now_ms
from .horizon_history import archive, sync, request, frame
from .horizons import Accounts, STYLES, SYMBOLS, MINUTE
from .paper.ledger import amount, floor_step, units


def enroll(root):
    if not (root/"results.json").exists():
        return {},None
    report,seal,plan = [json.loads((root/name).read_text()) for name in ("results.json","sealed.json","selection.json")]
    if (report["seal"]!=seal or digest(root/"selection.json")!=seal["selection"]
            or report["end"]!=LIMIT or report["trials"]!=TRIALS or len(report["rows"])!=len(PARENT)*len(RULES)):
        raise ValueError("Invalid study")
    passed = {}
    for c in report["rows"]:
        if c["blocked"] or blockers(c,c["test"]):
            continue
        if (c["role"] not in PARENT or c["rule"] not in RULES or c["period"] not in PERIODS
                or c["policy"] not in POLICIES or not any(all(c[k]==v for k,v in p.items()) for p in plan["chosen"])):
            raise ValueError("Unregistered candidate")
        passed[c["role"]+"-"+c["rule"]] = c
    return passed,report


def scan(root,candidates,previous):
    pending = {k:c for k,c in candidates.items()
               if previous.get(k,(0,))[0]+STYLES[c["role"]].step<=now_ms()-1500}
    if not pending:
        return previous
    result = previous.copy()
    with closing(archive(root/"signals")) as db,httpx.Client(timeout=10) as client:
        at = min(now_ms(),int(request(db,client,"time")["serverTime"]))
        cache = {}
        for key,c in pending.items():
            r = c["role"]
            for name in (r,PARENT[r]):
                if name not in cache:
                    style = STYLES[name]
                    end = at//style.step*style.step
                    sync(db,client,style,end,250)
                    cache[name] = {s:frame(db,s,style,end,250) for s in SYMBOLS}
            tables = filtered(cache[r],cache[PARENT[r]],r,c["period"])
            result[key] = (at//STYLES[r].step*STYLES[r].step,{s:x.iloc[-1] for s,x in tables.items()})
    return result


class Pilots(Accounts):
    def __init__(self,root,stack,candidates):
        self.candidates = candidates
        self.signals = {}
        self.since = now_ms()
        super().__init__(root,stack,pilots={k:STYLES[c["role"]] for k,c in candidates.items()})
        self.db.execute("CREATE TABLE IF NOT EXISTS entries(k,s,boundary,risk,PRIMARY KEY(k,s))")
        self.db.execute("CREATE TABLE IF NOT EXISTS protocol(id INTEGER PRIMARY KEY,config TEXT)")
        config = json.dumps(candidates,sort_keys=True)
        with self.db:
            self.db.execute("INSERT OR IGNORE INTO protocol VALUES(1,?)",(config,))
        if self.db.execute("SELECT config FROM protocol").fetchone()[0]!=config:
            raise ValueError("Forward protocol changed")

    def step(self,at):
        ready = self.tick(at)
        for key,c in self.candidates.items():
            arm = self.arms[key]
            for s,q in self.last.items():
                if s not in arm.instrument_rules:
                    continue
                try:
                    self.manage(key,c,arm.paper,s,q,at,ready)
                except ValueError as exc:
                    arm.paper.risk.event(at,"EDGE_REJECTED",str(exc),s)

    def manage(self,k,c,p,s,q,at,ready):
        style,policy = STYLES[c["role"]],c["policy"]
        pos = p.position(s)
        pending = next((o for o in p.open_orders() if o["symbol"]==s),None)
        prev = self.db.execute("SELECT boundary,risk FROM entries WHERE k=? AND s=?",(k,s)).fetchone()
        step,minimum,_,tick,min_value = p.rules(s,"MARKET")
        if not pos:
            end,rows = self.signals.get(k,(0,{}))
            if (not ready or pending or end<=self.since or not 0<=at-end<30000 or
                    (prev and prev[0]>=end) or not rows[s][c["rule"]]):
                return
            row = rows[s]
            risk,size = sizing(style,row["atr"],row["state"]=="volatile",policy)
            with self.db:
                self.db.execute("INSERT OR REPLACE INTO entries VALUES(?,?,?,?)",(k,s,end,risk))
            if size:
                value = Decimal(str(self.equity(k,at)))*Decimal(str(size))
                qty = floor_step(value/p.adjusted(q.ask,"BUY",tick),step)
                p.submit(s,"BUY","MARKET",qty,None,f"{s}-{end}",at,c["rule"])
            return
        boundary,risk = prev
        qty = amount(pos["quantity"])
        entry = float(amount(pos["cost"])/qty)
        peak = max(units(q.bid),pos["peak"])
        if peak>pos["peak"]:
            with p.db:
                p.db.execute("UPDATE paper_positions SET peak=? WHERE symbol=?",(peak,s))
        price = float(q.bid)
        stop = price<=floor_price(entry,risk,float(amount(peak)),policy)
        timeout = at>=boundary+style.step*style.bars
        if pending:
            if not (stop or timeout) or pending["side"]=="SELL" and pending["reason"]!="target":
                return
            p.cancel(pending["id"],"Protective exit")
        reason = "stop" if stop else "time" if timeout else "target"
        sell = None
        if reason=="target":
            stage = 1+p.db.execute("SELECT count(*) FROM paper_orders WHERE symbol=? AND side='SELL' "
                                   "AND status='FILLED' AND created_at>=?",(s,boundary)).fetchone()[0]
            if price<target_price(entry,risk,stage,policy):
                return
            if policy=="staged" and stage<3:
                part = floor_step(qty/(4-stage),step)
                if part>=minimum and part*q.bid>=min_value:
                    sell = part
        p.submit(s,"SELL","MARKET",sell,None,f"{s}-exit-{at}",at,reason)
