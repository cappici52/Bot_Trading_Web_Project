"""Read a completed local validation without executing training or loading a holdout."""
import json
import math
import re

from .model_experiment import STUDY_VERSION, WORKSPACE, protocol_digest


def summarize(assets):
    rows = [row for fold in assets for row in fold.values()]
    # Same geometric, equal-symbol aggregation as portfolio() in model_experiment.
    growth = sum(sum(math.log1p(r["net_return_pct"]/100) for r in fold.values()) / len(fold)
                 for fold in assets)
    return {"net_return_pct": math.expm1(growth)*100,
            "closed_trades": sum(r["trade_count"] for r in rows),
            "worst_asset_drawdown_pct": max(r["max_drawdown_pct"] for r in rows)}


def latest(workspace=WORKSPACE):
    ledger = workspace / "attempts.jsonl"
    if not ledger.is_file():
        return None
    entries = [json.loads(line) for line in ledger.read_text(encoding="utf8").splitlines()]
    for event in reversed(entries):
        key = event.get("id", "")
        if event["event"] != "validation_started" or not re.fullmatch("[0-9a-f]{20}", key):
            continue
        path = workspace / f"{key}.json"
        if not path.is_file():
            continue
        study = json.loads(path.read_text(encoding="utf8"))
        if study["study"] != STUDY_VERSION or study["protocol_sha256"] != protocol_digest():
            continue
        rows = []
        for name in ("technical", "technical_barrier"):
            rows.append({"family": name, **summarize([f[name] for f in study["baselines"]])})
        for candidate in study["validation"]:
            rows.append({k: candidate[k] for k in (
                "family", "threshold", "net_return_pct", "stressed_net_return_pct",
                "closed_trades", "excess_lower_pct", "worst_asset_drawdown_pct",
                "eligible", "expectancy_ci", "checks")})
        opened = any(e["event"] == "holdout_opened" and event["start"] < e["end"]
                     and e["start"] < event["end"] for e in entries)
        return {"start": study["baselines"][0]["start"], "end": study["baselines"][-1]["end"],
                "trials": study["trials_including_prior_attempts"], "rows": rows,
                "qualified": study["selected"] is not None, "opened": opened}
    return None
