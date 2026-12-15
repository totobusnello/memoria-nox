"""Tests of prepare_store.py and of the nox-mem driver (PROTOCOL.md §3, G1, G3, G5, G6, G8).

The driver tests need the two packages installed with their native modules and Node; they run
against testing/fake_gemini.mjs (no paid call) and are skipped unless both variables are set:
  LME_NOX_PKG_3113=/path/to/node_modules/nox-mem (3.11.3)
  LME_NOX_PKG_3112=/path/to/node_modules/nox-mem (3.11.2)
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
import prepare_store as P  # noqa: E402
from test_build_input import toy  # noqa: E402

PKG = {"3.11.3": os.environ.get("LME_NOX_PKG_3113"), "3.11.2": os.environ.get("LME_NOX_PKG_3112")}
needs_pkgs = pytest.mark.skipif(not all(PKG.values()) or shutil.which("node") is None,
                                reason="LME_NOX_PKG_3113 / LME_NOX_PKG_3112 not set or node missing")


# --- prepare_store ----------------------------------------------------------------------------------

def test_prepare_store_writes_opaque_files_with_the_shared_renderer(tmp_path):
    arm, _ = B.build(toy())
    rec = arm[1]
    d = P.write_store(rec, tmp_path)
    q = json.loads((d / "question.json").read_text())
    assert q["order"] == [s["key"] for s in rec["sessions"]] and q["query"] == rec["query"]
    for s in rec["sessions"]:
        text = (d / "ws" / "corpus" / f"{s['key']}.md").read_text()
        assert text == B.session_text(s) + "\n"
    # G4: no session id, question id or flag anywhere in names or question.json
    forb = B.forbidden_ids(toy())
    names = [p.name for p in d.rglob("*")]
    assert B.find_leaks({"names": names, "q": {k: v for k, v in q.items() if k != "query"}}, forb) == []


def test_prepare_store_refuses_a_non_empty_dir(tmp_path):
    arm, _ = B.build(toy())
    P.write_store(arm[0], tmp_path)
    with pytest.raises(SystemExit):
        P.write_store(arm[0], tmp_path)


# --- driver ---------------------------------------------------------------------------------------

def run(mode, store, version="3.11.3", attempt=None, fake="ok", extra_env=None):
    env = {k: v for k, v in os.environ.items() if not k.startswith("NOX_")}
    env.update({"GEMINI_API_KEY": "fake-key", "FAKE_GEMINI": fake, **(extra_env or {})})
    cmd = ["node", "--import", str(HERE / "testing" / "fake_gemini.mjs"), str(HERE / "noxmem_arm.mjs"), mode,
           "--pkg", PKG[version], "--store", str(store)]
    if mode == "search":
        cmd += ["--attempt", str(attempt), "--arm", f"N-{version}"]
    p = subprocess.run(cmd, env=env, capture_output=True, text=True, timeout=600)
    res = json.loads((attempt / "result.json").read_text()) if attempt and (attempt / "result.json").exists() else None
    return p.returncode, res, p.stderr


@pytest.fixture(scope="module")
def ingested(tmp_path_factory):
    tmp = tmp_path_factory.mktemp("nox")
    arm, _ = B.build(toy())
    store = P.write_store(arm[1], tmp)
    code, _, err = run("ingest", store)
    assert code == 0, err[-500:]
    return store


@needs_pkgs
def test_ingest_report_g1_g3(ingested):
    rep = json.loads((ingested / "ingest-report.json").read_text())
    assert rep["errors"] == [] and rep["g3"] == [] and rep["package_version"] == "3.11.3"
    assert rep["identity"]["fts_integrity"] == "ok"
    con = sqlite3.connect(ingested / "snapshot.db")
    try:
        assert con.execute("SELECT count(*) FROM chunks WHERE source_date IS NOT NULL OR chunk_type != 'other'").fetchone()[0] == 0
    finally:
        con.close()


@needs_pkgs
def test_search_valid_both_versions(ingested, tmp_path):
    keys = set(json.loads((ingested / "question.json").read_text())["order"])
    code3, r3, _ = run("search", ingested, "3.11.3", tmp_path / "a3")
    code2, r2, _ = run("search", ingested, "3.11.2", tmp_path / "a2")
    assert (code3, r3["state"], code2, r2["state"]) == (0, "valid", 0, "valid")
    assert r3["expansion"]["provider_calls"] == 0
    assert r3["legs"]["dense"] == "ok" and r3["legs"]["fts_original"] in ("ok", "zero_matches")
    assert len(r3["query_vector"]) == 3072
    assert r3["units"] and all(u["session_key"] in keys for u in r3["units"])
    assert [u["rank"] for u in r3["units"]] == list(range(1, len(r3["units"]) + 1))
    assert r2["identity"] == r3["identity"]  # 3.11.2 opens the 3.11.3 snapshot unchanged


@needs_pkgs
def test_query_embedding_failure_is_a_technical_failure(ingested, tmp_path):
    code, r, _ = run("search", ingested, "3.11.3", tmp_path / "a", fake="query_embed_500")
    assert code == 4 and r["state"] == "technical_failure" and r["legs"]["dense"] == "error" and r["units"] == []


@needs_pkgs
def test_failed_expansion_does_not_invalidate_3112(ingested, tmp_path):
    code, r, _ = run("search", ingested, "3.11.2", tmp_path / "a", fake="expand_500")
    assert code == 0 and r["state"] == "valid" and r["expansion"]["failed"] == 1


@needs_pkgs
def test_forbidden_nox_variable_aborts(ingested, tmp_path):
    code, _, err = run("search", ingested, "3.11.3", tmp_path / "a", extra_env={"NOX_SALIENCE_MODE": "off"})
    assert code == 2 and "NOX_SALIENCE_MODE" in err


@needs_pkgs
def test_tampered_snapshot_aborts(ingested, tmp_path):
    snap = ingested / "snapshot.db"
    backup = tmp_path / "snap.bak"
    shutil.copy(snap, backup)
    try:
        con = sqlite3.connect(snap)
        con.execute("UPDATE chunks SET access_count = access_count + 1 WHERE id = (SELECT min(id) FROM chunks)")
        con.commit()
        con.close()
        code, _, err = run("search", ingested, "3.11.3", tmp_path / "a")
        assert code == 2 and "G6" in err
    finally:
        shutil.copy(backup, snap)


@needs_pkgs
def test_refuses_to_reingest(ingested):
    code, _, err = run("ingest", ingested)
    assert code == 2 and "already ingested" in err


@needs_pkgs
def test_snapshot_with_a_wal_beside_it_aborts(ingested, tmp_path):
    wal = ingested / "snapshot.db-wal"
    wal.write_bytes(b"")
    try:
        code, _, err = run("search", ingested, "3.11.3", tmp_path / "a")
        assert code == 2 and "-wal" in err
    finally:
        wal.unlink()


@needs_pkgs
def test_cap_refusal_ends_the_search_with_exit_2(ingested, tmp_path):
    import ledger as L
    L.init(tmp_path / "ledger", 0.0)
    code, res, err = run("search", ingested, "3.11.3", tmp_path / "a", extra_env={"LME_LEDGER": str(tmp_path / "ledger")})
    assert code == 2 and "G9" in err and res is None


@needs_pkgs
def test_search_reserves_its_query_embedding(ingested, tmp_path):
    import ledger as L
    L.init(tmp_path / "ledger", 30.0)
    code, res, _ = run("search", ingested, "3.11.3", tmp_path / "a", extra_env={"LME_LEDGER": str(tmp_path / "ledger"), "LME_ARM": "N-3.11.3"})
    lines = [json.loads(x) for x in (tmp_path / "ledger" / "ledger.jsonl").read_text().splitlines()]
    billable = [c for c in res["provider_calls"] if c["kind"] != "other"]
    assert code == 0 and lines and all(x["op"] == "reserve" and x["arm"] == "N-3.11.3" for x in lines)
    assert len(lines) == len(billable) and all("reservation" in c for c in billable)
