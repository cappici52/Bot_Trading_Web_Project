import io
import zipfile

import pandas as pd
import pytest

from server.meta_history import parse, roll, schedule


def test_monthly_coverage_and_gaps():
    runs = list(schedule(pd.Timestamp("2026-12-01",tz="UTC")))
    assert len(runs)==60 and runs[0][0].year==2021
    for year,scale in ((2024,1),(2025,1000)):
        start = pd.Timestamp(f"{year}-01-01",tz="UTC")
        t = int(start.timestamp())*1000*scale
        def csv(i):
            return f"{t+i*60000*scale},1,2,1,2,3,{t+(i+1)*60000*scale-1-int(i==2)},0,0,1,0,0"
        buf = io.BytesIO()
        with zipfile.ZipFile(buf,"w") as z:
            z.writestr("bars.csv","\n".join(csv(i) for i in range(10)))
        bars = parse(buf.getvalue(),start,60000)
        assert len(bars)==9
        result = roll(bars,300000,60000)
        assert len(result)==1 and result.iloc[0].buy==5 and result.iloc[0].volume==15
        with pytest.raises(ValueError):
            parse(buf.getvalue(),start+pd.DateOffset(months=1),60000)
