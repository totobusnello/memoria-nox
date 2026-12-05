"""Tests of the M0 / M0-off driver (PROTOCOL.md §3, G1, G3, G5, G6, G8), against the fake Gemini.

They need a Python with the pinned M0 environment (`rc5/requirements-rc5.txt`: mem0ai 2.0.10,
fastembed 0.9.1, qdrant-client 1.20.0, no spaCy) and are skipped unless LME_M0_PYTHON points to it.
The first run downloads fastembed's `Qdrant/bm25` model from Hugging Face.
"""
from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import build_input as B  # noqa: E402
from test_build_input import toy  # noqa: E402

PY = os.environ.get("LME_M0_PYTHON")
needs_env = pytest.mark.skipif(not PY, reason="LME_M0_PYTHON not set")


def run(args, fake="ok", query=""):
    env = {k: v for k, v in os.environ.items() if k not in ("OPENAI_API_KEY", "GEMINI_API_KEY", "OPENROUTER_API_KEY")}
    env.update({"GOOGLE_API_KEY": "fake-key", "FAKE_GEMINI": fake, "FAKE_GEMINI_QUERY": query})
    p = subprocess.run([PY, str(HERE / "testing" / "run_fake.py"), str(HERE / "m0_arm.py"), *args],
                       env=env, capture_output=True, text=True, timeout=900)
    return p.returncode, p.stderr


@pytest.fixture(scope="module")
def m0(tmp_path_factory):
    tmp = tmp_path_factory.mktemp("m0")
    arm, _ = B.build(toy())
    (tmp / "arm.jsonl").write_text("".join(B.dumps(r) + "\n" for r in arm))
    rec = arm[1]
    store = tmp / "store"
    code, err = run(["ingest", "--arm-input", str(tmp / "arm.jsonl"), "--store-key", rec["store_key"], "--store", str(store)])
    assert code == 0, err[-800:]
    return {"tmp": tmp, "store": store, "rec": rec}


def search(m0, name, arm="M0", fake="ok", extra=()):
    att = m0["tmp"] / name
    code, err = run(["search", "--store", str(m0["store"]), "--attempt", str(att), "--arm", arm, *extra],
                    fake=fake, query=m0["rec"]["query"])
    res = json.loads((att / "result.json").read_text()) if (att / "result.json").exists() else None
    return code, res, err


@needs_env
def test_ingest_g1_g3(m0):
    rep = json.loads((m0["store"] / "ingest-report.json").read_text())
    turns = sum(len(s["turns"]) for s in m0["rec"]["sessions"])
    assert rep["errors"] == [] and rep["g3"] == [] and rep["points"] == turns
    assert rep["config"]["fastembed"] == "0.9.1" and rep["config"]["spacy"] is False
    assert rep["config"]["sparse_slots"]["bm25"].lower().endswith("idf")
    mm = json.loads((m0["store"] / "memory-map.json").read_text())
    assert len(mm) == turns and {v["session_key"] for v in mm.values()} <= {s["key"] for s in m0["rec"]["sessions"]}


@needs_env
def test_m0_and_m0_off(m0):
    keys = {s["key"] for s in m0["rec"]["sessions"]}
    c1, r1, _ = search(m0, "a-m0")
    c2, r2, _ = search(m0, "a-off", arm="M0-off")
    assert (c1, r1["state"], r1["legs"]["lexical"]) == (0, "valid", r1["legs"]["lexical"])
    assert r1["legs"]["dense"] == "ok" and r1["legs"]["lexical"] in ("ok", "zero_matches")
    assert (c2, r2["state"], r2["legs"]["lexical"]) == (0, "valid", "off")
    assert all(u["session_key"] in keys for u in r1["units"])
    assert len(r1["query_vector"]) == 3072 and r1["identity"] == r2["identity"]


@needs_env
def test_bm25_canary(m0):
    extra = ("--query", "Paris trip", "--explain")
    _, on, _ = search(m0, "c-on", extra=extra)
    _, off, _ = search(m0, "c-off", arm="M0-off", extra=extra)
    assert on["canary"]["bm25_positive"] > 0 and off["canary"]["bm25_positive"] == 0


@needs_env
def test_query_embedding_failure_is_technical(m0):
    code, r, _ = search(m0, "e", fake="query_embed_fail")
    assert code == 4 and r["state"] == "technical_failure" and r["legs"]["dense"] == "error" and r["units"] == []


@needs_env
def test_tampered_snapshot_aborts(m0):
    snap = m0["store"] / "snapshot-qdrant"
    backup = m0["tmp"] / "snap-backup"
    shutil.copytree(snap, backup)
    try:
        code = subprocess.run([PY, "-c", (
            "import sys; from qdrant_client import QdrantClient; c = QdrantClient(path=sys.argv[1]);"
            "p = c.scroll('lme', limit=1)[0][0]; c.set_payload('lme', payload={'role': 'x'}, points=[p.id]); c.close()"),
            str(snap)], capture_output=True, text=True).returncode
        assert code == 0
        code, _, err = search(m0, "t")
        assert code == 2 and "G6" in err
    finally:
        shutil.rmtree(snap)
        shutil.copytree(backup, snap)


@needs_env
def test_refuses_to_reingest(m0):
    code, err = run(["ingest", "--arm-input", str(m0["tmp"] / "arm.jsonl"), "--store-key", m0["rec"]["store_key"],
                     "--store", str(m0["store"])])
    assert code == 2 and "not empty" in err


@needs_env
def test_cap_refusal_ends_the_search_with_exit_2(m0, tmp_path):
    import ledger as L
    L.init(tmp_path / "ledger", 0.0)
    os.environ["LME_LEDGER"] = str(tmp_path / "ledger")
    try:
        code, res, err = search(m0, "cap0")
    finally:
        del os.environ["LME_LEDGER"]
    assert code == 2 and "G9" in err and res is None
