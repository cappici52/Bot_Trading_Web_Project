"""Independent cash reconciliation for development trades. No ledger writes."""
from contextlib import closing

import numpy as np
import pandas as pd

from .research19 import ROOT as DEVELOPMENT, ROLES, STYLES, open_readonly

ROOT = DEVELOPMENT.parent/"phase20"


def reconcile(t,settings):
    # Rebuild the two cash flows per unit at normalized entry mark 1.
    entry = settings.fill_price(1.,"BUY")
    debit = entry+settings.fee(entry)
    proceeds = settings.fill_price(1+t.gross.to_numpy(float),"SELL")
    credit = proceeds-settings.fee(proceeds)
    error = np.abs(credit/debit-1-t.net.to_numpy(float))
    if not len(error) or not np.isfinite(error).all() or error.max()>1e-10:
        raise ValueError("Development cash mismatch")
    return dict(n=len(t),error=float(error.max()),breakEven=float(debit/(
        settings.fill_price(1.,"SELL")*(1-settings.fee_bps/10000))-1))


def audit(path=DEVELOPMENT/"development.sqlite3"):
    with closing(open_readonly(path)) as db:
        return {k:reconcile(pd.read_sql_query(f'SELECT gross,net FROM "{k}" WHERE baseline=1',db),
                            STYLES[k].settings()) for k in ROLES}


if __name__=="__main__":
    print(audit())
