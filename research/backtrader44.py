"""Offline cross-check in a separate interpreter, no Paper Desk modules."""
from datetime import datetime, timezone
import json
import sys

import backtrader as bt


class Bars(bt.feed.DataBase):
    params = (("rows",None),)

    def start(self):
        super().start()
        self.rows = iter(self.p.rows)

    def _load(self):
        row = next(self.rows,None)
        if row is None:
            return False
        t,o,h,l,c,v,_ = row
        self.lines.datetime[0] = bt.date2num(datetime.fromtimestamp(t/1000,timezone.utc))
        self.lines.open[0],self.lines.high[0],self.lines.low[0] = o,h,l
        self.lines.close[0],self.lines.volume[0] = c,v
        return True


class Check(bt.Strategy):
    params = (("targets",None),("rate",0.),)

    def __init__(self):
        self.curve = []
        self.commission = 0.
        self.executions = 0
        self.last = None

    def next_open(self):
        i = len(self.curve)
        weights = self.p.targets.get(i)
        if weights is None or weights==self.last:
            return
        self.last = weights
        prices = [d.open[0] for d in self.datas]
        current = [self.getposition(d).size for d in self.datas]
        equity = self.broker.getcash()+sum(q*p for q,p in zip(current,prices))
        # Independent bisection for post-commission wealth. Keep a tiny rounding margin.
        low,high = 0.,equity
        for _ in range(54):
            mid = (low+high)/2
            costs = self.p.rate*sum(abs(mid*w-q*p) for w,q,p in zip(weights,current,prices))
            if mid+costs>equity:
                high = mid
            else:
                low = mid
        amounts = [(low-1e-9)*w/p-q for w,p,q in zip(weights,prices,current)]
        for i in sorted(range(len(amounts)),key=amounts.__getitem__):
            qty = amounts[i]
            if qty<0:
                self.sell(data=self.datas[i],size=-qty)
            elif qty>0:
                self.buy(data=self.datas[i],size=qty)

    prenext_open = next_open

    def nextstart_open(self):
        self.next_open()

    def notify_order(self,order):
        if order.status==order.Completed:
            self.executions += 1
            self.commission += order.executed.comm
        elif order.status not in (order.Submitted,order.Accepted):
            raise RuntimeError(order.getstatusname())

    def next(self):
        self.curve.append(self.broker.getcash()+sum(self.getposition(d).size*d.open[0] for d in self.datas))


def check(data,targets,rate):
    runner = bt.Cerebro(cheat_on_open=True,stdstats=False)
    runner.broker.setcash(10000.)
    runner.broker.setcommission(commission=rate)
    runner.broker.set_checksubmit(False)  # market fills still enforce cash at the actual open
    for name,rows in data.items():
        runner.adddata(Bars(rows=rows),name=name)
    runner.addstrategy(Check,targets={int(i):w for i,w in targets.items()},rate=rate)
    result = runner.run()[0]
    if any(result.getposition(d).size for d in result.datas):
        raise RuntimeError("Non-flat final ledger")
    return dict(curve=result.curve,fees=result.commission,fills=result.executions)


if __name__=="__main__":
    payload = json.load(sys.stdin)
    print(json.dumps(dict(version=bt.__version__,results=[
        check(payload["bars"],job["targets"],job["rate"]) for job in payload["jobs"]]),allow_nan=False))
