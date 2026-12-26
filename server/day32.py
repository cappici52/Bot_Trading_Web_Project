"""Frozen long-only day trading comparison. Never feeds an execution engine."""
import numpy as np
from .intraday32 import (ROOT, STEP, DAY, EVALUATE, END, SYMBOLS, closed, history)
from .signals32 import RULES, COST, features, setups, reward
from .rules31 import exit_price
from .sources27 import read, atomic, execution_lock

REPORT = ROOT/"study.json"
CAPITAL = 10000.
DAYS = (END-EVALUATE)//DAY
FOLDS = 3


def candidates(data):
    btc = closed(data["BTCUSDT"],60)
    picks = {k:[] for k in RULES}
    rejected = dict.fromkeys(RULES,0)
    for symbol,x in data.items():
        a = features(x,btc)
        raw,ok = setups(a)
        phase = (a.index-EVALUATE)%DAY
        window = (a.index>=EVALUATE)&(phase>=6*STEP)&(phase<DAY-6*STEP)
        for rule in RULES:
            eligible = raw[rule] & window
            rejected[rule] += int((eligible & ~ok).sum())
            for t,row in a.loc[eligible & ok].iterrows():
                state = "up" if row.up else "down" if row.down else "mixed"
                picks[rule].append(dict(symbol=symbol,t=int(t),state=state,
                    **{k:float(row[k]) for k in ("atr","price","vwap","poc","support","resistance",
                                                 "vol","corr","daily","four","hour","btc")}))
    for rows in picks.values():
        rows.sort(key=lambda r:(r["t"],SYMBOLS.index(r["symbol"])))
    return picks,rejected


def plan(signal,entry,cash):
    atr = signal["atr"]
    stop,target = entry-1.5*atr,entry+3*atr
    if stop<=0 or reward(entry,atr)<1.25:
        return None
    risk = entry-stop+COST*(entry+stop)
    budget = cash*(.0025 if signal["vol"]>.01 else .005)
    units = min(budget/risk,.25*cash/(entry*(1+COST)))
    return dict(entry=entry,stop=stop,target=target,units=units,risk=risk*units,
                rr=reward(entry,atr))


def replay(data,rows,fee=COST):
    cash = peak = CAPITAL
    dd = 0.
    days = np.zeros(DAYS)
    trades = []
    free = EVALUATE
    count = np.zeros(DAYS,dtype=int)
    for s in rows:
        t = s["t"]
        day = (t-EVALUATE)//DAY
        if not 0<=day<DAYS or t<free or count[day]>=3 or days[day]<=-.01*(cash-days[day]):
            continue
        x = data[s["symbol"]]
        p = plan(s,float(x.at[t,"open"]),cash)
        if p is None:
            continue
        limit = min(36,((day+1)*DAY+EVALUATE-t)//STEP)
        for i in range(limit):
            at = t+i*STEP
            o,h,l,c = (float(x.at[at,k]) for k in ("open","high","low","close"))
            result = exit_price(p,o,h,l,c,i+1,limit)
            price,reason = result if result else (c,"")
            gross = (price-p["entry"])*p["units"]
            cost = (price+p["entry"])*fee*p["units"]
            value = cash+gross-cost
            peak = max(peak,value)
            dd = max(dd,1-value/peak)
            if result:
                free = at+STEP
                count[day] += 1
                days[day] += value-cash
                trades.append(dict(**s,**p,exit=price,exitBar=at,reason=reason,
                                   cost=cost,profit=value-cash))
                cash = value
                break
    return days,dd,trades


def statistics(days,dd,trades):
    equity = CAPITAL+np.r_[0.,days.cumsum()]
    daily = days/equity[:-1]
    step = DAYS//FOLDS
    folds = [equity[i+step]/equity[i]-1 for i in range(0,DAYS,step)]
    pnl = np.array([r["profit"] for r in trades])
    gain,loss = pnl[pnl>0].sum(),-pnl[pnl<0].sum()
    def group(key,names):
        return {name:dict(n=sum(t[key]==name for t in trades),
                          net=sum(t["profit"] for t in trades if t[key]==name)) for name in names}
    return dict(n=len(trades),net=equity[-1]/CAPITAL-1,dd=dd,folds=folds,
                wins=int((pnl>0).sum()),cost=sum(t["cost"] for t in trades),
                sharpe=float(np.sqrt(365)*daily.mean()/daily.std()) if daily.std() else 0.,
                pf=float(gain/loss) if loss else None,active=int(np.count_nonzero(days)),
                symbols=group("symbol",SYMBOLS),regime=group("state",("up","mixed","down")),
                examples=trades[-3:]),daily


def lower(r):
    # 300 daily portfolio observations, including idle days. Four rules per comparison.
    blocks = np.convolve(r,np.ones(10)/10,mode="valid")
    draws = np.random.default_rng(32).integers(len(blocks),size=(10000,DAYS//10))
    return float(np.quantile(blocks[draws].mean(axis=1),.025/len(RULES)))


def study(data):
    picks,rejected = candidates(data)
    rows,returns = {},{}
    for rule in RULES:
        row,r = statistics(*replay(data,picks[rule]))
        returns[rule] = r
        stress = replay(data,picks[rule],1.5*COST)[0].sum()/CAPITAL
        row.update(stress=stress,lower=lower(r),rejected=rejected[rule],signals=len(picks[rule]),
                   excess=lower(r-returns["base"]))
        checks = dict(count=row["n"]>=50,profit=row["net"]>0,stress=stress>0,
                      folds=min(row["folds"])>0,drawdown=row["dd"]<=.12,
                      pf=row["pf"] is not None and row["pf"]>=1.5,
                      lower=row["lower"]>0,baseline=rule!="base" and row["excess"]>0)
        row["failed"] = [k for k,v in checks.items() if not v]
        rows[rule] = row
    return dict(start=EVALUATE,end=END,days=DAYS,rows=rows,
                rank=sorted(rows,key=lambda k:rows[k]["sharpe"],reverse=True),
                candidates=[k for k in rows if not rows[k]["failed"]])


def run():
    ROOT.mkdir(exist_ok=True,parents=True)
    with execution_lock(ROOT/"study"):
        if REPORT.exists():
            return read(REPORT)
        result = study(history())
        atomic(REPORT,result)
        return result


if __name__=="__main__":
    result = run()
    for k,x in result["rows"].items():
        print(k,x["n"],x["net"],x["stress"],x["dd"],x["failed"])
