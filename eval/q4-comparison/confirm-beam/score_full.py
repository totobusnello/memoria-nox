"""Scoring and analysis entry point of the BEAM confirmation study (PROTOCOL.md v2.1 §4, §5; §12 Amendment 1).

  python3 score_full.py --root ROOT --run DIR --results FILE [--per-question FILE] [--workers N]
      ROOT: the primary root (prepare.py); DIR: the output directory of run_full.py. REFUSES (exit 3, nothing
      scored) unless every primary pair is executed: for every eligible question of the primary manifest in ROOT,
      arms B and C-k10 have a final trace-on state `valid` or `technical_failure` in DIR/search-states.jsonl (§6:
      if any primary pair is `not_executed`, no primary decision is made). Also refuses when any search ended in
      an integrity violation, or when the five arms of a question were not served the same query vector.

      Scorer (§4): the context of a search is the persisted `chunk_text` of its returned units (trace-on run, first
      valid attempt), joined by "\\n\\n", cut at 2k / 4k / 8k code points; credit only through the origin map of
      the store (built here from the snapshot and the eligible text, validated against chunk_text); EC, ER, Hit,
      message-view nDCG@10, EC@4k per gold-length stratum, optimistic ER@4k ceiling. A `technical_failure` is
      scored zero (§6).

      Analysis (§5), estimand: the mean over questions of C-k10 − B on EC@4k. Primary interval: cluster bootstrap
      by conversation stratified by split (default_rng(42), 10,000 resamples, percentile linear); decision rule:
      better only if the whole interval is above 0, worse only if below, otherwise "no difference shown";
      practically important only if the lower bound exceeds +0.03. Sensitivities: wild cluster bootstrap,
      question-level bootstrap (descriptive), complete pairs (both primary arms valid). Exploratory: C-dense,
      C-default, B-k10id each minus B and minus C-k10, same interval, unadjusted, no decision. Secondary outcomes
      (ER@4k, EC@2k, EC@8k, Hit@4k, nDCG@10) and the strata by gold length, split and question type: descriptive.
      Also the gold-length distribution, the share of gold messages longer than the budget per split, and the
      ER@4k ceiling.

      Writes FILE (aggregates) and, with --per-question, one row per question and arm (opaque question keys,
      BEAM conversation ids, scores and states; no conversation text).
"""
from __future__ import annotations

import argparse
import concurrent.futures as cf
import json
import sys
from pathlib import Path

import numpy as np

import analyze as an
import run_smoke as rs
import scorer as sc
import stores as st

ARMS = ("B", "C-k10", "C-dense", "C-default", "B-k10id")
PRIMARY = ("B", "C-k10")
EXPLORATORY = ("C-dense", "C-default", "B-k10id")
SECONDARY = ("ER@4k", "EC@2k", "EC@8k", "Hit@4k", "nDCG@10")
EXECUTED = ("valid", "technical_failure")
EXIT_REFUSED = 3


class Refused(Exception):
    pass


# ------------------------------------------------------------------------------------------------------
# states


def load_states(run: Path) -> dict[tuple[str, str, bool], dict]:
    """(qkey, arm, trace) -> final line. A search has at most one line (run_full never re-runs a final one)."""
    out = {}
    p = run / "search-states.jsonl"
    if not p.exists():
        return out
    for ln in p.read_text().splitlines():
        if not ln.strip():
            continue
        try:
            r = json.loads(ln)
        except json.JSONDecodeError:
            continue
        k = (r["qkey"], r["arm"], bool(r["trace"]))
        if k in out:
            raise Refused(f"two final lines for {k}")
        out[k] = r
    return out


def check_complete(questions: list[dict], states: dict) -> dict:
    """questions: [{qkey, ...}]. Counts per arm of the trace-on state; refuses when a primary pair is not
    executed, when any search is an integrity violation, or when a question's arms got different vectors."""
    counts = {arm: {} for arm in ARMS}
    missing_primary = []
    vec_mismatch = []
    for q in questions:
        shas = set()
        for arm in ARMS:
            s = states.get((q["qkey"], arm, True), {}).get("state", "not_executed")
            counts[arm][s] = counts[arm].get(s, 0) + 1
            if arm in PRIMARY and s not in EXECUTED:
                missing_primary.append((q["qkey"], arm, s))
            v = states.get((q["qkey"], arm, True), {}).get("vector_sha256")
            if v:
                shas.add(v)
        if len(shas) > 1:
            vec_mismatch.append(q["qkey"])
    integrity = [k for k, r in states.items() if r.get("state") == "integrity"]
    res = {"counts": counts, "primary_not_executed": len(missing_primary), "integrity": len(integrity),
           "vector_mismatch": len(vec_mismatch)}
    if missing_primary:
        raise Refused(f"{len(missing_primary)} primary (question, arm) searches not executed, e.g. {missing_primary[:3]}: "
                      "no primary decision (§6)")
    if integrity:
        raise Refused(f"{len(integrity)} searches ended in an integrity violation (the study stops, §6)")
    if vec_mismatch:
        raise Refused(f"{len(vec_mismatch)} questions were not served one query vector across arms")
    return res


# ------------------------------------------------------------------------------------------------------
# scoring


def zero_metrics(gold: list[int], lengths: dict[int, int]) -> dict:
    """A technical failure is scored zero (§6): nothing delivered."""
    return sc.question_metrics(gold, lengths, [], [])


def score_units(units: list[dict], cmap: dict[int, list], persisted: dict[int, str], gold: list[int], lengths: dict[int, int]) -> dict:
    ivs, texts = [], []
    for u in units:
        if u["id"] not in cmap:
            raise sc.IntegrityError(f"unit {u['id']} has no origin map")
        if persisted[u["id"]] != u["chunk_text"]:
            raise sc.IntegrityError(f"unit {u['id']}: returned chunk_text differs from the persisted one")
        ivs.append(cmap[u["id"]])
        texts.append(u["chunk_text"])
    return sc.question_metrics(gold, lengths, ivs, texts)


def score_conversation(args) -> list[dict]:
    """All questions x arms of one conversation (one process: the two store maps are built once)."""
    root, run, ck, entry, states = args
    root, run = Path(root), Path(run)
    tables, maps, persisted = {}, {}, {}
    for store_arm, sk in entry["stores"].items():
        t = json.loads((root / "scorer" / f"{sk}.json").read_text())
        tables[store_arm] = t
        contents = {m["pos"]: m["content"] for m in t["messages"]}
        texts = {f["key"]: st.eligible_file_text(t, f) for f in t["files"]}
        chunks = rs.snapshot_chunks(root / "stores" / sk)
        maps[store_arm] = sc.store_map(t, texts, chunks, contents)
        persisted[store_arm] = {cid: txt for rows in chunks.values() for cid, txt in rows}
    rows = []
    for q in tables["B"]["questions"]:
        lengths = {m["pos"]: m["length"] for m in tables["B"]["messages"]}
        gold = sorted(set(q["gold_pos"]))
        row = {"qkey": q["qkey"], "conversation": ck, "split": q["split"], "type": q["type"],
               "gold_lengths": [lengths[g] for g in gold], "states": {}, "metrics": {}}
        for arm in ARMS:
            store_arm = rs.ARMS[arm]
            s = states.get((q["qkey"], arm, True))
            state = s["state"] if s else "not_executed"
            row["states"][arm] = state
            if state == "valid":
                r = json.loads((run / "attempts" / f"{q['qkey']}.{arm}.t.{s['scored_attempt']}" / "result.json").read_text())
                if [u["id"] for u in r["units"]] != s["unit_ids"]:
                    raise sc.IntegrityError(f"{q['qkey']} {arm}: result.json differs from its state line")
                row["metrics"][arm] = score_units(r["units"], maps[store_arm], persisted[store_arm], gold, lengths)
            elif state == "technical_failure":
                row["metrics"][arm] = zero_metrics(gold, lengths)
            else:
                row["metrics"][arm] = None
        rows.append(row)
    return rows


# ------------------------------------------------------------------------------------------------------
# analysis (pure, on rows)


def _contrast(rows, a: str, b: str, metric: str = "EC@4k", complete_only: bool = False) -> dict:
    sel = [r for r in rows if r["metrics"].get(a) is not None and r["metrics"].get(b) is not None
           and (not complete_only or (r["states"][a] == "valid" and r["states"][b] == "valid"))]
    if not sel:
        return {"n_questions": 0}
    d = [r["metrics"][a][metric] - r["metrics"][b][metric] for r in sel]
    cl = [r["conversation"] for r in sel]
    sp = [r["split"] for r in sel]
    out = an.cluster_bootstrap(d, cl, sp)
    out["excluded_not_executed"] = len(rows) - len(sel) if not complete_only else None
    return out


def _mean(xs):
    return float(np.mean(xs)) if xs else None


def analyse(rows: list[dict]) -> dict:
    res: dict = {"n_questions": len(rows), "n_conversations": len({r["conversation"] for r in rows})}
    # primary
    d = [r["metrics"]["C-k10"]["EC@4k"] - r["metrics"]["B"]["EC@4k"] for r in rows]
    cl = [r["conversation"] for r in rows]
    sp = [r["split"] for r in rows]
    prim = an.cluster_bootstrap(d, cl, sp)
    comp = _contrast(rows, "C-k10", "B", complete_only=True)
    res["primary"] = {
        "outcome": "EC@4k", "contrast": "C-k10 - B",
        "means": {arm: _mean([r["metrics"][arm]["EC@4k"] for r in rows]) for arm in PRIMARY},
        "cluster_bootstrap_stratified": prim,
        "decision": an.decide(prim["lo"], prim["hi"]),
        "practical_importance": an.PRACTICAL,
        "sensitivity": {
            "wild_cluster_bootstrap": an.wild_cluster_bootstrap(d, cl),
            "question_bootstrap": an.question_bootstrap(d),
            "complete_pairs": {**comp, "decision_reading": an.decide(comp["lo"], comp["hi"]) if comp.get("n_questions") else None},
        },
    }
    # secondary (descriptive)
    res["secondary"] = {}
    for m in SECONDARY:
        res["secondary"][m] = {"means": {arm: _mean([r["metrics"][arm][m] for r in rows if r["metrics"].get(arm)]) for arm in ARMS},
                               "C-k10 - B (descriptive)": _contrast(rows, "C-k10", "B", m)}
    # exploratory: unadjusted, no decision
    res["exploratory"] = {"note": "unadjusted, no decision rule (§5)"}
    for arm in EXPLORATORY:
        for ref in PRIMARY:
            c = _contrast(rows, arm, ref)
            res["exploratory"][f"{arm} - {ref}"] = c
        res["exploratory"][f"{arm} mean EC@4k"] = _mean([r["metrics"][arm]["EC@4k"] for r in rows if r["metrics"].get(arm)])

    # strata (descriptive)
    def group(key):
        g = {}
        for r in rows:
            g.setdefault(key(r), []).append(r)
        return g

    def summary(sel):
        out = {"n_questions": len(sel)}
        for arm in ARMS:
            vals = [r["metrics"][arm]["EC@4k"] for r in sel if r["metrics"].get(arm)]
            out[f"EC@4k {arm}"] = _mean(vals)
        out["C-k10 - B"] = _mean([r["metrics"]["C-k10"]["EC@4k"] - r["metrics"]["B"]["EC@4k"] for r in sel])
        return out

    res["by_split"] = {k: summary(v) for k, v in sorted(group(lambda r: r["split"]).items(), key=lambda kv: an.SPLIT_ORDER.get(kv[0], 9))}
    res["by_type"] = {k: summary(v) for k, v in sorted(group(lambda r: r["type"]).items())}
    strata = {}
    for name in ("le2k", "2k-4k", "gt4k"):
        sel = [r for r in rows if name in r["metrics"]["B"]["EC@4k_by_stratum"]]
        out = {"n_questions": len(sel)}
        for arm in ARMS:
            vals = [r["metrics"][arm]["EC@4k_by_stratum"][name] for r in sel if r["metrics"].get(arm)]
            out[f"EC@4k {arm}"] = _mean(vals)
        out["C-k10 - B"] = _mean([r["metrics"]["C-k10"]["EC@4k_by_stratum"][name] - r["metrics"]["B"]["EC@4k_by_stratum"][name] for r in sel])
        strata[name] = out
    res["by_gold_length_stratum"] = strata
    # gold lengths and ER ceiling
    gl = {}
    for split, sel in group(lambda r: r["split"]).items():
        L = [x for r in sel for x in r["gold_lengths"]]
        gl[split] = {"gold_messages": len(L), "quantiles_0_25_50_75_100": [float(x) for x in np.percentile(L, [0, 25, 50, 75, 100])],
                     "share_over_4000": sum(1 for x in L if x > 4000) / len(L),
                     "er4k_ceiling_mean": _mean([r["metrics"]["B"]["ER@4k_ceiling"] for r in sel])}
    res["gold_lengths"] = gl
    res["er4k_ceiling_mean"] = _mean([r["metrics"]["B"]["ER@4k_ceiling"] for r in rows])
    return res


# ------------------------------------------------------------------------------------------------------


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--root", required=True)
    ap.add_argument("--run", required=True)
    ap.add_argument("--results", required=True)
    ap.add_argument("--per-question")
    ap.add_argument("--workers", type=int, default=4)
    a = ap.parse_args()
    root, run = Path(a.root).resolve(), Path(a.run).resolve()
    index = json.loads((root / "index.json").read_text())
    if any(e.get("part") != "primary" for e in index.values()):
        print("REFUSED: the root holds a non-primary conversation", file=sys.stderr)
        return EXIT_REFUSED
    questions = [q for e in index.values() for q in json.loads((root / "queries" / e["queries"]).read_text())]
    try:
        states = load_states(run)
        completeness = check_complete(questions, states)
    except Refused as e:
        print(f"REFUSED: {e}", file=sys.stderr)
        return EXIT_REFUSED
    by_conv = {}
    for (qk, arm, trace), r in states.items():
        if trace:
            by_conv.setdefault(r["conversation"], {})[(qk, arm, trace)] = r
    jobs = [(str(root), str(run), ck, e, by_conv.get(ck, {})) for ck, e in sorted(index.items())]
    rows = []
    with cf.ProcessPoolExecutor(max_workers=a.workers) as ex:
        for rr in ex.map(score_conversation, jobs):
            rows.extend(rr)
    res = {"protocol": "PROTOCOL.md v2.1 + §12 Amendment 1", "completeness": completeness, **analyse(rows)}
    Path(a.results).write_text(json.dumps(res, indent=1, sort_keys=True) + "\n")
    if a.per_question:
        with open(a.per_question, "w") as f:
            for r in rows:
                f.write(json.dumps({k: r[k] for k in ("qkey", "conversation", "split", "type", "states", "metrics")}, sort_keys=True) + "\n")
    p = res["primary"]
    print(json.dumps({"n_questions": res["n_questions"], "decision": p["decision"]}))
    return 0


if __name__ == "__main__":
    sys.exit(main())
