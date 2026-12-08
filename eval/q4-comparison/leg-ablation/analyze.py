#!/usr/bin/env python3
"""Analysis driver of the leg-ablation study (PROTOCOL.md §5, §2 step 1).

Imports the metric and bootstrap functions of ../lme-s/scorer.py unchanged. Per-question values come only from
the preserved per-attempt files (`attempts`, `arms`, `state`, the scorer table), never from `report.json`,
which is used only as the *target* of the reproduction (step 1, target b).

  --work DIR --reproduce [--committed-report FILE] [--out FILE]
      Stage 0 step 1. Target (a): per (store_key, arm) of the six LME_S arms, follow `state/<arm>/<sk>.json`
      to the scored attempt, read its `result.json`, reconcile state and ordered units with `arms/<arm>.jsonl`,
      recompute the per-question metrics with the historical `score_arm`. Target (b): from those records,
      recompute every per-arm mean, contrast and interval of `report.json` (`scorer.report`) and compare to
      the last digit. Exit 0 only if both targets match; otherwise 1 with the first differences listed.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Iterable

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "lme-s"))

import scorer  # noqa: E402  (unchanged historical scorer)
from scorer import (ScoringError, index_table, load_jsonl, ordered_keys, score_arm,  # noqa: E402,F401
                    validate_arm)

HISTORICAL_ARMS = tuple(scorer.ARMS)
# Names of the arms this study adds (PROTOCOL §4, §2 steps 3-4). Validated here; the scorer's own list stays untouched.
STAGE_D_ARMS = ("A0", "L-sem", "L-fts", "L-sem-p", "L-fts-p", "L-raw", "F1", "D1", "D2", "D3", "D4", "D-all",
                "F1xD-all", "R-w2", "R-k10", "NEG", "U1-hyb", "U1-sem", "U1-raw", "U1-D4")
STAGE0_ARMS = ("M0-fo-draw42", "M0-off-fo-draw42", "M0-fo-draw-mean", "M0-off-fo-draw-mean",
               "M0-fo-median", "M0-off-fo-median", "B-chunk")
NEW_ARMS = STAGE0_ARMS + STAGE_D_ARMS
WORK_MARK = "/w-full/"
MAX_DIFFS = 20


def check_arm_name(name: str) -> str:
    if name not in HISTORICAL_ARMS and name not in NEW_ARMS:
        raise ScoringError(f"unknown arm {name}")
    return name


def validate_new_arm(name: str, records: list[dict], table: dict[str, dict]) -> dict[str, dict]:
    """Same structural checks as `scorer.validate_arm` (called as is), for any arm name this study defines."""
    check_arm_name(name)
    return validate_arm(scorer.ARMS[0], records, table)


# --- paired contrast ---------------------------------------------------------------------------------

def paired_contrast(a: dict, b: dict, table: dict[str, dict], metric: str = "ndcg_session",
                    keys: list[str] | None = None) -> dict:
    """`scorer.contrast` on the common keys (store key pairing against the scorer table) + paired SD and n."""
    keys = list(keys) if keys is not None else ordered_keys(table)
    unknown = [k for k in keys if k not in table]
    if unknown:
        raise ScoringError(f"keys outside the scorer table: {unknown[:3]}")
    missing = [k for k in keys if k not in a or k not in b]
    if missing:
        raise ScoringError(f"keys missing from an arm: {missing[:3]}")
    res = scorer.contrast(a, b, table, keys, metric)
    if res.get("computed"):
        d = np.array([a[k][metric] - b[k][metric] for k in keys], dtype=float)
        res["paired_sd"] = float(d.std(ddof=1)) if len(d) > 1 else None
    return res


# --- loading the preserved run ----------------------------------------------------------------------------

def load_table(work: Path) -> dict[str, dict]:
    return index_table(load_jsonl(Path(work) / "input" / "scorer-table.jsonl"))


def remap(path: str, work: Path) -> Path:
    """State files store the absolute path of the original host; the restored copy lives under `work`."""
    i = path.find(WORK_MARK)
    if i < 0:
        raise ScoringError(f"attempt dir outside a w-full tree: {path}")
    return Path(work) / path[i + len(WORK_MARK):]


def attempt_record(work: Path, arm: str, sk: str) -> dict:
    """The export record of one (store, arm), rebuilt from `state` and the scored attempt's `result.json`
    (same fields as run_study.cmd_export)."""
    f = Path(work) / "state" / arm / f"{sk}.json"
    if not f.exists():
        return {"store_key": sk, "state": "not_executed", "units": []}
    st = json.loads(f.read_text())
    r = {"store_key": sk, "state": st["state"], "units": [], "attempts": len(st["attempts"])}
    if st["state"] == "valid":
        d = remap(st["attempts"][st["scored_attempt"] - 1]["dir"], work)
        res = json.loads((d / "result.json").read_text())
        r.update(units=res["units"], legs=res.get("legs"), requested_depth=res.get("requested_depth"),
                 returned=res.get("returned"))
    return r


def load_arms_file(work: Path, arm: str) -> list[dict]:
    return load_jsonl(Path(work) / "arms" / f"{arm}.jsonl")


# --- exact comparison --------------------------------------------------------------------------------------

def diff_json(a, b, path: str = "") -> list[str]:
    """Paths where two JSON values differ (exact: floats compared by value, which JSON round trips losslessly)."""
    out: list[str] = []
    if isinstance(a, dict) and isinstance(b, dict):
        for k in sorted(set(a) | set(b)):
            if k not in a:
                out.append(f"{path}/{k}: missing on the left")
            elif k not in b:
                out.append(f"{path}/{k}: missing on the right")
            else:
                out += diff_json(a[k], b[k], f"{path}/{k}")
    elif isinstance(a, list) and isinstance(b, list):
        if len(a) != len(b):
            out.append(f"{path}: length {len(a)} vs {len(b)}")
        else:
            for i, (x, y) in enumerate(zip(a, b)):
                out += diff_json(x, y, f"{path}[{i}]")
    elif type(a) is not type(b) or a != b:
        out.append(f"{path}: {a!r} vs {b!r}")
    return out


def to_json_value(obj):
    """Normalise python numbers as `json` would on a round trip (tuples to lists, etc.)."""
    return json.loads(json.dumps(obj, sort_keys=True))


# --- stage 0 step 1 ----------------------------------------------------------------------------------------

def reproduce_a(work: Path, table: dict[str, dict], arms: Iterable[str] = HISTORICAL_ARMS) -> dict:
    """Target (a): per-question reproduction. Returns the attempt-derived records and the differences."""
    rebuilt: dict[str, list[dict]] = {}
    diffs: dict[str, list[str]] = {}
    n_pairs = 0
    metric_diffs: dict[str, list[str]] = {}
    for arm in arms:
        recs = [attempt_record(work, arm, t["store_key"]) for t in sorted(table.values(), key=lambda r: r["question_id"])]
        rebuilt[arm] = recs
        hist = load_arms_file(work, arm)
        hist_by = {r["store_key"]: r for r in hist}
        d: list[str] = []
        if len(hist_by) != len(hist):
            d.append("arms file repeats a store key")
        if set(hist_by) != set(table):
            d.append(f"arms file store keys differ from the scorer table ({len(set(hist_by) ^ set(table))})")
        for r in recs:
            h = hist_by.get(r["store_key"])
            n_pairs += 1
            if h is None:
                continue
            dd = diff_json(r, h, r["store_key"])
            d += dd
        diffs[arm] = d
        a = validate_arm(arm, recs, table)
        h = validate_arm(arm, hist, table)
        sa, sh = score_arm(a, table), score_arm(h, table)
        metric_diffs[arm] = [f"{k}: {sa[k]!r} vs {sh[k]!r}" for k in sorted(sa) if sa[k] != sh[k]]
    ok = all(not v for v in diffs.values()) and all(not v for v in metric_diffs.values())
    return {"ok": ok, "pairs": n_pairs, "record_differences": {k: v[:MAX_DIFFS] for k, v in diffs.items() if v},
            "record_difference_counts": {k: len(v) for k, v in diffs.items()},
            "metric_differences": {k: v[:MAX_DIFFS] for k, v in metric_diffs.items() if v},
            "_records": rebuilt}


def reproduce_b(table: dict[str, dict], rebuilt: dict[str, list[dict]], target: dict) -> dict:
    rep = scorer.report(table, rebuilt)
    d = diff_json(to_json_value(rep), target)
    return {"ok": not d, "differences": d[:MAX_DIFFS], "difference_count": len(d)}


def reproduce(work: Path, committed_report: Path | None = None) -> dict:
    work = Path(work)
    table = load_table(work)
    a = reproduce_a(work, table)
    rebuilt = a.pop("_records")
    targets = {"restored_report_json": work / "report.json"}
    if committed_report is not None:
        targets["committed_report_json"] = Path(committed_report)
    b = {}
    for label, p in targets.items():
        b[label] = reproduce_b(table, rebuilt, json.loads(p.read_text()))
    ok = a["ok"] and all(v["ok"] for v in b.values())
    return {"ok": ok, "n_questions": len(table), "arms": list(HISTORICAL_ARMS), "target_a": a, "target_b": b}


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--work", required=True, type=Path, help="restored w-full directory")
    ap.add_argument("--reproduce", action="store_true")
    ap.add_argument("--committed-report", type=Path, help="committed copy of report.json (optional second target)")
    ap.add_argument("--out", type=Path)
    a = ap.parse_args(argv)
    if not a.reproduce:
        ap.error("nothing to do: pass --reproduce")
    res = reproduce(a.work, a.committed_report)
    text = json.dumps(res, indent=2, sort_keys=True)
    if a.out:
        a.out.parent.mkdir(parents=True, exist_ok=True)
        a.out.write_text(text + "\n")
    print(text if not res["ok"] else json.dumps({"ok": True, "n_questions": res["n_questions"],
                                                  "target_a_pairs": res["target_a"]["pairs"],
                                                  "target_b": {k: v["ok"] for k, v in res["target_b"].items()}}))
    return 0 if res["ok"] else 1


if __name__ == "__main__":
    sys.exit(main())
