#!/usr/bin/env python3
"""Planning numbers for the memory-utility protocol (draft v0). Nothing here calls a provider.

Two parts:

1. ``--skill-eval DIR``: reads the run and grading files of the 2026-11-07 skill evaluation
   (kept outside git; layout ``DIR/runs/<run>/results.jsonl`` and ``DIR/grading/<run>.graded.jsonl``)
   and prints only aggregates: per-arm pass rates on the 36 kept K tasks, the SD over tasks of the
   paired per-task difference, the run-level discordance between arms (replica i against replica i),
   the between-task and within-task variance, and per-run notional cost and wall time. No task text,
   reply or query is read out. ``grader_invalid`` counts as neither pass nor fail (protocol section 6).

2. Power tables (pure arithmetic, stdlib only), printed always:
   - tasks needed for a paired difference of task means, n = ((z_a + z_b) * sd / delta)^2;
   - pairs needed for a paired binary outcome with one run per arm (McNemar, normal approximation,
     Connor 1987): n = (z_a*sqrt(p_d) + z_b*sqrt(p_d - delta^2))^2 / delta^2;
   - pairs needed to show non-inferiority of a paired binary outcome at margin m when the true
     difference is 0: n = (z_a1 + z_b)^2 * p_d / m^2, one-sided alpha 0.025.

Usage:
    python3 eval/memory-utility/planning.py [--skill-eval ~/nox-skill-eval] [--json OUT]
"""
from __future__ import annotations

import argparse
import collections
import json
import math
import os
import statistics as st
import sys
from statistics import NormalDist

Z = NormalDist().inv_cdf
EXCLUDED = {"K08", "K12", "K15", "K38"}  # leakage screen, skill-eval protocol section 8b
RUNS = [  # (run directory, label override); arms inside v1-main are S0/S1, inside v1-T is T
    ("v1-N", "N"),
    ("v1-Pplus-fix52", "P+"),
    ("v1-main", None),
    ("v1-T", None),
    ("v1-T2", "T2"),
]
COST_RUNS = ["v1-N", "v1-Pplus-fix52", "v1-main", "v1-T", "v1-T2", "W-main", "S-main"]


def n_tasks_mean_diff(sd: float, delta: float, alpha: float = 0.05, power: float = 0.80) -> int:
    """Tasks needed so a two-sided test of the mean paired difference detects delta."""
    return math.ceil(((Z(1 - alpha / 2) + Z(power)) * sd / delta) ** 2)


def n_pairs_mcnemar(p_disc: float, delta: float, alpha: float = 0.05, power: float = 0.80) -> int | None:
    """Pairs needed for McNemar (one run per arm) to detect delta at discordance p_disc."""
    if delta <= 0 or p_disc <= delta or p_disc - delta**2 <= 0:
        return None
    za, zb = Z(1 - alpha / 2), Z(power)
    return math.ceil((za * math.sqrt(p_disc) + zb * math.sqrt(p_disc - delta**2)) ** 2 / delta**2)


def n_pairs_noninferiority(p_disc: float, margin: float, alpha_one_sided: float = 0.025, power: float = 0.80) -> int:
    """Pairs needed to show the new arm is no worse than control by more than margin (true diff 0)."""
    return math.ceil((Z(1 - alpha_one_sided) + Z(power)) ** 2 * p_disc / margin**2)


def power_tables() -> dict:
    sds = [0.30, 0.36, 0.45]
    deltas = [0.05, 0.10, 0.15, 0.20]
    pds = [0.10, 0.20, 0.30, 0.45]
    ni_pds = [0.05, 0.10, 0.20]
    margins = [0.02, 0.05, 0.10]
    return {
        "tasks_mean_diff": {f"sd={s}": {f"delta={d}": n_tasks_mean_diff(s, d) for d in deltas} for s in sds},
        "pairs_mcnemar": {f"p_disc={p}": {f"delta={d}": n_pairs_mcnemar(p, d) for d in [0.03] + deltas} for p in pds},
        "pairs_noninferiority": {f"p_disc={p}": {f"margin={m}": n_pairs_noninferiority(p, m) for m in margins} for p in ni_pds},
    }


def _load(path: str) -> list[dict]:
    with open(path, encoding="utf-8") as fh:
        return [json.loads(line) for line in fh if line.strip()]


def skill_eval_aggregates(root: str) -> dict:
    runs, grades = [], {}
    for name, label in RUNS:
        for r in _load(os.path.join(root, "runs", name, "results.jsonl")):
            if label:
                r["arm"] = label
            runs.append(r)
        for g in _load(os.path.join(root, "grading", name + ".graded.jsonl")):
            grades[g["key"]] = g["verdict"]

    def verdict(r: dict) -> int | None:
        v = grades.get(r["run_id"])
        if v is None or v == "grader_invalid":
            return None
        return 1 if v == "pass" else 0

    kept = [r for r in runs if r["set"] == "K" and r["task"] not in EXCLUDED]
    tasks = sorted({r["task"] for r in kept})
    by = collections.defaultdict(lambda: collections.defaultdict(dict))
    for r in kept:
        v = verdict(r)
        if v is not None:
            by[r["task"]][r["arm"]][int(float(r["rep"]))] = v

    out: dict = {"n_tasks_kept": len(tasks), "arms": {}, "contrasts": {}, "variance": {}, "cost": {}}
    for arm in ["N", "S0", "S1", "T", "T2", "P+"]:
        vals = [v for t in tasks for v in by[t][arm].values()]
        out["arms"][arm] = {"graded_runs": len(vals), "pass_rate": round(sum(vals) / len(vals), 3)}

    def task_means(arm: str) -> dict:
        return {t: st.mean(by[t][arm].values()) for t in tasks if by[t][arm]}

    for a, b in [("T2", "S0"), ("S1", "S0"), ("T", "S0"), ("T2", "S1"), ("P+", "S0"), ("P+", "T2")]:
        ma, mb = task_means(a), task_means(b)
        common = [t for t in tasks if t in ma and t in mb]
        diffs = [ma[t] - mb[t] for t in common]
        pairs = disc = up = down = 0
        for t in common:
            for rep in set(by[t][a]) & set(by[t][b]):
                x, y = by[t][a][rep], by[t][b][rep]
                pairs += 1
                disc += x != y
                up += x == 1 and y == 0
                down += x == 0 and y == 1
        out["contrasts"][f"{a}-{b}"] = {
            "tasks": len(common),
            "mean_diff": round(st.mean(diffs), 3),
            "sd_task_diff": round(st.stdev(diffs), 3),
            "run_pairs": pairs,
            "discordant_share": round(disc / pairs, 3),
            "up": up,
            "down": down,
        }
    for arm in ["S0", "T2"]:
        means = [st.mean(by[t][arm].values()) for t in tasks if len(by[t][arm]) >= 2]
        out["variance"][arm] = {
            "between_task_var_of_means": round(st.pvariance(means), 3),
            "mean_within_task_var": round(st.mean(p * (1 - p) for p in means), 3),
            "tasks_with_mixed_replicas": sum(1 for t in tasks if 0 < sum(by[t][arm].values()) < len(by[t][arm])),
        }
    for name in COST_RUNS:
        path = os.path.join(root, "runs", name, "results.jsonl")
        if not os.path.exists(path):
            continue
        per_arm = collections.defaultdict(list)
        for r in _load(path):
            per_arm[r.get("arm", "?")].append(r)
        for arm, rs in per_arm.items():
            cost = sorted(float(r["cost_usd"]) for r in rs if r.get("cost_usd") not in (None, ""))
            wall = sorted(float(r["wall_s"]) for r in rs if r.get("wall_s") not in (None, ""))
            out["cost"][f"{name}/{arm}"] = {
                "runs": len(rs),
                "notional_usd_sum": round(sum(cost), 2),
                "notional_usd_mean": round(st.mean(cost), 3),
                "wall_s_median": round(st.median(wall)),
            }
    return out


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--skill-eval", help="directory of the 2026-11-07 skill-eval run data (outside git)")
    ap.add_argument("--json", help="write the result to this path")
    args = ap.parse_args()
    result = {"power": power_tables()}
    if args.skill_eval:
        result["skill_eval"] = skill_eval_aggregates(os.path.expanduser(args.skill_eval))
    text = json.dumps(result, indent=2, sort_keys=True)
    if args.json:
        with open(args.json, "w", encoding="utf-8") as fh:
            fh.write(text + "\n")
    print(text)
    return 0


if __name__ == "__main__":
    sys.exit(main())
