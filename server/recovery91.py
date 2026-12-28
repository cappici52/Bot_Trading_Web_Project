"""Candle-only diagnostic continuation. Never resumes the quote-driven ledger."""
import math

from .phase69 import DURATIONS, DAY, HOUR, MINUTE, FEE, SLIP


def next_open(stamp):
    return (stamp//MINUTE+1)*MINUTE


def valid(bar):
    return (bar is not None and len(bar)==4 and all(math.isfinite(v) for v in bar)
            and 0<bar[2]<=min(bar[0],bar[3])<=max(bar[0],bar[3])<=bar[1])


def replay(p,x,bars,now,*,fixed_target=None):
    """Use only full minutes after the last persisted proof or hypothetical signal."""
    confirmed = "entry" in x
    trigger = x.get("trigger")
    if confirmed:
        proof = trigger or x.get("last") or x.get("entryQuote")
        if not proof or not x.get("entryQuote") or not x.get("until"):
            return dict(outcome="unavailable")
        t = next_open(proof["at"])
        if trigger:
            t = max(t,((proof["at"]+250+MINUTE-1)//MINUTE)*MINUTE)
        deadline = x["until"]
        stop = x["stop"]
        result = dict(entered=x["entryQuote"]["at"],buy=x["entry"],reached=x.get("reached",0))
    else:
        t = next_open(p["created"])
        deadline = p["expires"]
        stop = p["stop"]
        result = dict(reached=0)
    one,two,three = p["targets"]
    target = three if fixed_target is None else p["targets"][fixed_target-1]
    target_reason = "tp3" if fixed_target is None else f"tp{fixed_target}"
    result["fromTime"] = t
    while True:
        if "entered" not in result and t>=deadline:
            return dict(**result,outcome="expired" if now>=deadline else "pending")
        if t+MINUTE>now:
            return dict(**result,outcome="pending")
        bar = bars.get(t)
        if not valid(bar):
            return dict(**result,outcome="gap",missing=t)
        o,h,l,c = bar
        if "entered" not in result:
            if p["zone"][0]<=o<=p["entry"]:
                result.update(entered=t,buy=o*(1+SLIP))
                deadline = t+DURATIONS[p["style"]]
                if p["style"]=="day":
                    deadline = min(deadline,((t+7*HOUR)//DAY+1)*DAY-7*HOUR)
            elif l<=stop or h>=two:
                return dict(**result,outcome="cancel")
        if "entered" in result:
            price = None
            if trigger:
                price,reason = o,x["reason"]
            elif t>=deadline:
                price,reason = o,"time"
            elif o<=stop:
                price,reason = o,"stop"
            elif o>=target:
                price,reason = o,target_reason
                result["reached"] = fixed_target or 3
            elif l<=stop:
                price,reason = stop,"stop"
                result["reached"] = max(result["reached"],int(o>=one)+int(o>=two))
                if h>=one and o<one or h>=two and o<two or h>=three:
                    result["ambiguous"] = True
            else:
                result["reached"] = max(result["reached"],sum(h>=v for v in p["targets"]))
                if h>=target:
                    price,reason = target,target_reason
                elif t+MINUTE==deadline:
                    price,reason = c,"time"
                elif fixed_target is None and result["reached"]:
                    stop = max(stop,h-p["trail"])
            if price is not None:
                sell = price*(1-SLIP)
                pnl = p["units"]*(sell*(1-FEE)-result["buy"]*(1+FEE))
                return dict(**result,outcome="closed",reason=reason,exitMinute=t,
                            exited=t+MINUTE,sell=sell,pnl=pnl,stopAtExit=stop)
        t += MINUTE


def review(at,rows,bars):
    details = []
    for row in rows:
        state,p,x,s = row["state"],row["plan"],row["progress"],row["symbol"]
        info = dict(id=row["id"],symbol=s,created=p["created"],style=p["style"],
                    entry=p["entry"],sl=p["stop"],targets=p["targets"],state=state,
                    cause=x.get("cause"),blocks=p["blocks"])
        if state=="CLOSED":
            pnl = x.get("pnl")
            outcome = "closed" if isinstance(pnl,(float,int)) and math.isfinite(pnl) else "unavailable"
            info.update(group="forward",outcome=outcome,reason=x.get("reason"),
                        reached=x.get("reached",0),entered=x.get("entryQuote",{}).get("at"),
                        buy=x.get("entry"),sell=x.get("exit"),exited=x.get("exitQuote",{}).get("at"),
                        pnl=pnl if outcome=="closed" else None)
        elif state in ("INTERRUPTED","HOLD"):
            group = "held" if state=="HOLD" else "recovered" if "entry" in x else "unconfirmed"
            info.update(group=group,**replay(p,x,bars.get(s,{}),at))
        else:
            info.update(group="forward",outcome=state.lower(),reached=x.get("reached",0))
        details.append(info)
    return details


def stats(items):
    closed = [r["pnl"] for r in items if r["outcome"]=="closed"]
    return dict(total=len(items),closed=len(closed),wins=sum(v>0 for v in closed),
                losses=sum(v<0 for v in closed),net=sum(closed) if closed else None,
                positive=sum(v for v in closed if v>0),negative=sum(v for v in closed if v<0),
                gaps=sum(r["outcome"]=="gap" for r in items),
                pending=sum(r["outcome"] in ("pending","tracking","wait_confirm","exit_pending") for r in items))
