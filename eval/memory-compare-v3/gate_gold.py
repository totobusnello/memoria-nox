#!/usr/bin/env python3
"""Gate of PROTOCOL.md §8.3: every gold index of every retained history exists. Structure only: it reads the length
of `message_list`, `target_step_id` and `tid`. No search, no question text read or printed.

usage: gate_gold.py --data DIR [--manifest manifest.json] [--out gate-gold.json]     exits 1 if the gate fails
target_step_id is 0-based (position in message_list)."""
import argparse
import hashlib
import json
import sys
from pathlib import Path

from build_manifest import SHORT, traverse

HERE = Path(__file__).resolve().parent


def check(manifest: dict, histories: list) -> dict:
    """histories: traverse() of the data file. An empty gold set is not a failure: the question is removed and counted."""
    mismatch, out_of_range, empty, repeated, over_ten = [], [], [], [], []
    for row in manifest["retained"]:
        i, gold = row["id"], row["gold"]
        h = histories[i][2]
        turns = len(h["message_list"])
        if (h["tid"], turns, h["QA"]["target_step_id"]) != (row["tid"], row["turns"], gold):
            mismatch.append(i)
        if any(type(g) is not int or not 0 <= g < turns for g in gold):
            out_of_range.append(i)
        if not gold:
            empty.append(i)
        if len(set(gold)) != len(gold):
            repeated.append(i)
        if len(set(gold)) > 10:
            over_ten.append(i)
    return {"histories": len(manifest["retained"]), "manifest_mismatch": mismatch, "gold_out_of_range": out_of_range,
            "empty_gold": empty, "repeated_gold": repeated, "more_than_10_gold": over_ten,
            "passed": not mismatch and not out_of_range}


def load(data_dir: Path, manifest: dict) -> list:
    raw = (Path(data_dir) / SHORT).read_bytes()
    if hashlib.sha256(raw).hexdigest() != manifest["source_sha256"]:
        raise SystemExit(f"{SHORT}: sha256 differs from the manifest")
    return traverse(json.loads(raw))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--data", required=True, type=Path)
    ap.add_argument("--manifest", type=Path, default=HERE / "manifest.json")
    ap.add_argument("--out", type=Path)
    a = ap.parse_args()
    manifest = json.loads(a.manifest.read_text())
    result = {"manifest_sha256": hashlib.sha256(a.manifest.read_bytes()).hexdigest(),
              "source_sha256": manifest["source_sha256"], **check(manifest, load(a.data, manifest))}
    text = json.dumps(result, indent=1, sort_keys=True) + "\n"
    if a.out:
        a.out.write_text(text)
    print(text, end="")
    sys.exit(0 if result["passed"] else 1)


if __name__ == "__main__":
    main()
