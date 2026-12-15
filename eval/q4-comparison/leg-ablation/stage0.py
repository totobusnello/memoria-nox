#!/usr/bin/env python3
"""Stage 0 of the leg-ablation protocol (PROTOCOL.md §2 steps 2-4). Offline: no provider call, no network.

  stage0.py --work DIR --out DIR [--steps 2,3,4] [--workers N]

DIR is the restored `w-full` tree. Writes one JSON per step into --out. Steps 3 and 4 are session-view only.
Step 1 (the reproduction gate) lives in analyze.py; this script runs it first and stops if it fails.

Step 2  gold displacement of every gold session, final rankings of N-3.11.3, M0, M0-off, N-core, B-sess
        (the step that moved a session is unavailable for these historical arms).
Step 3  first-occurrence controls of M0 and M0-off: (a) one drawn turn per session (seed 42 per question,
        numpy.random.default_rng; sensitivity: mean over seeds 42-141), (b) median-rank rule; coverage.
Step 4  B-sess reproduction (500/500 or B-chunk is not run), then B-chunk: an in-memory FTS5 index over the
        persisted `chunk_text` of the N-3.11.3 store; contrast B-chunk - B-sess.
"""
from __future__ import annotations

import argparse
import json
import re
import sqlite3
import sys
import tempfile
from multiprocessing import Pool
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent / "lme-s"))

import analyze  # noqa: E402
import scorer  # noqa: E402

SEED = 42
SEEDS = range(42, 142)           # sensitivity: 100 draws
GOLD_ARMS = ("N-3.11.3", "M0", "M0-off", "N-core", "B-sess")
NOX_SOURCE = re.compile(r"^corpus/([0-9a-f]{12})\.md$")   # run_study.NOX_SOURCE
CHUNK_SCHEMA = "CREATE VIRTUAL TABLE c USING fts5(text, tokenize='unicode61 remove_diacritics 2')"
REPORTED = ("ndcg_session", "hit_session", "recall_session")


# --- helpers ----------------------------------------------------------------------------------------------

def unit(rank: int, unit_id: str, session_key: str) -> dict:
    return {"rank": rank, "unit_id": unit_id, "session_key": session_key}


def number(units: list[dict]) -> list[dict]:
    return [unit(i + 1, u["unit_id"], u["session_key"]) for i, u in enumerate(units)]


def append_absent(units: list[dict], sessions: list[str]) -> list[dict]:
    """Sessions that do not appear in `units`, appended once each in ascending session key."""
    present = {u["session_key"] for u in units}
    tail = [unit(0, f"absent:{s}", s) for s in sorted(sessions) if s not in present]
    return number(list(units) + tail)


# --- step 3: first-occurrence controls -------------------------------------------------------------------

def population(memory_map: dict) -> dict[str, list[int]]:
    """session key -> turn indices persisted, canonical order (session key, turn index)."""
    pop: dict[str, list[int]] = {}
    for v in memory_map.values():
        pop.setdefault(v["session_key"], []).append(int(v["turn"]))
    return {s: sorted(pop[s]) for s in sorted(pop)}


def draw_turns(pop: dict[str, list[int]], seed: int = SEED) -> dict[str, int]:
    """One turn per session, uniformly at random: a fresh default_rng(seed); sessions in ascending key, one
    `integers(0, n)` call each over the session's turns in ascending turn index."""
    rng = np.random.default_rng(seed)
    return {s: pop[s][int(rng.integers(0, len(pop[s])))] for s in sorted(pop)}


def unit_turns(units: list[dict], memory_map: dict) -> list[tuple[dict, int]]:
    out = []
    for u in units:
        m = memory_map.get(u["unit_id"])
        if m is None or m["session_key"] != u["session_key"]:
            raise scorer.ScoringError(f"unit {u['unit_id']} is not in the store map or maps to another session")
        out.append((u, int(m["turn"])))
    return out


def draw_ranking(units: list[dict], memory_map: dict, drawn: dict[str, int], sessions: list[str]) -> list[dict]:
    """(a) The arm's ranking restricted to the drawn turns, order kept; a drawn turn absent from the ranking
    leaves its session absent; absent sessions appended in ascending key."""
    kept = [u for u, t in unit_turns(units, memory_map) if drawn.get(u["session_key"]) == t]
    return append_absent(number(kept), sessions)


def median_ranking(units: list[dict], sessions: list[str]) -> list[dict]:
    """(b) Each session at the median rank of its returned turns (even count: the lower middle); ties by
    session key; sessions with no returned turn appended in key order."""
    ranks: dict[str, list[tuple[int, str]]] = {}
    for u in units:
        ranks.setdefault(u["session_key"], []).append((u["rank"], u["unit_id"]))
    placed = []
    for s, rs in ranks.items():
        rs.sort()
        med = rs[(len(rs) - 1) // 2]
        placed.append((med[0], s, med[1]))
    placed.sort(key=lambda x: (x[0], x[1]))
    return append_absent(number([unit(0, uid, s) for _, s, uid in placed]), sessions)


def collapsed_record(sk: str, state: str, units: list[dict]) -> dict:
    return {"store_key": sk, "state": state, "units": units if state == "valid" else []}


# --- scoring of derived lists ----------------------------------------------------------------------------

def score_arm_records(name: str, records: list[dict], table: dict) -> dict[str, dict | None]:
    return scorer.score_arm(analyze.validate_new_arm(name, records, table), table)


def contrast_rows(scores: dict[str, dict], pairs: list[tuple[str, str]], table: dict, keys: list[str]) -> list[dict]:
    rows = []
    for x, y in pairs:
        row = {"contrast": f"{x} - {y}"}
        for m in REPORTED:
            row[m] = analyze.paired_contrast(scores[x], scores[y], table, m, keys)
        rows.append(row)
    return rows


def arm_means(scores: dict[str, dict], keys: list[str]) -> dict:
    out = {}
    for a, s in scores.items():
        ex = [k for k in keys if s.get(k) is not None]
        out[a] = {"n": len(ex), **{m: (float(np.mean([s[k][m] for k in ex])) if ex else None) for m in REPORTED}}
    return out


def reported(m: dict | None) -> dict | None:
    return None if m is None else {k: m[k] for k in REPORTED}


def map_path(work: Path, arm: str, sk: str) -> Path:
    """M0 and M0-off read one ingest (run_study.SYSTEM maps both to "m0"): stores/m0/<store key>."""
    return Path(work) / "stores" / "m0" / sk / "memory-map.json"


# --- step 3 ----------------------------------------------------------------------------------------------

def step3(work: Path, table: dict, hist: dict[str, dict[str, dict]], keys: list[str]) -> dict:
    """First-occurrence controls. M0 and M0-off share one ingest (run_study.SYSTEM), so one store map and
    one drawn turn per session serve both."""
    variants = ("draw42", "draw-mean", "median")
    recs: dict[str, list[dict]] = {f"{a}-fo-{v}": [] for a in ("M0", "M0-off") for v in variants}
    seed_means: dict[str, dict[str, dict]] = {a: {} for a in ("M0", "M0-off")}
    cov: dict[str, list[dict]] = {"M0": [], "M0-off": []}
    for sk in keys:
        sessions = sorted(table[sk]["sessions"])
        mm = json.loads(map_path(Path(work), "M0", sk).read_text())
        pop = population(mm)
        drawn = {seed: draw_turns(pop, seed) for seed in SEEDS}
        gold = set(table[sk]["gold_keys"])
        for a in ("M0", "M0-off"):
            h = hist[a][sk]
            valid = h["state"] == "valid"
            c = {"store_key": sk, "turns_persisted": len(mm), "state": h["state"],
                 "turns_returned": len(h["units"]) if valid else None}
            cov[a].append(c)
            recs[f"{a}-fo-draw42"].append(collapsed_record(
                sk, h["state"], draw_ranking(h["units"], mm, drawn[SEED], sessions) if valid else []))
            recs[f"{a}-fo-median"].append(collapsed_record(
                sk, h["state"], median_ranking(h["units"], sessions) if valid else []))
            # sensitivity: per-question mean of the metrics over the 100 draws; the list stored is the seed-42 one
            recs[f"{a}-fo-draw-mean"].append(collapsed_record(
                sk, h["state"], draw_ranking(h["units"], mm, drawn[SEED], sessions) if valid else []))
            if valid:
                ms = [scorer.metrics(draw_ranking(h["units"], mm, drawn[s], sessions), gold) for s in SEEDS]
                seed_means[a][sk] = {m: float(np.mean([x[m] for x in ms])) for m in REPORTED}
    scores: dict[str, dict] = {}
    for a in GOLD_ARMS:
        scores[a] = scorer.score_arm(hist[a], table)
    for name, r in recs.items():
        scores[name] = score_arm_records(name, r, table)
    for a in ("M0", "M0-off"):  # replace the seed-42 scores by the mean over seeds 42-141
        name = f"{a}-fo-draw-mean"
        for sk, m in seed_means[a].items():
            scores[name][sk] = m
    pairs = [("N-3.11.3", "M0"), ("M0", "M0-off")]
    for v in variants:
        m0, off = f"M0-fo-{v}", f"M0-off-fo-{v}"
        pairs += [(m0, "M0"), (off, "M0-off"), ("N-3.11.3", m0), ("N-3.11.3", off), (m0, off)]
    summ = {}
    for a, rows in cov.items():
        pers = [r["turns_persisted"] for r in rows]
        ret = [r["turns_returned"] for r in rows if r["turns_returned"] is not None]
        summ[a] = {"questions": len(rows), "turns_persisted_total": int(sum(pers)),
                   "turns_returned_total": int(sum(ret)), "turns_persisted_median": float(np.median(pers)),
                   "turns_returned_median": float(np.median(ret)) if ret else None,
                   "questions_not_every_persisted_turn_returned": sum(
                       r["turns_returned"] is not None and r["turns_returned"] < r["turns_persisted"] for r in rows)}
    return {"label": "exploratory, post-selection; historical arms are the LME_S preserved outputs; controls "
                     "are derived lists (session view only)",
            "draw": {"seed": SEED, "sensitivity_seeds": [SEEDS.start, SEEDS.stop - 1],
                     "sensitivity": "per-question mean of the metrics over the 100 draws"},
            "coverage": summ, "arm_means": arm_means(scores, keys),
            "contrasts": contrast_rows(scores, pairs, table, keys),
            "per_question": {a: {sk: reported(s[sk]) for sk in keys} for a, s in scores.items()
                             if a.endswith(("draw42", "draw-mean", "median"))}}


# --- step 2 ----------------------------------------------------------------------------------------------

def gold_displacement(units: list[dict], gold: set[str]) -> list[dict]:
    """Per gold session: rank in the session view, rank of its first unit, and the units/sessions above it,
    split into gold and distractor."""
    sv = scorer.session_view(units, k=10**9)
    first = {}
    for i, u in enumerate(units):
        first.setdefault(u["session_key"], i)
    out = []
    for g in sorted(gold):
        if g not in first:
            out.append({"gold_session": g, "present": False})
            continue
        i = first[g]
        above = units[:i]
        r = sv.index(g)
        sess_above = sv[:r]
        out.append({"gold_session": g, "present": True, "session_rank": r + 1, "first_unit_rank": i + 1,
                    "units_above": len(above),
                    "units_above_gold": sum(u["session_key"] in gold for u in above),
                    "units_above_distractor": sum(u["session_key"] not in gold for u in above),
                    "sessions_above_gold": sum(s in gold for s in sess_above),
                    "sessions_above_distractor": sum(s not in gold for s in sess_above)})
    return out


def step2(table: dict, hist: dict[str, dict[str, dict]], keys: list[str]) -> dict:
    out = {"label": "final rankings of the historical LME_S arms (preserved outputs); the step that moved a "
                    "session is unavailable for historical arms (no trace of those executions)",
           "step_that_moved_a_session": "unavailable", "arms": {}}
    for a in GOLD_ARMS:
        rows = {}
        for sk in keys:
            r = hist[a][sk]
            gold = set(table[sk]["gold_keys"])
            rows[table[sk]["question_id"]] = (
                {"state": r["state"], "gold": gold_displacement(r["units"], gold)} if r["state"] == "valid"
                else {"state": r["state"]})
        valid = [v for v in rows.values() if v["state"] == "valid"]
        ranks = [g["session_rank"] for v in valid for g in v["gold"] if g["present"]]
        out["arms"][a] = {
            "questions": rows,
            "summary": {"gold_sessions": sum(len(v["gold"]) for v in valid),
                        "gold_sessions_absent": sum(not g["present"] for v in valid for g in v["gold"]),
                        "session_rank_median": float(np.median(ranks)) if ranks else None,
                        "gold_outside_top10_sessions": sum(r > scorer.K for r in ranks)}}
    return out


# --- step 4 ----------------------------------------------------------------------------------------------

def _bsess_rerun(args: tuple) -> dict:
    import argparse as ap
    import bsess_arm
    arm_input, sk = args
    with tempfile.TemporaryDirectory(prefix="bsess-rerun-") as tmp:
        store, att = Path(tmp) / "store", Path(tmp) / "att"
        ns = ap.Namespace(arm_input=arm_input, store_key=sk, store=str(store))
        rc1 = bsess_arm.cmd_ingest(ns)
        rc2 = bsess_arm.cmd_search(ap.Namespace(store=str(store), attempt=str(att))) if rc1 == 0 else None
        res = json.loads((att / "result.json").read_text()) if rc2 is not None and (att / "result.json").exists() else {}
    return {"store_key": sk, "rc": [rc1, rc2], "state": res.get("state"), "units": res.get("units", [])}


def bsess_reproduction(work: Path, table: dict, hist_bsess: dict[str, dict], keys: list[str], workers: int) -> dict:
    arm_input = str(Path(work) / "input" / "arm-input.jsonl")
    with Pool(workers) as p:
        runs = p.map(_bsess_rerun, [(arm_input, sk) for sk in keys], chunksize=1)
    ident, bad = 0, []
    for r in runs:
        h = hist_bsess[r["store_key"]]
        if r["state"] == h["state"] and r["units"] == h["units"]:
            ident += 1
        else:
            bad.append(r["store_key"])
    return {"identical": ident, "total": len(keys), "pass": ident == len(keys) == 500, "not_identical": bad[:20]}


def load_chunks(snapshot: Path) -> list[tuple[int, str, str]]:
    con = sqlite3.connect(f"file:{snapshot}?mode=ro&immutable=1", uri=True)
    try:
        rows = con.execute("SELECT id, source_file, chunk_text FROM chunks ORDER BY id").fetchall()
    finally:
        con.close()
    out = []
    for cid, src, text in rows:
        m = NOX_SOURCE.match(src or "")
        if not m:
            raise scorer.ScoringError(f"chunk {cid}: source_file {src!r} is not a corpus file")
        out.append((int(cid), m.group(1), text))
    return out


def bchunk_ranking(chunks: list[tuple[int, str, str]], query: str, sessions: list[str]) -> list[dict]:
    """§2.4: in-memory FTS5 over chunk_text (key outside the index), unicode61 remove_diacritics 2, the distinct
    query tokens joined by OR, bm25() ascending; ranked by (bm25, session_key, chunk_id); session view by first
    occurrence; unmatched sessions appended once in key order (also when the query has no token)."""
    import bsess_arm
    match = bsess_arm.fts_query(query)
    hits: list[tuple[float, str, int]] = []
    if match is not None:
        sess = {cid: s for cid, s, _ in chunks}
        con = sqlite3.connect(":memory:")
        con.execute(CHUNK_SCHEMA)
        con.executemany("INSERT INTO c(rowid, text) VALUES (?, ?)", [(cid, t) for cid, _, t in chunks])
        hits = [(b, sess[cid], cid) for cid, b in
                con.execute("SELECT rowid, bm25(c) FROM c WHERE c MATCH ?", (match,)).fetchall()]
        con.close()
    hits.sort(key=lambda h: (h[0], h[1], h[2]))
    seen, units = set(), []
    for _, s, cid in hits:
        if s not in seen:
            seen.add(s)
            units.append(unit(len(units) + 1, f"c{cid}", s))
    return append_absent(units, sessions)


def _bchunk(args: tuple) -> tuple[str, list[dict]]:
    snapshot, query, sessions, sk = args
    return sk, bchunk_ranking(load_chunks(Path(snapshot)), query, sessions)


def load_queries(work: Path) -> dict[str, str]:
    out = {}
    with open(Path(work) / "input" / "arm-input.jsonl", encoding="utf-8") as f:
        for line in f:
            r = json.loads(line)
            out[r["store_key"]] = r["query"]
    return out


def step4(work: Path, table: dict, hist: dict[str, dict[str, dict]], keys: list[str], workers: int) -> dict:
    rep = bsess_reproduction(work, table, hist["B-sess"], keys, workers)
    out = {"label": "exploratory, post-selection; session view only", "bsess_reproduction": rep}
    if not rep["pass"]:
        out["bchunk"] = "not run: B-sess reproduction gate failed"
        return out
    q = load_queries(work)
    jobs = [(str(Path(work) / "stores" / "nox" / sk / "snapshot.db"), q[sk], sorted(table[sk]["sessions"]), sk)
            for sk in keys]
    with Pool(workers) as p:
        lists = dict(p.map(_bchunk, jobs, chunksize=4))
    recs = [{"store_key": sk, "state": "valid", "units": lists[sk]} for sk in keys]
    scores = {"B-sess": scorer.score_arm(hist["B-sess"], table), "N-3.11.3": scorer.score_arm(hist["N-3.11.3"], table),
              "B-chunk": score_arm_records("B-chunk", recs, table)}
    pairs = [("B-chunk", "B-sess"), ("N-3.11.3", "B-chunk"), ("N-3.11.3", "B-sess")]
    out.update({"arm_means": arm_means(scores, keys), "contrasts": contrast_rows(scores, pairs, table, keys),
                "per_question": {a: {sk: reported(scores[a][sk]) for sk in keys} for a in ("B-chunk",)},
                "_lists": {sk: lists[sk] for sk in keys}})
    return out


# --- main ------------------------------------------------------------------------------------------------

def historical(work: Path, table: dict) -> dict[str, dict[str, dict]]:
    """Records rebuilt from the attempts (reproduced and reconciled with `arms` by step 1)."""
    return {a: {r["store_key"]: r for r in (analyze.attempt_record(work, a, t["store_key"]) for t in table.values())}
            for a in analyze.HISTORICAL_ARMS}


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--work", required=True, type=Path)
    ap.add_argument("--out", required=True, type=Path)
    ap.add_argument("--steps", default="2,3,4")
    ap.add_argument("--workers", type=int, default=6)
    ap.add_argument("--committed-report", type=Path)
    a = ap.parse_args(argv)
    a.out.mkdir(parents=True, exist_ok=True)

    gate = analyze.reproduce(a.work, a.committed_report)
    (a.out / "step1-reproduction.json").write_text(json.dumps(gate, indent=2, sort_keys=True) + "\n")
    if not gate["ok"]:
        print("GATE stage 0 step 1: FAIL (see step1-reproduction.json); stopping", file=sys.stderr)
        return 1
    print("GATE stage 0 step 1: PASS")
    table = analyze.load_table(a.work)
    keys = scorer.ordered_keys(table)
    hist = historical(a.work, table)
    steps = set(a.steps.split(","))
    rc = 0
    if "2" in steps:
        (a.out / "step2-gold-displacement.json").write_text(json.dumps(step2(table, hist, keys), sort_keys=True) + "\n")
        print("step 2 done")
    if "3" in steps:
        (a.out / "step3-first-occurrence.json").write_text(
            json.dumps(step3(a.work, table, hist, keys), indent=1, sort_keys=True) + "\n")
        print("step 3 done")
    if "4" in steps:
        r = step4(a.work, table, hist, keys, a.workers)
        lists = r.pop("_lists", None)
        (a.out / "step4-bchunk.json").write_text(json.dumps(r, indent=1, sort_keys=True) + "\n")
        if lists is not None:
            (a.out / "step4-bchunk-lists.json").write_text(json.dumps(lists, sort_keys=True) + "\n")
        print("step 4 done; B-sess reproduction:", r["bsess_reproduction"]["identical"], "/", r["bsess_reproduction"]["total"])
        rc = 0 if r["bsess_reproduction"]["pass"] else 1
    return rc


if __name__ == "__main__":
    sys.exit(main())
