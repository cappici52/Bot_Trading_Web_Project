"""Opt-in read-only local smoke check. Run with the scanner already open."""
from pathlib import Path
from statistics import median
from time import perf_counter
import httpx


def main():
    times = []
    with httpx.Client(trust_env=False) as client:
        for _ in range(50):
            start = perf_counter()
            response = client.get("http://127.0.0.1:8787/api/scanner")
            response.raise_for_status()
            times.append((perf_counter()-start)*1000)
            d = response.json()
            watch = d["catalog"].get("symbols",[])
            assert len(watch)<=30
            for r in d["rows"]:
                assert r["s"] in watch and 0 < r["bid"] < r["ask"]
                assert 0 <= d["at"]-r["at"] <= 5000
                assert 0 <= d["at"]-r["depthAt"] <= 2500
    root = Path(__file__).resolve().parents[1]/"data"/"phase24"
    size = sum(p.stat().st_size for p in root.iterdir() if p.is_file())
    print(f"Local ms median {median(times):.2f}, p95 {sorted(times)[47]:.2f}, disk {size/2**20:.2f} MiB")
    print(f"Fresh {len(d['rows'])}/{len(watch)}")
    if not d["rows"] or not d["saved"] or not 0 <= d["at"]-d["saved"] < 90000:
        raise SystemExit("Fresh feed or depth sampling unavailable")


if __name__=="__main__":
    main()
