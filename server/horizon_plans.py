"""Admit decisions once per boundary and execute only through audited paper ledgers."""
from .engine import now_ms
from .horizon_scan import signal
from .horizons import Accounts, STYLES, SYMBOLS, MINUTE
from .market_data.types import QUOTE_TTL_MS
from .paper.ledger import amount


class Arena(Accounts):
    def __init__(self, root, stack):
        super().__init__(root,stack)
        self.scan = {}
        self.plans = {}
        self.seen = {(r,s):(t,a,reason) for r,s,t,a,reason in self.db.execute(
            "SELECT role,symbol,boundary,action,reason FROM decisions WHERE (role,symbol,boundary) IN "
            "(SELECT role,symbol,max(boundary) FROM decisions GROUP BY role,symbol)")}

    def step(self, at=None):
        clock = now_ms if at is None else lambda: at
        if not self.tick(clock()):
            self.plans.clear()
            return
        for role in STYLES:
            for symbol in SYMBOLS:
                self.plans[role,symbol] = self.plan(role,symbol,clock())

    def plan(self, role, s, at):
        arm = self.arms[role]
        paper = arm.paper
        style = STYLES[role]
        q = self.quotes(at).get(s)
        if not q or arm.quote(s,at)!=q or s not in arm.instrument_rules:
            return None
        boundary = at//style.step*style.step
        stamp = min(q.received_at,q.event_time-q.clock_offset_ms)
        if stamp<boundary:
            return None
        evidence = signal(self.scan,role,s,at,self.source.liquidity(q,at))
        position = paper.position(s)
        deadline = None
        if position and style.bars:
            opened = paper.db.execute("SELECT max(received_at) FROM paper_fills WHERE symbol=? AND side='BUY'",
                                      (s,)).fetchone()[0]
            deadline = opened+style.bars*style.step
        timeout = deadline is not None and at>=deadline
        if not evidence and not timeout and not position:
            return None
        plan = dict(evidence or dict(action="HOLD",reason="history",score=None,context={}))
        plan.update(symbol=s,at=at,expires=min(stamp+QUOTE_TTL_MS,boundary+style.step),
                    bid=float(q.bid),ask=float(q.ask),deadline=deadline)
        if timeout:
            plan.update(action="SELL",reason="timeout")
        elif position and plan["action"]=="BUY":
            plan.update(action="HOLD",reason="held")
        elif not position and plan["action"]=="SELL":
            plan.update(action="HOLD",reason="flat")
        pending = next((o for o in paper.open_orders() if o["symbol"]==s),None)
        key = (role,s)
        # Retry expired exits once per minute until the holding is flat.
        decision = at//MINUTE*MINUTE if timeout or (role=="F" and not position) else boundary
        if pending:
            pending = paper.order_json(pending)
            plan.update(action=pending["side"],reason="pending")
        elif self.seen.get(key,(-1,))[0]>=decision and not timeout:
            if plan["action"]!="HOLD":
                plan.update(action="HOLD",reason="reviewed")
        elif (evidence or timeout) and self.seen.get(key,(-1,))[0]!=decision:
            action,reason = plan["action"],plan["reason"]
            with self.db:
                saved = self.db.execute("INSERT OR IGNORE INTO decisions VALUES(?,?,?,?,?,?)",
                                        (role,s,decision,at,action,reason))
            self.seen[key] = decision,action,reason
            if saved.rowcount and action!="HOLD":
                try:
                    pending = paper.submit(s,action,"MARKET",None,None,f"{role}:{s}:{decision}",at,
                                           reason if action=="SELL" else plan["regime"])
                except (ValueError,KeyError) as exc:
                    plan.update(action="HOLD",reason="blocked")
                    paper.risk.event(at,"PHASE16_REJECTED",str(exc),s)
        if position:
            qty = amount(position["quantity"])
            entry = float(amount(position["cost"])/qty)
            peak = max(float(amount(position["peak"])),float(q.bid))
        elif pending and pending["side"]=="BUY":
            qty = pending["quantity"]
            entry = float(paper.adjusted(q.ask,"BUY",paper.rules(s,"MARKET")[3]))
            peak = float(q.bid)
        else:
            return plan
        plan.update(entry=entry,quantity=float(qty))
        if role!="F":
            stop,target,trail = arm.settings.exit_levels(entry,peak)
            risk = entry-stop
            plan.update(stop=stop,trail=trail,targets=[entry+risk,target,entry+3*risk],
                        risk=float(qty)*risk,rr=(target-entry)/risk)
        return plan
