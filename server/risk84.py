"""Daily risk and retrospective attribution for the Phase 81 panels."""
import math

import numpy as np

from .exits73 import CAPITAL, FEE, SLIP, MINUTE, DAY, WEIGHT

CAP = WEIGHT


def ratios(curve):
    values = np.asarray(curve,dtype=float)
    if len(values)<3 or not np.isfinite(values).all() or (values<=0).any():
        raise ValueError("Expected positive daily balances")
    returns = np.diff(values)/values[:-1]
    sigma = float(returns.std(ddof=1))
    downside = float(np.sqrt(np.mean(np.minimum(returns,0.)**2)))
    annual = float(returns.mean()*math.sqrt(365))
    return dict(sharpe=annual/sigma if sigma else None,
                sortino=annual/downside if downside else None,
                vol=sigma*math.sqrt(365))


def passive(data,method,signals=None,scale=1.):
    """Limit entry budget, not subsequent appreciation. No transfers across assets."""
    if method not in ("cash","hold","hold5","hold10","dca","sma","trend"):
        raise ValueError("Unknown reference")
    cap = {"hold5":.05,"hold10":.10}.get(method,CAP)
    cash,units,cost = CAPITAL,0.,0.
    fee,slip = FEE*scale,SLIP*scale
    curve,exposure = [cash],[0.]
    installment = cap*CAPITAL/((len(data)+6)//7)
    for i,(price,close,last) in enumerate(data.itertuples(index=False,name=None)):
        budget = 0.
        if method in ("hold","hold5","hold10") and i==0:
            budget = cap*CAPITAL
        elif method=="dca" and i%7==0:
            budget = installment
        elif method in ("sma","trend"):
            if not np.isfinite(signals[i]):
                if units:
                    raise ValueError("Gap while holding")
            elif signals[i]>0 and not units:
                budget = cap*cash
            elif signals[i]<=0 and units:
                sale = units*price*(1-fee)*(1-slip)
                cost += units*price-sale
                cash += sale
                units = 0.
        if budget:
            qty = budget/(price*(1+fee)*(1+slip))
            cash -= budget
            cost += budget-qty*price
            units += qty
        if i==len(data)-1 and units:
            sale = units*last*(1-fee)*(1-slip)
            cost += units*last-sale
            cash += sale
            units = 0.
        exposure.append(float(units*close))
        curve.append(float(cash+units*close))
    return dict(curve=curve,exposure=exposure,cost=float(cost))


def attribution(log,opens,start):
    """USDT at actual simulated sizes. Equal basket over the same realized intervals."""
    matrix = np.stack(list(opens.values()))
    if matrix.shape[1]<3 or not np.isfinite(matrix).all() or (matrix<=0).any():
        raise ValueError("Incomplete peer prices")
    basket_return = float(np.mean(matrix[:,-1]/matrix[:,1]-1))
    parked = timed = selected = fill = costs = net = 0.
    for r in log:
        i = (r["t"]-start)//MINUTE
        # The next open is the first common mark after a possible intraminute stop.
        j = (r["exit"]-start)//MINUTE+int(r["why"]=="stop")
        if not 1<=i<j<matrix.shape[1]:
            raise ValueError("Trade outside attribution window")
        own = opens[r["symbol"]]
        if own[i]!=r["entry"]:
            raise ValueError("Entry reference mismatch")
        notional = r["budget"]/((1+FEE)*(1+SLIP)*len(opens))
        parked += notional*(j-i)/(matrix.shape[1]-2)
        basket = float(np.mean(matrix[:,j]/matrix[:,i]-1))
        timed += notional*basket
        selected += notional*(own[j]/own[i]-1-basket)
        fill += notional*(r["sale"]-own[j])/own[i]
        costs += r["cost"]/len(opens)
        net += r["pnl"]/len(opens)
    baseline = parked*basket_return
    result = dict(market=baseline,timing=timed-baseline,selection=float(selected),
                  execution=float(fill),cost=-costs)
    if not math.isclose(sum(result.values()),net,abs_tol=1e-7):
        raise ValueError("Attribution does not balance")
    return dict(parts=result,avgNotional=parked,net=net)
