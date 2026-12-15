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


# --- stage D (PROTOCOL §5, §6) --------------------------------------------------------------------------------

METRICS = ("ndcg_session", "ndcg_native", "hit_session", "recall_session")
STAGE_D_PACKAGE = ("A0", "F1", "D1", "D2", "D3", "D4", "D-all", "F1xD-all", "NEG")
STAGE_D_OFFLINE = ("L-sem", "L-fts", "L-sem-p", "L-fts-p", "L-raw", "R-w2", "R-k10")
PARITY_DEPENDENT = ("L-sem-p", "L-fts-p", "R-w2", "R-k10")
REFERENCES = ("M0", "M0-off", "B-sess")
TRIO_ARMS = ("L-sem", "L-fts", "L-sem-p", "L-fts-p", "L-raw", "F1", "D1", "D2", "D3", "D4", "D-all", "F1xD-all",
             "R-w2", "R-k10")


def executed(scored: dict, keys: list[str]) -> list[str]:
    return [k for k in keys if scored.get(k) is not None]


def common_keys(table: dict[str, dict], *scored: dict) -> list[str]:
    """Common intersection of executed questions, in ascending question_id (the scorer's order)."""
    return [k for k in ordered_keys(table) if all(s.get(k) is not None for s in scored)]


def arm_summary(name: str, recs: dict[str, dict], scored: dict, table: dict[str, dict]) -> dict:
    states: dict[str, int] = {}
    for r in recs.values():
        states[r["state"]] = states.get(r["state"], 0) + 1
    ks = executed(scored, ordered_keys(table))
    means = {m: (float(np.mean([scored[k][m] for k in ks])) if ks else None) for m in METRICS}
    return {"arm": name, "states": states, "n_executed": len(ks), "means": means}


def contrast_all_metrics(a: dict, b: dict, table: dict[str, dict], keys: list[str]) -> dict:
    return {m: paired_contrast(a, b, table, m, keys) for m in METRICS} if keys else {"computed": False, "n": 0}


def interaction(f1xd: dict, dall: dict, f1: dict, a0: dict, table: dict[str, dict], metric: str = "ndcg_session") -> dict:
    """(F1xD-all - D-all) - (F1 - A0), per question, on the common intersection of the four arms."""
    keys = common_keys(table, f1xd, dall, f1, a0)
    if not keys:
        return {"computed": False, "n": 0}
    d = np.array([(f1xd[k][metric] - dall[k][metric]) - (f1[k][metric] - a0[k][metric]) for k in keys], dtype=float)
    lo, hi = scorer.bootstrap(d)
    return {"computed": True, "n": len(keys), "diff": float(d.mean()), "ci95": [lo, hi],
            "paired_sd": float(d.std(ddof=1)) if len(d) > 1 else None, **scorer.decide(lo, hi)}


def stability(scored: dict[str, dict], table: dict[str, dict], metric: str = "ndcg_session",
              resamples: int = scorer.RESAMPLES, seed: int = scorer.SEED, restrict: set | None = None) -> dict:
    """Family resamples (base ids), the same draws for every arm; in each, the arm(s) with the highest mean get
    the credit, split equally on exact ties. Arms with at least one executed question, on their common
    intersection (§5, §6)."""
    arms = [a for a, s in scored.items() if any(v is not None for v in s.values())]
    keys = common_keys(table, *(scored[a] for a in arms))
    if restrict is not None:
        keys = [k for k in keys if k in restrict]
    if not arms or not keys:
        return {"computable": False, "arms": arms, "n_questions": len(keys)}
    fams = sorted({table[k]["base_id"] for k in keys})
    pos = {f: i for i, f in enumerate(fams)}
    sizes = np.zeros(len(fams))
    sums = np.zeros((len(arms), len(fams)))
    for k in keys:
        j = pos[table[k]["base_id"]]
        sizes[j] += 1
        for i, a in enumerate(arms):
            sums[i, j] += scored[a][k][metric]
    rng = np.random.default_rng(seed)
    idx = rng.integers(0, len(fams), size=(resamples, len(fams)))
    means = sums[:, idx].sum(axis=2) / sizes[idx].sum(axis=1)  # arms x resamples
    best = means.max(axis=0)
    winners = means == best
    credit = (winners / winners.sum(axis=0)).sum(axis=1) / resamples
    return {"computable": True, "arms": arms, "n_questions": len(keys), "n_families": len(fams),
            "questions": keys, "families": fams, "resamples": resamples, "seed": seed,
            "share": {a: float(c) for a, c in zip(arms, credit)}}


def stage_d_report(table: dict[str, dict], stage_d: dict[str, list[dict]], refs: dict[str, list[dict]],
                   parity_pass: bool) -> dict:
    keys = ordered_keys(table)
    recs = {name: validate_new_arm(name, r, table) for name, r in stage_d.items()}
    if not parity_pass:
        for name in PARITY_DEPENDENT:
            recs.pop(name, None)
    scored = {name: score_arm(r, table) for name, r in recs.items()}
    rrec = {name: validate_arm(name, r, table) for name, r in refs.items()}
    rscored = {name: score_arm(r, table) for name, r in rrec.items()}
    out: dict = {"n_questions": len(keys), "parity_pass": parity_pass,
                 "arms": {n: arm_summary(n, recs[n], scored[n], table) for n in scored},
                 "references": {n: arm_summary(n, rrec[n], rscored[n], table) for n in rscored}}
    a0 = scored["A0"]
    vs = {}
    for name, s in scored.items():
        if name == "A0":
            continue
        ks = common_keys(table, s, a0)
        both_valid = [k for k in ks if recs[name][k]["state"] == "valid" and recs["A0"][k]["state"] == "valid"]
        vs[name] = {"all_executed": contrast_all_metrics(s, a0, table, ks),
                    "complete_pairs_ndcg_session": paired_contrast(s, a0, table, "ndcg_session", both_valid) if both_valid else None,
                    "n_complete_pairs": len(both_valid)}
    out["vs_A0"] = vs
    if all(n in scored for n in ("F1xD-all", "D-all", "F1")):
        out["interaction_F1xD-all"] = interaction(scored["F1xD-all"], scored["D-all"], scored["F1"], a0, table)
    trios = {}
    for r, rs in rscored.items():
        for x in TRIO_ARMS:
            if x not in scored:
                continue
            ks = common_keys(table, a0, rs, scored[x])
            m = "ndcg_session"
            trios[f"{x}|{r}"] = {"n": len(ks), "A0-R": paired_contrast(a0, rs, table, m, ks),
                                 "X-A0": paired_contrast(scored[x], a0, table, m, ks),
                                 "X-R": paired_contrast(scored[x], rs, table, m, ks)}
        ks = common_keys(table, a0, rs)
        trios[f"A0|{r}"] = {"n": len(ks), "A0-R": paired_contrast(a0, rs, table, "ndcg_session", ks)}
    out["position_vs_references"] = trios
    stab_arms = {n: s for n, s in scored.items() if n != "NEG"}
    out["stability"] = stability(stab_arms, table)
    return out



# --- U1 arms (PROTOCOL §4-§6, amendment 1) ---------------------------------------------------------------------

U1_ARMS = ("U1-hyb", "U1-sem", "U1-raw", "U1-D4")
U1_FAILING = ("U1-hyb", "U1-sem", "U1-D4")  # searches that can be technical failures (vec0 k limit, amendment 1)
# (label, [(sign, arm), ...]) per question; contrasts with four terms are `(a - b) - (c - d)`
U1_CONTRASTS = (
    ("U1-hyb - A0", [(1, "U1-hyb"), (-1, "A0")]),
    ("U1-sem - L-sem", [(1, "U1-sem"), (-1, "L-sem")]),
    ("U1-raw - L-raw", [(1, "U1-raw"), (-1, "L-raw")]),
    ("(U1-raw - L-raw) - (U1-hyb - A0)", [(1, "U1-raw"), (-1, "L-raw"), (-1, "U1-hyb"), (1, "A0")]),
    ("U1-D4 - U1-hyb", [(1, "U1-D4"), (-1, "U1-hyb")]),
)


def diff_vector(terms: list, scored: dict, keys: list[str], metric: str) -> np.ndarray:
    return np.array([sum(sg * scored[a][k][metric] for sg, a in terms) for k in keys], dtype=float)


def terms_stats(terms: list, scored: dict, keys: list[str], metric: str) -> dict:
    """Paired mean, interval (scorer.bootstrap, seed 42, 10,000), paired SD, decision on `keys`."""
    if not keys:
        return {"computed": False, "n": 0}
    d = diff_vector(terms, scored, keys, metric)
    lo, hi = scorer.bootstrap(d)
    return {"computed": True, "n": len(keys), "diff": float(d.mean()), "ci95": [lo, hi],
            "paired_sd": float(d.std(ddof=1)) if len(d) > 1 else None, **scorer.decide(lo, hi)}


def key_sets(table: dict, recs: dict, scored: dict, arms: list[str], conforming: set | None) -> dict[str, list[str]]:
    """`all`: common executed (technical failures scored zero); `complete`: also every U1 search among `arms` valid;
    `conforming*`: restricted to the questions where every turn is exactly one chunk (U-unit)."""
    base = common_keys(table, *(scored[a] for a in arms))
    comp = [k for k in base if all(recs[a][k]["state"] == "valid" for a in arms if a in U1_FAILING)]
    out = {"all": base, "complete": comp}
    if conforming is not None:
        out["conforming"] = [k for k in base if k in conforming]
        out["conforming_complete"] = [k for k in comp if k in conforming]
    return out


def u1_report(table: dict, stage_d: dict, u1: dict, refs: dict, conforming: set | None) -> dict:
    recs = {n: validate_new_arm(n, r, table) for n, r in {**stage_d, **u1}.items()}
    scored = {n: score_arm(r, table) for n, r in recs.items()}
    rrec = {n: validate_arm(n, r, table) for n, r in refs.items()}
    rscored = {n: score_arm(r, table) for n, r in rrec.items()}
    out: dict = {"n_questions": len(table), "conforming_questions": None if conforming is None else len(conforming),
                 "arms": {n: arm_summary(n, recs[n], scored[n], table) for n in u1}, "contrasts": {}, "trios": {}}
    for label, terms in U1_CONTRASTS:
        arms = [a for _, a in terms]
        ks = key_sets(table, recs, scored, arms, conforming)
        out["contrasts"][label] = {sub: {m: terms_stats(terms, scored, k, m) for m in METRICS} for sub, k in ks.items()}
    for x in U1_ARMS:
        for r, rs in rscored.items():
            sc = {**scored, "_ref": rs}
            ks = key_sets(table, recs, sc, ["A0", x, "_ref"], conforming)
            entry = {}
            for sub, k in ks.items():
                entry[sub] = {"n": len(k),
                              **{lab: terms_stats(t, sc, k, "ndcg_session")
                                 for lab, t in (("A0-R", [(1, "A0"), (-1, "_ref")]), ("X-A0", [(1, x), (-1, "A0")]),
                                                ("X-R", [(1, x), (-1, "_ref")]))}}
            out["trios"][f"{x}|{r}"] = entry
    stab_arms = {n: s for n, s in scored.items() if n != "NEG"}
    comp = {k for k in ordered_keys(table) if all(recs[a][k]["state"] == "valid" for a in U1_FAILING)}
    out["stability"] = _stability_pub(stability(stab_arms, table))
    out["stability_complete_pairs"] = _stability_pub(stability(stab_arms, table, restrict=comp))
    return out


def _stability_pub(st: dict) -> dict:
    """Publishable form: the population is listed (arms, questions, families) under names the collector keeps."""
    if not st.get("computable"):
        return st
    st = dict(st)
    st["included_questions"] = st.pop("questions")
    st["included_families"] = st.pop("families")
    return st


def conforming_from_gates(gates: dict) -> set:
    """U-unit: questions where every turn file holds exactly one chunk (no file with zero or 2+ chunks)."""
    return {sk for sk, g in gates["per_question"].items() if g["zero"] == 0 and g["two_plus"] == 0}


# --- gold displacement with the step, from traces (host side: needs the traces and the stores) --------------

PIPE = ("fused", "cut", "L1", "L2", "L3", "L4")


def session_rank(ids: list, sess_of: dict, session: str):
    seen: list[str] = []
    for i in ids:
        s = sess_of.get(i)
        if s is None or s in seen:
            continue
        seen.append(s)
        if s == session:
            return len(seen)
    return None


def displacement_from_trace(trace: dict, sess_of: dict, gold: list[str], k: int = scorer.K) -> list[dict]:
    """Per gold session: its session-view rank in each leg list and after each pipeline step, and the step at
    which it first fell outside the top k (or `legs` when the fused order already had it outside)."""
    layers = {l["layer"]: l["output"] for l in (trace.get("dedupe") or {}).get("layers", [])}
    lists = {"fts": trace["fts"][0]["returned"] if trace.get("fts") else [], "dense": trace["dense"]["returned"],
             "fused": trace["fusion"]["order"], "cut": trace["fusion"]["preDedupIds"],
             **{L: layers.get(L, []) for L in ("L1", "L2", "L3")}, "L4": trace["final"]}
    out = []
    for g in gold:
        ranks = {name: session_rank(ids, sess_of, g) for name, ids in lists.items()}
        out_of = lambda r: r is None or r > k  # noqa: E731
        step = None
        if out_of(ranks["L4"]):
            if out_of(ranks["fused"]):
                step = "legs_both" if out_of(ranks["fts"]) and out_of(ranks["dense"]) else "fusion"
            else:
                for prev, cur in zip(PIPE, PIPE[1:]):
                    if not out_of(ranks[prev]) and out_of(ranks[cur]):
                        step = cur
                        break
        moved = [cur for prev, cur in zip(PIPE, PIPE[1:]) if ranks[prev] != ranks[cur]]
        out.append({"session": g, "ranks": ranks, "outside_top_k_step": step, "moved_at": moved})
    return out


TRACED_ARMS = ("A0", "F1", "D1", "D2", "D3", "D4", "D-all", "F1xD-all", "NEG")


def displacement(table: dict[str, dict], staged: Path, restore: Path, arms=TRACED_ARMS) -> tuple[dict, dict]:
    """Per traced arm: every gold session's ranks per step (per question, host only) and a summary."""
    import sqlite3
    per_q: dict[str, dict] = {}
    summary: dict[str, dict] = {}
    sess_cache: dict[str, dict] = {}
    for arm in arms:
        steps: dict[str, int] = {}
        moved: dict[str, int] = {}
        n_gold = n_out = 0
        for sk in ordered_keys(table):
            f = staged / "state" / arm / f"{sk}.json"
            if not f.exists():
                continue
            st = json.loads(f.read_text())
            if st["state"] != "valid":
                continue
            tr = json.loads((Path(st["dir"]) / "trace.jsonl").read_text().split("\n")[0])  # not splitlines(): chunk text may hold U+2028 or U+0085
            if sk not in sess_cache:
                con = sqlite3.connect(f"file:{restore / 'stores' / 'nox' / sk / 'snapshot.db'}?mode=ro&immutable=1", uri=True)
                sess_cache[sk] = {i: sf.removeprefix("corpus/").removesuffix(".md") for i, sf in con.execute("SELECT id, source_file FROM chunks")}
                con.close()
            d = displacement_from_trace(tr, sess_cache[sk], table[sk]["gold_keys"])
            per_q.setdefault(arm, {})[sk] = d
            for g in d:
                n_gold += 1
                if g["outside_top_k_step"]:
                    n_out += 1
                    steps[g["outside_top_k_step"]] = steps.get(g["outside_top_k_step"], 0) + 1
                for m in g["moved_at"]:
                    moved[m] = moved.get(m, 0) + 1
        summary[arm] = {"gold_sessions": n_gold, "outside_top10_final": n_out, "step_where_it_left_top10": steps,
                        "gold_sessions_whose_rank_changed_at": moved}
    return summary, per_q


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--work", required=True, type=Path, help="restored w-full directory")
    ap.add_argument("--reproduce", action="store_true")
    ap.add_argument("--committed-report", type=Path, help="committed copy of report.json (optional second target)")
    ap.add_argument("--stage-d", type=Path, help="stage D work dir (arms/, gates-all.json); stage 0 step 1 runs first")
    ap.add_argument("--displacement-out", type=Path, help="with --stage-d: per-question displacement (host only)")
    ap.add_argument("--u1", type=Path, help="with --stage-d: U1 search dir (arms/, gates from --u1-gates) -> U1 report")
    ap.add_argument("--u1-gates", type=Path, help="U1 ingest gates.json (U-unit per-question counts)")
    ap.add_argument("--out", type=Path)
    a = ap.parse_args(argv)
    if not a.reproduce and not a.stage_d:
        ap.error("nothing to do: pass --reproduce and/or --stage-d")
    if a.u1 and not (a.stage_d and a.u1_gates):
        ap.error("--u1 needs --stage-d and --u1-gates")
    res = reproduce(a.work, a.committed_report)
    if a.stage_d and res["ok"]:
        table = load_table(a.work)
        gates = json.loads((a.stage_d / "gates-all.json").read_text())
        arms = {n: load_jsonl(a.stage_d / "arms" / f"{n}.jsonl") for n in STAGE_D_PACKAGE + STAGE_D_OFFLINE
                if (a.stage_d / "arms" / f"{n}.jsonl").exists()}
        refs = {n: load_arms_file(a.work, n) for n in REFERENCES + ("N-3.11.3",)}
        if a.u1:
            u1arms = {n: load_jsonl(a.u1 / "arms" / f"{n}.jsonl") for n in U1_ARMS}
            conf = conforming_from_gates(json.loads(a.u1_gates.read_text()))
            if not gates["offline_parity"]["pass"]:
                arms = {n: r for n, r in arms.items() if n not in PARITY_DEPENDENT}
            res = {"ok": True, "stage0_step1": {"ok": True}, "u1": u1_report(table, arms, u1arms, {n: refs[n] for n in REFERENCES}, conf)}
            text = json.dumps(res, indent=2, sort_keys=True)
            if a.out:
                a.out.parent.mkdir(parents=True, exist_ok=True)
                a.out.write_text(text + "\n")
            print(json.dumps({"ok": True}))
            return 0
        rep = stage_d_report(table, arms, refs, gates["offline_parity"]["pass"])
        summ, per_q = displacement(table, a.stage_d, a.work)
        rep["displacement"] = summ
        if a.displacement_out:
            a.displacement_out.write_text(json.dumps(per_q))
        res = {"ok": True, "stage0_step1": {"ok": True}, "stage_d": rep}
    text = json.dumps(res, indent=2, sort_keys=True)
    if a.out:
        a.out.parent.mkdir(parents=True, exist_ok=True)
        a.out.write_text(text + "\n")
    if a.stage_d:
        print(json.dumps({"ok": res["ok"]}))
    else:
        print(text if not res["ok"] else json.dumps({"ok": True, "n_questions": res["n_questions"],
                                                      "target_a_pairs": res["target_a"]["pairs"],
                                                      "target_b": {k: v["ok"] for k, v in res["target_b"].items()}}))
    return 0 if res["ok"] else 1


if __name__ == "__main__":
    sys.exit(main())
