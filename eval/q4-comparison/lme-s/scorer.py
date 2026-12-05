#!/usr/bin/env python3
"""Scorer of the LongMemEval_S study (PROTOCOL.md §5). The only code that produces reported numbers.

Inputs:
  --table scorer-table.jsonl   from build_input.py (store key -> question, gold, session map)
  --arm NAME=arm-output.jsonl  one per arm; NAME in ARMS
Arm output: one JSON record per store key:
  {"store_key": str, "state": "valid" | "technical_failure" | "not_executed",
   "units": [{"rank": int, "unit_id": str, "session_key": str, "score": float}, ...], ...}
`session_key` must come from the store's own origin (G5); the scorer checks it belongs to the
question. Extra fields (leg states, depth, attempts) are carried into the diagnostics.

Scores (§5): primary nDCG@10 in the SESSION view (first occurrence of each session in the returned
order, first 10 sessions, binary gain, ideal DCG over min(|gold|, 10)); NATIVE view (first 10
units, a repeated session gains zero at its repeated position, no re-fill); Hit@10 and Recall@10 in
the session view. A technical failure scores zero; a not-executed question has no score.

Intervals: a fresh numpy.random.default_rng(42) per contrast and set; idx = rng.integers(0, n,
size=(10000, n)); row means; numpy.percentile(..., [2.5, 97.5], method="linear"). Family resampling
draws base ids the same way and averages over the questions of the drawn families.
"""
from __future__ import annotations

import argparse
import json
import math
import sys
from collections import defaultdict
from pathlib import Path
from typing import Iterable

import numpy as np

ARMS = ("N-3.11.3", "N-3.11.2", "M0", "M0-off", "N-core", "B-sess")
PRIMARY = ("N-3.11.3", "M0")
EXPLORATORY = (("N-3.11.3", "N-3.11.2"), ("M0", "M0-off"), ("N-3.11.3", "N-core"),
               ("N-3.11.3", "B-sess"), ("M0", "B-sess"))
STATES = ("valid", "technical_failure", "not_executed")
K = 10
SEED = 42
RESAMPLES = 10_000
PRACTICAL = 0.03
ABS_SUFFIX = "_abs"


class ScoringError(ValueError):
    """Population, identity or integrity violation: the scorer refuses to produce numbers."""


# --- loading and validation ------------------------------------------------------------------------

def load_jsonl(path: Path) -> list[dict]:
    with open(path, encoding="utf-8") as f:
        return [json.loads(line) for line in f if line.strip()]


def index_table(rows: Iterable[dict]) -> dict[str, dict]:
    table: dict[str, dict] = {}
    for r in rows:
        if r["store_key"] in table:
            raise ScoringError(f"table: duplicated store key {r['store_key']}")
        if not set(r["gold_keys"]) <= set(r["sessions"]):
            raise ScoringError(f"table: {r['question_id']} gold outside its sessions")
        if not r["gold_keys"]:
            raise ScoringError(f"table: {r['question_id']} has no gold")
        table[r["store_key"]] = r
    return table


def validate_arm(name: str, records: list[dict], table: dict[str, dict]) -> dict[str, dict]:
    if name not in ARMS:
        raise ScoringError(f"unknown arm {name}")
    out: dict[str, dict] = {}
    for r in records:
        sk = r.get("store_key")
        if sk in out:
            raise ScoringError(f"{name}: duplicated store key {sk}")
        if sk not in table:
            raise ScoringError(f"{name}: store key {sk} not in the scorer table")
        state = r.get("state")
        if state not in STATES:
            raise ScoringError(f"{name}: {sk} invalid state {state!r}")
        units = r.get("units") or []
        if state != "valid" and units:
            raise ScoringError(f"{name}: {sk} is {state} but carries a list")
        if state == "valid":
            sessions = table[sk]["sessions"]
            ranks = [u["rank"] for u in units]
            if ranks != list(range(1, len(units) + 1)):
                raise ScoringError(f"{name}: {sk} ranks are not 1..n in order")
            ids = [u["unit_id"] for u in units]
            if len(ids) != len(set(ids)):
                raise ScoringError(f"{name}: {sk} repeats a unit id")
            for u in units:
                if u["session_key"] not in sessions:
                    raise ScoringError(f"{name}: {sk} unit {u['unit_id']} maps to a session of another question")
                sc = u.get("score")
                if sc is not None and not (isinstance(sc, (int, float)) and math.isfinite(sc)):
                    raise ScoringError(f"{name}: {sk} unit {u['unit_id']} has a non-finite score")
        out[sk] = r
    missing = set(table) - set(out)
    if missing:
        raise ScoringError(f"{name}: {len(missing)} store keys missing (population mismatch)")
    return out


# --- metrics ---------------------------------------------------------------------------------------

def session_view(units: list[dict], k: int = K) -> list[str]:
    seen, out = set(), []
    for u in units:
        s = u["session_key"]
        if s not in seen:
            seen.add(s)
            out.append(s)
            if len(out) == k:
                break
    return out


def _dcg(gains: list[int]) -> float:
    return sum(g / math.log2(i + 2) for i, g in enumerate(gains))


def ndcg(gains: list[int], n_gold: int, k: int = K) -> float:
    ideal = _dcg([1] * min(n_gold, k))
    return _dcg(gains[:k]) / ideal


def metrics(units: list[dict], gold: set[str]) -> dict[str, float]:
    sv = session_view(units)
    sv_gains = [1 if s in gold else 0 for s in sv]
    seen: set[str] = set()
    native_gains = []
    for u in units[:K]:
        s = u["session_key"]
        native_gains.append(1 if (s in gold and s not in seen) else 0)
        seen.add(s)
    return {
        "ndcg_session": ndcg(sv_gains, len(gold)),
        "ndcg_native": ndcg(native_gains, len(gold)),
        "hit_session": 1.0 if any(sv_gains) else 0.0,
        "recall_session": sum(sv_gains) / len(gold),
    }


ZERO = {"ndcg_session": 0.0, "ndcg_native": 0.0, "hit_session": 0.0, "recall_session": 0.0}


def score_arm(arm: dict[str, dict], table: dict[str, dict]) -> dict[str, dict | None]:
    """store key -> metrics (valid), zeros (technical failure) or None (not executed)."""
    out: dict[str, dict | None] = {}
    for sk, r in arm.items():
        if r["state"] == "valid":
            out[sk] = metrics(r["units"], set(table[sk]["gold_keys"]))
        elif r["state"] == "technical_failure":
            out[sk] = dict(ZERO)
        else:
            out[sk] = None
    return out


def diagnostics(arm: dict[str, dict], table: dict[str, dict]) -> dict:
    n_units, n_sess, reach10, first_gold, gold_any, per_session = [], [], 0, [], [], []
    valid = 0
    for sk, r in arm.items():
        if r["state"] != "valid":
            continue
        valid += 1
        units = r["units"]
        gold = set(table[sk]["gold_keys"])
        sessions = session_view(units, k=10**9)
        n_units.append(len(units))
        n_sess.append(len(sessions))
        reach10 += len(sessions) >= K
        ranks = [i + 1 for i, s in enumerate(sessions) if s in gold]
        if ranks:
            first_gold.append(ranks[0])
        gold_any.append(len(gold & set(sessions)) / len(gold))
        if sessions:
            per_session.append(len(units) / len(sessions))
    med = lambda xs: float(np.median(xs)) if xs else None  # noqa: E731
    states = defaultdict(int)
    for r in arm.values():
        states[r["state"]] += 1
    return {
        "states": dict(states),
        "units_returned_median": med(n_units),
        "distinct_sessions_median": med(n_sess),
        "share_reaching_10_sessions": reach10 / valid if valid else None,
        "first_gold_session_rank_median": med(first_gold),
        "questions_with_a_gold_session_in_list": len(first_gold),
        "share_of_gold_sessions_anywhere_mean": float(np.mean(gold_any)) if gold_any else None,
        "units_per_session_median": med(per_session),
    }


# --- intervals and decision -------------------------------------------------------------------------

def bootstrap(diffs: np.ndarray) -> tuple[float, float]:
    n = len(diffs)
    rng = np.random.default_rng(SEED)
    idx = rng.integers(0, n, size=(RESAMPLES, n))
    means = diffs[idx].mean(axis=1)
    lo, hi = np.percentile(means, [2.5, 97.5], method="linear")
    return float(lo), float(hi)


def bootstrap_families(diffs: np.ndarray, families: list[str]) -> tuple[float, float]:
    fam_ids = sorted(set(families))
    pos = {f: i for i, f in enumerate(fam_ids)}
    sums = np.zeros(len(fam_ids))
    sizes = np.zeros(len(fam_ids))
    for d, f in zip(diffs, families):
        sums[pos[f]] += d
        sizes[pos[f]] += 1
    F = len(fam_ids)
    rng = np.random.default_rng(SEED)
    idx = rng.integers(0, F, size=(RESAMPLES, F))
    means = sums[idx].sum(axis=1) / sizes[idx].sum(axis=1)
    lo, hi = np.percentile(means, [2.5, 97.5], method="linear")
    return float(lo), float(hi)


def decide(lo: float, hi: float) -> dict[str, str]:
    if lo > 0:
        direction = "higher"
    elif hi < 0:
        direction = "lower"
    else:
        direction = "no difference shown"
    if lo > PRACTICAL or hi < -PRACTICAL:
        practical = "practically important"
    elif direction != "no difference shown":
        practical = ("below practical importance" if (lo > 0 and hi < PRACTICAL) or (hi < 0 and lo > -PRACTICAL)
                     else "a difference, of uncertain practical importance")
    else:
        practical = f"interval [{lo:.4f}, {hi:.4f}] relative to ±{PRACTICAL}: no equivalence claimed"
    return {"direction": direction, "practical": practical}


def contrast(a: dict, b: dict, table: dict[str, dict], keys: list[str], metric: str,
             families: bool = False) -> dict:
    pairs = [(a[k], b[k]) for k in keys]
    if any(x is None or y is None for x, y in pairs):
        return {"computed": False, "reason": "a question is not executed in one of the arms"}
    diffs = np.array([x[metric] - y[metric] for x, y in pairs], dtype=float)
    if families:
        lo, hi = bootstrap_families(diffs, [table[k]["base_id"] for k in keys])
    else:
        lo, hi = bootstrap(diffs)
    return {"computed": True, "n": len(keys), "mean_a": float(np.mean([x[metric] for x, _ in pairs])),
            "mean_b": float(np.mean([y[metric] for _, y in pairs])), "diff": float(diffs.mean()),
            "ci95": [lo, hi], **decide(lo, hi)}


def ordered_keys(table: dict[str, dict]) -> list[str]:
    return sorted(table, key=lambda k: table[k]["question_id"])


def report(table: dict[str, dict], arms_raw: dict[str, list[dict]]) -> dict:
    arms = {n: validate_arm(n, recs, table) for n, recs in arms_raw.items()}
    scores = {n: score_arm(a, table) for n, a in arms.items()}
    keys = ordered_keys(table)
    non_abs = [k for k in keys if not table[k]["question_id"].endswith(ABS_SUFFIX)]
    out: dict = {"n_questions": len(keys), "arms": {}, "primary": None, "exploratory": {}}

    for n, a in arms.items():
        s = scores[n]
        executed = [k for k in keys if s[k] is not None]
        out["arms"][n] = {
            "mean_ndcg_session": float(np.mean([s[k]["ndcg_session"] for k in executed])) if executed else None,
            "technical_failure_rate": sum(a[k]["state"] == "technical_failure" for k in keys) / len(keys),
            "by_type": {t: float(np.mean([s[k]["ndcg_session"] for k in executed if table[k]["question_type"] == t]))
                        for t in sorted({table[k]["question_type"] for k in executed})},
            "diagnostics": diagnostics(a, table),
        }

    def block(x: str, y: str) -> dict:
        if x not in scores or y not in scores:
            return {"computed": False, "reason": "arm not run (dropped or cancelled)"}
        a, b = scores[x], scores[y]
        both_valid = [k for k in keys if arms[x][k]["state"] == "valid" and arms[y][k]["state"] == "valid"]
        fail = {k: {"f": 1.0 if arms[x][k]["state"] == "technical_failure" else 0.0} for k in keys}
        fail_b = {k: {"f": 1.0 if arms[y][k]["state"] == "technical_failure" else 0.0} for k in keys}
        return {
            "main": contrast(a, b, table, keys, "ndcg_session"),
            "sensitivity": {
                "native_view": contrast(a, b, table, keys, "ndcg_native"),
                "non_abstention_470": contrast(a, b, table, non_abs, "ndcg_session"),
                "families": contrast(a, b, table, keys, "ndcg_session", families=True),
                "hit_at_10": contrast(a, b, table, keys, "hit_session"),
                "recall_at_10": contrast(a, b, table, keys, "recall_session"),
                "complete_pairs": (contrast(a, b, table, both_valid, "ndcg_session") if both_valid
                                   else {"computed": False, "reason": "no complete pair"}),
                "technical_failure_rate_diff": contrast(fail, fail_b, table, keys, "f"),
            },
        }

    primary = block(*PRIMARY)
    if primary.get("main", {}).get("computed"):
        out["primary"] = {"contrast": f"{PRIMARY[0]} - {PRIMARY[1]}", **primary}
    else:
        out["primary"] = {"contrast": f"{PRIMARY[0]} - {PRIMARY[1]}", "decision": "no primary decision",
                          "reason": primary.get("reason") or primary.get("main", {}).get("reason")}
    for x, y in EXPLORATORY:
        out["exploratory"][f"{x} - {y}"] = block(x, y)
    return out


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--table", required=True, type=Path)
    ap.add_argument("--arm", action="append", default=[], help="NAME=path")
    ap.add_argument("--out", type=Path)
    a = ap.parse_args(argv)
    table = index_table(load_jsonl(a.table))
    arms_raw = {}
    for spec in a.arm:
        name, _, path = spec.partition("=")
        if name in arms_raw:
            raise ScoringError(f"arm {name} given twice")
        arms_raw[name] = load_jsonl(Path(path))
    rep = report(table, arms_raw)
    text = json.dumps(rep, indent=2, sort_keys=True)
    if a.out:
        a.out.write_text(text + "\n")
    print(text)
    return 0


if __name__ == "__main__":
    sys.exit(main())
