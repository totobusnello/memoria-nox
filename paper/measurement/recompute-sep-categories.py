#!/usr/bin/env python3
"""Per-category nDCG@10 for the EverOS and Zep runs of 2026-09-10, with the corrected LoCoMo map.

Ledger row D30 (paper/publication/ipm/revision-divergences.md): §4.7 said the EverOS and Zep runs
"were not broken down by category". Their outputs carry per-query categories, and
`output-2026-09-10/_aggregate.md` prints a per-category table, but with the labeler's OLD LoCoMo map,
which permutes categories 1-4. This script applies exactly the method of
`paper/measurement/recompute-rc4-categories.py` (the source of Table 8) to the two September
outputs, and scores the two Table 8 arms beside them so the four columns come from one code path.

Method (same as recompute-rc4-categories.py): skip errored queries and queries with no gold; LoCoMo
bucket from the dataset's NATIVE integer category through DECLARED_MAP; LongMemEval bucket = the
stored label; nDCG@10 by the harness's own `aggregate.ndcg_at_k` (each id credited once).

Legs that must hold before a number is used:
  (1) every stored LoCoMo label equals OLD_MAP[native] (the question_id join is right);
  (2) the two rc4 arms reproduce Table 8 to 4 decimals (same code path as the paper's table);
  (3) each September arm's overall mean over all scored queries reproduces Table 7 to 4 decimals.

Data root: the outputs are not versioned (see eval/q4-comparison/MANIFESTO-LASTRO.json). Pass
--data-root to the checkout that holds them (default: this checkout).

Usage: python3 paper/measurement/recompute-sep-categories.py [--data-root PATH] [--out PATH]
Exit 0 = all legs hold; 1 = a leg failed.
"""
from __future__ import annotations

import argparse
import ast
import hashlib
import json
import sys
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
K = 10
OLD_MAP = {1: "single-hop", 2: "multi-hop", 3: "temporal", 4: "open-domain", 5: "adversarial"}
DECLARED_MAP = {1: "multi-hop", 2: "temporal", 3: "open-domain", 4: "single-hop", 5: "adversarial"}

TABLE8 = {
    "nox-mem (rc4)": {"single-hop": 0.5922, "multi-hop": 0.3641, "temporal": 0.5502,
                      "adversarial": 0.4370, "open-domain": 0.2592},
    "Mem0 (rc4)": {"single-hop": 0.5607, "multi-hop": 0.3218, "temporal": 0.4565,
                   "adversarial": 0.2930, "open-domain": 0.2351},
}
TABLE7_OVERALL = {"EverOS (2026-09-10)": 0.6455, "Zep (2026-09-10)": 0.4546}


def _list(v):
    if isinstance(v, list):
        return v
    if v in (None, "", "None"):
        return []
    return ast.literal_eval(v)


def _sha256(p: Path) -> str:
    h = hashlib.sha256()
    with p.open("rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--data-root", default=str(ROOT))
    ap.add_argument("--out", default=str(ROOT / "paper" / "measurement" / "out" / "recompute-sep-categories.json"))
    a = ap.parse_args()
    q4 = Path(a.data_root).resolve() / "eval" / "q4-comparison"
    sys.path.insert(0, str(ROOT / "eval" / "q4-comparison"))
    from aggregate import ndcg_at_k  # the harness's own metric

    inputs = {
        "nox-mem (rc4)": q4 / "output" / "rc4" / "nox_mem.json",
        "Mem0 (rc4)": q4 / "output" / "rc4" / "mem0.json",
        "EverOS (2026-09-10)": q4 / "output-2026-09-10" / "evermind.json",
        "Zep (2026-09-10)": q4 / "output-2026-09-10" / "zep.json",
    }
    native = {}
    for s in json.loads((q4 / "cache" / "raw" / "locomo10.json").read_text(encoding="utf-8")):
        for i, qa in enumerate(s["qa"]):
            native[f"{s['sample_id']}::q{i}"] = int(qa["category"])

    fails, result = [], {"k": K, "declared_locomo_map": DECLARED_MAP, "inputs": {}, "cells": {}, "overall": {}}
    for arm, path in inputs.items():
        payload = json.loads(path.read_text(encoding="utf-8"))
        result["inputs"][arm] = {"path": str(path.relative_to(q4.parents[1])), "sha256": _sha256(path),
                                 "n_queries": len(payload["queries"])}
        per, allv, join_bad, errors = defaultdict(list), [], 0, 0
        for q in payload["queries"]:
            if q.get("error") not in (None, "", "None"):
                errors += 1
                continue
            gold = set(_list(q.get("gold_chunk_ids")))
            if not gold:
                continue
            if q["dataset"] == "locomo":
                cat = native[q["question_id"]]
                if q.get("category") != OLD_MAP[cat]:
                    join_bad += 1
                bucket = DECLARED_MAP[cat]
            else:
                bucket = q.get("category") or "uncategorized"
            v = ndcg_at_k([str(r.get("id") or "") for r in _list(q.get("results"))], gold, K)
            per[bucket].append(v)
            allv.append(v)
        if join_bad:
            fails.append(f"{arm}: {join_bad} LoCoMo labels disagree with OLD_MAP[native]")
        result["cells"][arm] = {b: {"n": len(v), "ndcg10": round(sum(v) / len(v), 6)} for b, v in sorted(per.items())}
        result["overall"][arm] = {"n": len(allv), "errors": errors, "ndcg10": round(sum(allv) / len(allv), 6)}
        for b, want in TABLE8.get(arm, {}).items():
            got = result["cells"][arm].get(b, {}).get("ndcg10")
            if got is None or round(got, 4) != want:
                fails.append(f"{arm}/{b}: {got} != Table 8 {want}")
        if arm in TABLE7_OVERALL and round(result["overall"][arm]["ndcg10"], 4) != TABLE7_OVERALL[arm]:
            fails.append(f"{arm}: overall {result['overall'][arm]['ndcg10']} != Table 7 {TABLE7_OVERALL[arm]}")
    result["legs_hold"] = not fails
    out = Path(a.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(result, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    buckets = sorted({b for c in result["cells"].values() for b in c})
    print("bucket".ljust(14) + "".join(arm.split(" ")[0].rjust(10) for arm in inputs) + "      n")
    for b in buckets:
        row = [result["cells"][arm].get(b, {}) for arm in inputs]
        print(b.ljust(14) + "".join(f"{c.get('ndcg10', float('nan')):10.4f}" for c in row) + f"  {row[0].get('n')}")
    print("overall".ljust(14) + "".join(f"{result['overall'][arm]['ndcg10']:10.4f}" for arm in inputs))
    if fails:
        print("\n".join(fails), file=sys.stderr)
        return 1
    print("ok, all legs hold")
    return 0


if __name__ == "__main__":
    sys.exit(main())
