#!/usr/bin/env python3
"""Run facts the manuscript prints that analysis.json does not hold (failures, attempts, cost, time), derived from
the run's deposit directory. Reads only; writes data/run-facts.json.

usage: build_run_facts.py DEPOSIT_DIR"""
import collections
import hashlib
import json
import math
import statistics
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
MANIFEST = HERE.parents[2] / "eval/memory-compare-v3/manifest.json"
FILES = ("calls.jsonl", "config.json", "per_question.jsonl", "runs.json", "units.jsonl")


def lines(path):
    with open(path) as f:
        return [json.loads(x) for x in f]


def build(dep: Path) -> dict:
    units, calls = lines(dep / "units.jsonl"), lines(dep / "calls.jsonl")
    runs, config = json.loads((dep / "runs.json").read_text()), json.loads((dep / "config.json").read_text())
    rows = lines(dep / "per_question.jsonl")
    sha = {r["id"]: r["question_sha256"] for r in json.loads(MANIFEST.read_text())["retained"]}
    arms = {}
    for arm in ("N", "M0", "MN", "B"):
        u = [d for d in units if d["arm"] == arm]
        c = [d for d in calls if d["arm"] == arm]
        q = [d for d in rows if d["arm"] == arm]
        s = sorted(d["search_ms"] for d in u)
        arms[arm] = {
            "units": len(u), "turns": sum(d["turns"] for d in u),
            "turns_without_record": sum(d["turns_without_record"] for d in u),
            "records": sum(d["store"]["records"] for d in u),
            "turns_retried": sum(d["turns_retried"] for d in u),
            "write_failures": sum(d["write_failures"] for d in u),
            "usd": sum(d["usd"] for d in u),
            "ingest_wall_s": sum(d["ingest_wall_s"] for d in u),
            "provider_s_ingest": sum(d["provider_s"]["ingest"] for d in u),
            "provider_s_search": sum(d["provider_s"]["search"] for d in u),
            "searches": len(s), "distinct_queries": len({sha[d["id"]] for d in u}),
            "search_ms_median": statistics.median(s), "search_ms_p95": s[math.ceil(0.95 * len(s)) - 1],
            "failed_requests": dict(collections.Counter(str(d["status"]) for d in c if d["status"] != 200)),
            "queries_without_dense_leg": [] if arm == "B" else
                [d["id"] for d in q if not any(r["legs"].get("dense") for r in d["results"])],
        }
    llm = [d for d in calls if d.get("kind") == "llm"]
    started = collections.Counter((e["arm"], e["step"], e["id"]) for e in runs if e["event"] == "attempt_started")
    return {
        "sources_sha256": {f: hashlib.sha256((dep / f).read_bytes()).hexdigest() for f in FILES},
        "arms": arms,
        "job_starts": sum(e["event"] == "job_start" for e in runs),
        "job_ends": [e["rc"] for e in runs if e["event"] == "job_end"],
        "max_attempts_per_step": max(started.values()),
        "prior_usd": config["pins"]["prior_usd"],
        "amended_deposit": config["amended_deposit"],
        "price_usd_per_million": {k: round(v * 1e6, 4) for k, v in config["price_usd_per_token"].items()},
        "llm_tokens": {k: sum(d.get(k, 0) for d in llm) for k in ("in", "cached", "out")},
    }


if __name__ == "__main__":
    out = HERE / "data/run-facts.json"
    out.write_text(json.dumps(build(Path(sys.argv[1])), indent=1, sort_keys=True) + "\n")
    print("wrote", out)
