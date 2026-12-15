#!/usr/bin/env python3
"""Copies the small stage D results into the repository folder (stageD-results/), dropping absolute paths.

  collect_results.py --staged /path/stageD --dest DIR

Copies: gates of phase 1 and 2, the switch fixture report, the stage D analysis (without the per-question
lists), the U1 smoke gates (counts only), ingest summary and projection. Refuses any file whose text holds
an absolute host path after scrubbing, a chunk text key or an IPv4 address.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

FILES = {
    "w/gates-h0.json": "gates-h0.json",
    "w/gates-all.json": "gates-all.json",
    "w/gate-vectors-part1.json": "gate-vectors-part1.json",
    "fx-report.json": "switch-fixtures.json",
    "w/stageD-report.json": "stageD-report.json",
    "u1-smoke/gates.json": "u1-smoke-gates.json",
    "u1-smoke/ingest-summary.json": "u1-smoke-ingest-summary.json",
    "u1-smoke/projection.json": "u1-smoke-projection.json",
    "u1-smoke-search/gates-u1.json": "u1-smoke-search.json",
    # U1 full run (amendment 1)
    "u1-full/gates.json": "u1-full-gates.json",
    "u1-full/ingest-summary.json": "u1-full-ingest-summary.json",
    "u1-full-search/u1raw/parity.json": "u1-full-raw-parity.json",
    "u1-full-search/vec0-k-limit.json": "u1-full-vec0-k-limit.json",
    "u1-full-search/u1-report.json": "u1-full-report.json",
}
IPV4 = re.compile(r"\b\d{1,3}\.\d{1,3}\.\d{1,3}\.\d{1,3}\b")


def scrub(obj, root: str):
    if isinstance(obj, dict):
        return {k: scrub(v, root) for k, v in obj.items()
                if k not in ("chunk_text", "query", "key", "request_body") and not (k in ("questions", "families") and isinstance(v, list))}
    if isinstance(obj, list):
        return [scrub(v, root) for v in obj]
    if isinstance(obj, str):
        return obj.replace(root, "<stageD>").replace("/root/leg-ablation/restore/w-full", "<w-full>")
    return obj


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--staged", required=True, type=Path)
    ap.add_argument("--dest", required=True, type=Path)
    a = ap.parse_args(argv)
    a.dest.mkdir(parents=True, exist_ok=True)
    root = str(a.staged.resolve())
    for src, dst in FILES.items():
        p = a.staged / src
        if not p.exists():
            print(f"skip (absent): {src}")
            continue
        obj = scrub(json.loads(p.read_text()), root)
        text = json.dumps(obj, indent=1, sort_keys=True) + "\n"
        if "/root/" in text or IPV4.search(text.replace("3.11.", "x")):
            print(f"REFUSED (path or address left): {src}", file=sys.stderr)
            return 1
        (a.dest / dst).write_text(text)
        print(f"{src} -> {dst} ({len(text)} bytes)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
