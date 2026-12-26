"""Shared by two separate Python environments. No network or execution dependency."""
from pathlib import Path
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]/"data"/"phase38"
FIRST = 1640995200000
TEST = 1656633600000  # 2022-07-01 UTC
END = 1754006400000
HOUR = 3600000
SYMBOLS = ("BTCUSDT", "ETHUSDT", "SOLUSDT", "BNBUSDT")
DIGEST = "2357996e6594458e8db45b5f757918462afa3c998de9d06e2af0c009ddc4b80d"
GAP = int(pd.Timestamp("2023-03-24 12:00", tz="UTC").timestamp()*1000)
INDEX = pd.RangeIndex(FIRST, END, HOUR).difference([GAP, GAP+HOUR])


def load(symbol):
    x = pd.read_csv(ROOT/(symbol+".csv"), index_col="t")
    if (not x.index.equals(INDEX) or not np.isfinite(x.to_numpy()).all()
            or not (x.low > 0).all() or not x.open.between(x.low, x.high).all()
            or not x.close.between(x.low, x.high).all()
            or not x.buy.between(0, x.volume).all()):
        raise ValueError("Unavailable or invalid history "+symbol)
    return x
