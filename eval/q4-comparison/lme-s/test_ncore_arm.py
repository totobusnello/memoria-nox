"""Tests of the N-core driver (PROTOCOL.md §3, G1, G3, G4, G5, G6, G8), against the fake Gemini.

The driver tests need a Python with `google-generativeai` and `sqlite-vec` (the harness adapter's own
dependencies) and are skipped unless LME_NCORE_PYTHON points to it. The leg-instrumentation test runs
everywhere (stdlib only).
"""
from __future__ import annotations

import json
import os
import shutil
import sqlite3
import subprocess
import sys
from pathlib import Path

import pytest

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import build_input as B  # noqa: E402
import ncore_arm as N  # noqa: E402
from test_build_input import toy  # noqa: E402

PY = os.environ.get("LME_NCORE_PYTHON")
needs_env = pytest.mark.skipif(not PY, reason="LME_NCORE_PYTHON not set")


def run(args, fake="ok", query="", doc="", extra_env=None):
    env = {k: v for k, v in os.environ.items() if not k.startswith("NOX_") and k not in ("GEMINI_API_KEY", "GOOGLE_API_KEY")}
    env.update({"GEMINI_API_KEY": "fake-key", "FAKE_GEMINI": fake, "FAKE_GEMINI_QUERY": query, "FAKE_GEMINI_DOC": doc,
                "PYTHONWARNINGS": "ignore"})
    env.update(extra_env or {})
    p = subprocess.run([PY, str(HERE / "testing" / "run_fake.py"), str(HERE / "ncore_arm.py"), *args],
                       env=env, capture_output=True, text=True, timeout=600)
    return p.returncode, p.stderr


@pytest.fixture(scope="module")
def nc(tmp_path_factory):
    tmp = tmp_path_factory.mktemp("ncore")
    arm, _ = B.build(toy())
    (tmp / "arm.jsonl").write_text("".join(B.dumps(r) + "\n" for r in arm))
    rec = next(r for r in arm if len(r["sessions"]) == 3)
    store = tmp / "store"
    code, err = run(["ingest", "--arm-input", str(tmp / "arm.jsonl"), "--store-key", rec["store_key"], "--store", str(store)])
    assert code == 0, err[-800:]
    return {"tmp": tmp, "store": store, "rec": rec}


def search(nc, att, fake="ok", extra_env=None):
    code, err = run(["search", "--store", str(nc["store"]), "--attempt", str(att)], fake=fake,
                    query=nc["rec"]["query"], extra_env=extra_env)
    res = json.loads((att / "result.json").read_text()) if (att / "result.json").exists() else None
    return code, res, err


def test_leg_instrumentation_sees_what_the_adapter_swallows():
    con = sqlite3.connect(":memory:")
    con.execute("CREATE VIRTUAL TABLE eval_chunks_fts USING fts5(text)")
    con.execute("INSERT INTO eval_chunks_fts VALUES ('paris trip')")
    lc = N.LegConn(con)
    sql = "SELECT rowid FROM eval_chunks_fts WHERE eval_chunks_fts MATCH ? LIMIT ?"
    assert lc.execute(sql, ('"paris"', 5)).fetchall() == [(1,)]
    assert lc.execute(sql, ('"rome"', 5)).fetchall() == []
    with pytest.raises(sqlite3.OperationalError):
        lc.execute(sql, ("AND (", 5))
    assert [("error" in r, r.get("rows")) for r in lc.legs["fts"]] == [(False, 1), (False, 0), (True, None)]
    assert N.leg_state(lc.legs["fts"]) == "error"
    assert N.leg_state(lc.legs["fts"][:2]) == "ok" and N.leg_state(lc.legs["fts"][1:2]) == "zero_matches"
    assert N.leg_state([]) == "not_run"
    assert lc.execute("SELECT 1").fetchone() == (1,)  # other SQL passes through unrecorded
    assert lc.legs["dense"] == []


@pytest.mark.parametrize("err,legs,want", [
    (None, {"fts": "ok", "dense": "ok"}, False),
    (None, {"fts": "zero_matches", "dense": "ok"}, False),
    (None, {"fts": "ok", "dense": "not_run"}, True),
    (None, {"fts": "error", "dense": "ok"}, True),
    ("RuntimeError: x", {"fts": "ok", "dense": "ok"}, True),
])
def test_technical_failure_rule(err, legs, want):
    assert N.is_technical(err, legs) is want


@needs_env
def test_ingest_g1_g3_g4(nc):
    rep = json.loads((nc["store"] / "ingest-report.json").read_text())
    n = len(nc["rec"]["sessions"])
    assert rep["errors"] == [] and rep["g3"] == [] and rep["rows"] == n == rep["identity"]["vector_rows"]
    assert rep["embed_calls"] == n + 1 and rep["embed_dims"] == [3072]  # + the adapter's dimension probe
    assert rep["identity"]["fts_integrity"] == "ok"
    assert rep["config"]["mode"] == "hybrid" and not rep["config"]["query_rewrite"] and not rep["config"]["kg_retrieval"]
    con = sqlite3.connect(nc["store"] / "snapshot.db")
    ids = {r[0] for r in con.execute("SELECT id FROM eval_chunks")}
    texts = {r[0]: r[1] for r in con.execute("SELECT id, text FROM eval_chunks")}
    con.close()
    assert ids == {s["key"] for s in nc["rec"]["sessions"]}
    assert all(texts[s["key"]] == B.session_text(s) for s in nc["rec"]["sessions"])
    assert not (nc["store"] / "snapshot.db-wal").exists()


@needs_env
def test_search_valid(nc):
    code, res, err = search(nc, nc["tmp"] / "a1")
    assert code == 0, err[-500:]
    n = len(nc["rec"]["sessions"])
    assert res["state"] == "valid" and res["legs"]["dense"] == "ok" and res["legs"]["fts"] in ("ok", "zero_matches")
    assert res["k_fetch"] == max(10, n) and res["requested_depth"] == n
    assert res["returned"] == min(n, res["fused_candidates"][0])
    assert {u["session_key"] for u in res["units"]} <= {s["key"] for s in nc["rec"]["sessions"]}
    assert [u["rank"] for u in res["units"]] == list(range(1, res["returned"] + 1))
    assert len(res["query_vector"]) == 3072
    assert [c["kind"] for c in res["embed_calls"]] == ["query"]


@needs_env
def test_query_embedding_failure_is_technical(nc):
    code, res, _ = search(nc, nc["tmp"] / "a2", fake="query_embed_fail")
    assert code == 4 and res["state"] == "technical_failure" and res["legs"]["dense"] == "error" and res["units"] == []


@needs_env
def test_document_embedding_failure_is_a_g3_shortfall(nc):
    arm = nc["tmp"] / "arm.jsonl"
    victim = nc["rec"]["sessions"][1]["turns"][0]["content"]
    code, err = run(["ingest", "--arm-input", str(arm), "--store-key", nc["rec"]["store_key"],
                     "--store", str(nc["tmp"] / "store-g3")], fake="doc_embed_fail", doc=victim)
    assert code == 3 and "G3 shortfall" in err


@needs_env
@pytest.mark.parametrize("var,word", [("NOX_QUERY_REWRITE", "allow-list"), ("NOX_QUERY_EXPANSION", "required unset")])
def test_forbidden_nox_variable_aborts(nc, var, word):
    code, _, err = search(nc, nc["tmp"] / f"a-{var}", extra_env={var: "1"})
    assert code == 2 and var in err and word in err


@needs_env
@pytest.mark.parametrize("sql", ["UPDATE eval_chunks SET text = text || ' x' WHERE rowid = 1",
                                 "UPDATE eval_chunks_fts_docsize SET sz = sz WHERE 0; DELETE FROM eval_chunks_fts_docsize WHERE id = 1"])
def test_tampered_snapshot_aborts(nc, sql, tmp_path):
    snap = nc["store"] / "snapshot.db"
    backup = tmp_path / "snap.bak"
    shutil.copy(snap, backup)
    try:
        con = sqlite3.connect(snap)
        con.executescript(sql)
        con.commit()
        con.close()
        code, _, err = search(nc, tmp_path / "a")
        assert code == 2 and "G6" in err
    finally:
        shutil.copy(backup, snap)


@needs_env
def test_snapshot_with_a_wal_beside_it_aborts(nc, tmp_path):
    wal = nc["store"] / "snapshot.db-wal"
    wal.write_bytes(b"")
    try:
        code, _, err = search(nc, tmp_path / "a")
        assert code == 2 and "-wal" in err
    finally:
        wal.unlink()


@needs_env
def test_refuses_to_reingest(nc):
    code, err = run(["ingest", "--arm-input", str(nc["tmp"] / "arm.jsonl"), "--store-key", nc["rec"]["store_key"],
                     "--store", str(nc["store"])])
    assert code == 2 and "not empty" in err


@needs_env
def test_cap_refusal_ends_the_search_with_exit_2(nc, tmp_path):
    import ledger as L
    L.init(tmp_path / "ledger", 0.0)
    code, res, err = search(nc, tmp_path / "a", extra_env={"LME_LEDGER": str(tmp_path / "ledger")})
    assert code == 2 and "G9" in err and res is None


@needs_env
def test_ingest_reserves_every_embedding(nc, tmp_path):
    import ledger as L
    L.init(tmp_path / "ledger", 30.0)
    code, err = run(["ingest", "--arm-input", str(nc["tmp"] / "arm.jsonl"), "--store-key", nc["rec"]["store_key"],
                     "--store", str(tmp_path / "st")], extra_env={"LME_LEDGER": str(tmp_path / "ledger")})
    rep = json.loads((tmp_path / "st" / "ingest-report.json").read_text())
    assert code == 0 and L.read_total(tmp_path / "ledger")["reservations"] == rep["embed_calls"]
