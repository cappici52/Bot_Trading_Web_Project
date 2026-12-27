import hashlib
import io
import json
import zipfile
import pytest
from server.archive45 import DAYS, metrics, sentiment


def test_only_requested_dates_and_unique_values():
    row = dict(timestamp="1656720000", value="71")
    assert sentiment(json.dumps(dict(data=[row]))) == {"2022-07-02": 71}
    with pytest.raises(ValueError):
        sentiment(json.dumps(dict(data=[row, row])))


def test_metrics_exact_pair_checksum_and_day():
    day = DAYS[0]
    data = io.BytesIO()
    with zipfile.ZipFile(data, "w") as z:
        z.writestr(f"BTCUSDT-metrics-{day}.csv",
                   "create_time,symbol,sum_open_interest,count_long_short_ratio\n"
                   f"{day} 01:00:00,BTCUSDT,10,1\n{day} 23:00:00,BTCUSDT,12,2\n"
                   f"{DAYS[1]} 23:00:00,BTCUSDT,100,1\n")
    raw = data.getvalue()
    sha = hashlib.sha256(raw).hexdigest()
    assert metrics(raw, sha, day) == dict(oi=pytest.approx(.2), ratio=2, sha=sha)
    for key, d in [("bad", day), (sha, DAYS[1])]:
        with pytest.raises(ValueError):
            metrics(raw, key, d)
