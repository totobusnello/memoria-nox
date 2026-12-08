"""Tests of the stage D code that run without the package or the data: the offline recomputer's arithmetic
(through node), the analysis additions, the U1 writer and G5, the orchestrator's environment."""
from __future__ import annotations

import json
import shutil
import struct
import hashlib
import subprocess
from pathlib import Path

import numpy as np
import pytest

import analyze
import fixtures
import stage_d
import u1

HERE = Path(__file__).resolve().parent
NODE = shutil.which("node")
needs_node = pytest.mark.skipif(NODE is None, reason="node not installed")


def run_recompute(lists, params, rows, limit):
    """recompute.mjs with a pass-through dedupe (cut to limit), so only the fusion arithmetic is tested."""
    script = f"""
import {{ recompute, fuse }} from {json.dumps(str(HERE / 'recompute.mjs'))};
const rows = {json.dumps({str(k): v for k, v in rows.items()})};
const rowOf = (id) => rows[String(id)];
const r = recompute({json.dumps(lists)}, {json.dumps(params)}, rowOf, {limit}, (xs, n) => xs.slice(0, n));
console.log(JSON.stringify({{ final: r.final.map(x => [x.id, x.score, x.match_type]), fused: r.fused.map(x => [x.id, x.rrf, x.ids]) }}));
"""
    out = subprocess.run([NODE, "--input-type=module", "-e", script], capture_output=True, text=True, check=True)
    return json.loads(out.stdout)


def row(f, t):
    return {"source_file": f"corpus/{f}.md", "chunk_text": t, "chunk_type": "other", "section": None}


@needs_node
def test_rrf_tie_keeps_first_insertion_and_match_types():
    rows = {1: row("a", "one"), 2: row("b", "two"), 3: row("c", "three")}
    # 1 only in FTS at rank 0, 3 only in dense at rank 0: equal RRF, 1 inserted first; 2 in both
    r = run_recompute([{"kind": "fts", "ids": [1, 2]}, {"kind": "dense", "ids": [3, 2]}], {"k": 60, "wFts": 1, "wSem": 1}, rows, 3)
    ids = [x[0] for x in r["final"]]
    assert ids == [2, 1, 3]
    assert dict((x[0], x[2]) for x in r["final"]) == {1: "fts", 2: "hybrid", 3: "semantic"}
    assert r["final"][1][1] == round(1000 / 61 * 100) / 100  # score conversion: round(rrf * 1000 * 100) / 100


@needs_node
def test_fusion_key_merges_two_ids_first_is_representative():
    same = "x" * 50
    rows = {1: row("a", same + " tail one"), 2: row("a", same + " tail two")}
    r = run_recompute([{"kind": "fts", "ids": [2]}, {"kind": "dense", "ids": [1]}], {"k": 60, "wFts": 1, "wSem": 1}, rows, 2)
    assert r["fused"] == [[2, pytest.approx(2 / 61), [2, 1]]]
    assert r["final"][0][2] == "hybrid"


@needs_node
def test_predicted_inversions_w_sem_and_k():
    rows = {i: row(f"f{i}", f"text {i}") for i in range(30)}
    # W_SEM: A at FTS rank 0 only (1/61) vs B at dense rank 1 only (1/62): A first; with W_SEM = 2, B first
    lists = [{"kind": "fts", "ids": [0]}, {"kind": "dense", "ids": [29, 1]}]
    base = [x[0] for x in run_recompute(lists, {"k": 60, "wFts": 1, "wSem": 1}, rows, 30)["final"]]
    w2 = [x[0] for x in run_recompute(lists, {"k": 60, "wFts": 1, "wSem": 2}, rows, 30)["final"]]
    assert base.index(0) < base.index(1) and w2.index(1) < w2.index(0)
    # k: A at rank 0 of one list (1/(k+1)) vs B at rank 20 of both (2/(k+21)): B first at k = 60, A at k = 10
    fts = [0] + list(range(2, 21)) + [1]
    dense = list(range(21, 29)) + list(range(2, 14)) + [1]
    lists = [{"kind": "fts", "ids": fts}, {"kind": "dense", "ids": dense}]
    k60 = [x[0] for x in run_recompute(lists, {"k": 60, "wFts": 1, "wSem": 1}, rows, 30)["final"]]
    k10 = [x[0] for x in run_recompute(lists, {"k": 10, "wFts": 1, "wSem": 1}, rows, 30)["final"]]
    assert k60.index(1) < k60.index(0) and k10.index(0) < k10.index(1)


@needs_node
def test_cut_is_max_3n_15():
    rows = {i: row(f"f{i}", f"t{i}") for i in range(40)}
    r = run_recompute([{"kind": "fts", "ids": list(range(40))}], {"k": 60, "wFts": 1, "wSem": 1}, rows, 100)
    assert len(r["final"]) == 40  # 3n = 300 > 40
    script_rows = {i: row(f"f{i}", f"t{i}") for i in range(40)}
    r = run_recompute([{"kind": "fts", "ids": list(range(40))}], {"k": 60, "wFts": 1, "wSem": 1}, script_rows, 2)
    assert len(r["final"]) == 2


@needs_node
def test_vector_sha_matches_the_driver():
    qv = [0.1, -2.5e-7, 3, 0.0]
    js = subprocess.run([NODE, "-e", f"const c=require('crypto');console.log(c.createHash('sha256').update(Buffer.from(new Float64Array({json.dumps(qv)}).buffer)).digest('hex'))"],
                        capture_output=True, text=True, check=True).stdout.strip()
    assert js == stage_d.vector_sha256(qv)


def test_arm_env_is_exactly_the_arms(tmp_path):
    e = stage_d.arm_env("F1xD-all", tmp_path, 173)
    nox = {k: v for k, v in e.items() if k.startswith("NOX_")}
    assert nox == {"NOX_FTS_CANDIDATES": "173", "NOX_DEDUP_SKIP": "L1,L2,L3,L4", "NOX_SEARCH_TRACE": str(tmp_path / "trace.jsonl")}
    assert e["GEMINI_API_KEY"] == stage_d.DUMMY_KEY
    assert {k for k in stage_d.arm_env("A0-notrace", tmp_path, 5) if k.startswith("NOX_")} == set()
    neg = stage_d.arm_env("NEG", tmp_path, 5)
    assert neg["NOX_SALIENCE_MODE"] == "off" and neg["NOX_DISABLE_TYPE_BOOST"] == "1"


# --- U1 -----------------------------------------------------------------------------------------------------

def arm_rec():
    return {"store_key": "abc123abc123", "query": "q?", "sessions": [
        {"key": "s0", "date": "2023/05/01 (Mon) 10:00", "turns": [{"role": "user", "content": "hi\nthere"}, {"role": "assistant", "content": "hello"}]},
        {"key": "s1", "date": "2023/05/02 (Tue) 11:00", "turns": [{"role": "user", "content": "hi\nthere"}]},
    ]}


def test_turn_serialization_and_opaque_keys():
    s = arm_rec()["sessions"][0]
    assert u1.turn_text(s, s["turns"][0]) == "[date=2023/05/01 (Mon) 10:00]\nuser: hi there\n"
    k = u1.turn_key("abc123abc123", "s0", 0)
    assert len(k) == 12 and all(c in "0123456789abcdef" for c in k) and "s0" not in k


def test_g5_bijection_passes_and_swap_fixture_fails(tmp_path):
    d = u1.write_store(arm_rec(), tmp_path)
    tm = json.loads((d / "turn-map.json").read_text())
    exp = u1.expected_turns(arm_rec())
    files = [f"corpus/{k}.md" for k in tm["files"]]
    assert u1.g5_check(tm, exp, d / "ws" / "corpus", files) == []
    assert u1.g5_check(u1.swap_fixture(tm), exp, None, None)  # swapped sessions are detected
    # a chunk from a file that is not a turn file
    assert u1.g5_check(tm, exp, d / "ws" / "corpus", files + ["corpus/ffffffffffff.md"])
    # a missing turn file
    tm2 = {**tm, "files": dict(list(tm["files"].items())[1:])}
    assert any("without a file" in e for e in u1.g5_check(tm2, exp, None, None))
    # the map lives outside the ingested workspace
    assert not (d / "ws" / "turn-map.json").exists() and (d / "turn-map.json").exists()


# --- analysis -----------------------------------------------------------------------------------------------

def test_stability_splits_exact_ties():
    table = analyze.index_table(fixtures.make_table())
    keys = list(table)
    a = {k: {"ndcg_session": 0.5} for k in keys}
    b = {k: {"ndcg_session": 0.5} for k in keys}
    c = {k: {"ndcg_session": 0.1} for k in keys}
    s = analyze.stability({"A": a, "B": b, "C": c}, table, resamples=200)
    assert s["share"] == {"A": 0.5, "B": 0.5, "C": 0.0}
    c[keys[0]] = None  # common intersection drops the question
    s = analyze.stability({"A": a, "B": b, "C": c}, table, resamples=50)
    assert s["n_questions"] == len(keys) - 1


def test_interaction_formula():
    table = analyze.index_table(fixtures.make_table())
    v = lambda x: {k: {"ndcg_session": x} for k in table}  # noqa: E731
    r = analyze.interaction(v(0.9), v(0.6), v(0.7), v(0.5), table)
    assert r["diff"] == pytest.approx((0.9 - 0.6) - (0.7 - 0.5))


def test_stage_d_report_on_fixture():
    tab_rows = fixtures.make_table()
    table = analyze.index_table(tab_rows)
    def arm(shift):
        return [{"store_key": t["store_key"], "state": "valid", "units": fixtures.units_for(i, [(i + shift + k) % 6 for k in range(6)])}
                for i, t in enumerate(tab_rows)]
    stage = {"A0": arm(0), "F1": arm(1), "D-all": arm(2), "F1xD-all": arm(3), "R-w2": arm(4), "NEG": arm(0)}
    stage["L-sem"] = [dict(r, state="not_executed", units=[]) if i == 0 else r for i, r in enumerate(arm(5))]
    refs = {"M0": arm(1), "M0-off": arm(2), "B-sess": arm(3)}
    rep = analyze.stage_d_report(table, stage, refs, parity_pass=False)
    assert "R-w2" not in rep["arms"]  # parity failed: R-* not run
    assert rep["vs_A0"]["NEG"]["all_executed"]["ndcg_session"]["diff"] == 0.0
    assert rep["vs_A0"]["L-sem"]["all_executed"]["ndcg_session"]["n"] == 3  # executed pairs only
    assert rep["interaction_F1xD-all"]["computed"]
    assert "NEG" not in rep["stability"]["arms"] and rep["stability"]["n_questions"] == 3
    assert set(rep["position_vs_references"]["F1|M0"]) == {"n", "A0-R", "X-A0", "X-R"}


def test_displacement_step_from_trace():
    sess = {1: "g", 2: "x", 3: "y", 4: "z"}
    tr = {"fts": [{"returned": [1, 2]}], "dense": {"returned": [2, 1]}, "fusion": {"order": [1, 2, 3], "preDedupIds": [1, 2, 3]},
          "dedupe": {"layers": [{"layer": "L1", "output": [1, 2, 3]}, {"layer": "L2", "output": [2, 3]},
                                {"layer": "L3", "output": [2, 3]}]}, "final": [2, 3]}
    d = analyze.displacement_from_trace(tr, sess, ["g"], k=1)
    assert d[0]["ranks"]["fused"] == 1 and d[0]["ranks"]["L2"] is None
    assert d[0]["outside_top_k_step"] == "L2" and "L2" in d[0]["moved_at"]
