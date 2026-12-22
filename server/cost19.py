"""Per-side costs on a fixed historical trade path."""
import numpy as np


def outcome(gross,fee,half):
    return (1+gross)*(1-fee)*(1-half)/((1+fee)*(1+half))-1


def costs(t,style):
    cfg = style.settings()
    fee = cfg.fee_bps/10000
    spread = cfg.spread_bps/20000
    slip = cfg.slippage_bps/10000
    gross = t.gross.to_numpy(float)
    a = outcome(gross,fee,0)
    b = outcome(gross,fee,spread)
    net = outcome(gross,fee,spread+slip)
    if not np.allclose(net,t.net,atol=1e-10,rtol=0):
        raise ValueError("Cost assumptions changed")
    return dict(gross=float(gross.mean()),fee=float((gross-a).mean()),spread=float((a-b).mean()),
                slippage=float((b-net).mean()),net=float(net.mean()),
                flips=int(((gross>0)&(t.net<=0)).sum()),
                stress=float(outcome(gross,fee+.0005,spread+slip+.0005).mean()))
