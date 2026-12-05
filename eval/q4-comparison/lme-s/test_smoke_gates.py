"""Tests of the smoke-only gates (PROTOCOL.md §4: G2, G7, G8 S) and of the full run's check of them.
The logic tests are stdlib; the end-to-end test runs the gates behind the fake Gemini and needs
LME_NOX_PKG_3113, LME_NOX_PKG_3112, LME_M0_PYTHON and LME_NCORE_PYTHON.
"""
from __future__ import annotations

import json
import os
import sqlite3
import sys
from pathlib import Path

import pytest

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import build_input as B  # noqa: E402
import ledger as L  # noqa: E402
import run_study as R  # noqa: E402
import smoke_gates as G  # noqa: E402

ENV = {k: os.environ.get(k) for k in ("LME_NOX_PKG_3113", "LME_NOX_PKG_3112", "LME_M0_PYTHON", "LME_NCORE_PYTHON")}
ENV_ALL = all(ENV.values())


def sess(*contents):
    return [{"role": "user", "content": c} for c in contents]


def gate_data():
    """One question whose sessions hold distinctive single-session words (for the canaries)."""
    return [{
        "question_id": "g1", "question_type": "single-session-user", "question": "Which marmalade recipe did I like?",
        "question_date": "2023/06/01", "answer": "x", "answer_session_ids": ["answer_s1"],
        "haystack_session_ids": ["answer_s1", "s_2", "s_3", "s_4"],
        "haystack_dates": ["2023/05/01", "2023/05/02", "2023/05/03", "2023/05/04"],
        "haystack_sessions": [sess("I loved the marmalade recipe", "and the zeppelin museum"),
                              sess("my quokka is called Bob", "we went kayaking", "absolutely great"),
                              sess("the xylophone lesson was fun", "plus some origami", "absolutely"),
                              sess("a plain chat about weather", "nothing else")],
    }]


@pytest.fixture()
def work(tmp_path, monkeypatch):
    for k in [k for k in os.environ if k.startswith("NOX_")]:
        monkeypatch.delenv(k)
    data = gate_data()
    (tmp_path / "data.json").write_text(json.dumps(data))
    arm, table = B.build(data)
    w = tmp_path / "w"
    (w / "input").mkdir(parents=True)
    B.write_jsonl(w / "input" / "arm-input.jsonl", arm)
    B.write_jsonl(w / "input" / "scorer-table.jsonl", table)
    L.init(w / "ledger", 30.0)
    R.write_json(w / "run-meta.json", {"ledger": str(w / "ledger")})
    return {"w": w, "data": tmp_path / "data.json", "arm": arm}


# --- G7 ----------------------------------------------------------------------------------------------

def test_probe_texts_are_over_the_limit_and_differ_only_after_it():
    x, a, b = G.probe_texts()
    assert max(len(t) for t in (x, a, b)) < 10000  # nox-mem's client sends them whole
    assert sum(c.isdigit() for c in x) > 2 * G.LIMIT_TOKENS
    common = len(os.path.commonprefix([a, b]))
    assert a != b and sum(c.isdigit() for c in a[:common]) > G.LIMIT_TOKENS


def rec(text, vec=None, err=None):
    r = {"sent_text": text, "sent_sha256": str(hash(text)), "sent_chars": len(text) if text else None}
    if err:
        r["error"] = err
    else:
        r["vector"] = vec
    return r


def test_classify():
    x, a, b = G.probe_texts()
    v1, v2 = [1.0, 0.0], [0.0, 1.0]
    assert G.classify([rec(x, v1), rec(a, v1), rec(b, v1)])["class"] == "truncate"
    assert G.classify([rec(x, v1), rec(a, v1), rec(b, v2)])["class"] == "unknown"
    assert G.classify([rec(x, err="400 too long"), rec(a, v1), rec(b, v1)])["class"] == "error"
    # the client cut the texts to the same thing, or below the limit: the probe says nothing
    assert G.classify([rec(x, v1), rec(a, v1), rec(a, v1)])["class"] == "inconclusive"
    assert G.classify([rec("1 2", v1), rec("1 3", v1), rec("1 4", v2)])["class"] == "inconclusive"


def test_g7_units_counts_only_what_can_exceed_and_caches(work):
    a = R.argparse.Namespace(work=str(work["w"]), data=str(work["data"]), pkg_3113=None, node="node", fake=True,
                             arms="M0,N-core", questions="all", workers=2)
    calls = []

    def counter(t):
        calls.append(t)
        return 5000

    r = R.Run(R.argparse.Namespace(work=str(work["w"]), data=str(work["data"]), phase="smoke"))
    sk = next(iter(r.records))
    r.records[sk]["sessions"][0]["turns"][0]["content"] = "é" * 1100  # 2,200 bytes, 1,100 characters
    B.write_jsonl(work["w"] / "input" / "arm-input.jsonl", list(r.records.values()))
    assert G.cmd_g7_units(a, count_tokens=counter) == 0
    out = json.loads((work["w"] / "gates" / "G7-units.json").read_text())["arms"]
    assert out["M0"]["over_2048_bytes"] == 1 and out["M0"]["over_limit"] == 1 and len(calls) == 2  # M0 turn + N-core session
    assert out["N-core"]["chars_cut_by_client"] == 0
    G.cmd_g7_units(a, count_tokens=counter)
    assert len(calls) == 2  # cached


# --- G2 ----------------------------------------------------------------------------------------------

def make_tree(root: Path, version: str, extra: dict | None = None):
    files = {"nox-mem/dist/search.js": f"search {version}", "nox-mem/dist/db.js": "db", "nox-mem/README.md": version,
             "nox-mem/package.json": json.dumps({"name": "nox-mem", "version": version, "main": "x"}),
             "dep/index.js": "dep",
             ".package-lock.json": json.dumps({"name": f"pkg-{version}", "packages": {
                 "node_modules/nox-mem": {"version": version, "resolved": f"r{version}", "integrity": f"i{version}"},
                 "node_modules/dep": {"version": "1"}}})}
    files.update(extra or {})
    for rel, text in files.items():
        (root / rel).parent.mkdir(parents=True, exist_ok=True)
        (root / rel).write_text(text)


def test_g2_artifact(tmp_path):
    make_tree(tmp_path / "a", "3.11.3")
    make_tree(tmp_path / "b", "3.11.2")
    assert G.g2_artifact(tmp_path / "a", tmp_path / "b")["pass"]
    make_tree(tmp_path / "c", "3.11.2", {"nox-mem/dist/db.js": "db changed"})
    assert G.g2_artifact(tmp_path / "a", tmp_path / "c")["disallowed"] == ["nox-mem/dist/db.js"]
    make_tree(tmp_path / "d", "3.11.2", {"nox-mem/package.json": json.dumps({"name": "nox-mem", "version": "3.11.2", "main": "y"})})
    assert G.g2_artifact(tmp_path / "a", tmp_path / "d")["disallowed"] == ["nox-mem/package.json"]
    make_tree(tmp_path / "e", "3.11.2", {"dep/extra.js": "new"})
    assert G.g2_artifact(tmp_path / "a", tmp_path / "e")["disallowed"] == ["dep/extra.js"]


def test_describe_sets_search_telemetry_aside_and_reads_the_wal(tmp_path):
    db = tmp_path / "x.db"
    con = sqlite3.connect(db)
    con.execute("PRAGMA journal_mode=WAL")
    con.execute("CREATE TABLE chunks(id INTEGER PRIMARY KEY AUTOINCREMENT, t)")
    con.execute("CREATE TABLE search_telemetry(id INTEGER PRIMARY KEY AUTOINCREMENT, q)")
    con.execute("INSERT INTO chunks(t) VALUES ('a')")
    con.commit()
    before = G.describe(db)
    con.execute("INSERT INTO search_telemetry(q) VALUES ('x')")
    con.commit()  # left in the WAL while the connection stays open
    after = G.describe(db)
    assert after["counts"]["search_telemetry"] == 1 and after["counts"]["sqlite_sequence"] == before["counts"]["sqlite_sequence"]
    con.execute("INSERT INTO chunks(t) VALUES ('b')")
    con.commit()
    assert G.describe(db)["counts"]["chunks"] == 2
    con.close()
    assert sorted(p.name for p in tmp_path.iterdir() if p.name.startswith("g2-")) == []


# --- G8 ----------------------------------------------------------------------------------------------

def test_canary_choices(work):
    rec_ = work["arm"][0]
    q = G.nox_canary_query(rec_).split()
    occ = G.session_words(rec_)
    assert "absolutely" in occ and len(occ["absolutely"]) == 2  # comes first alphabetically, in two sessions
    assert len(q) == 3 and all(len(occ[w]) == 1 for w in q) and len({next(iter(occ[w])) for w in q}) == 3
    term = G.m0_canary_term(rec_)
    hits = [t for s in rec_["sessions"] for t in s["turns"] if term in t["content"].lower()]
    assert len(hits) == 1


# --- the full run reads the smoke gates --------------------------------------------------------------

def full(work, gates, arms="B-sess"):
    return R.main(["run", "--work", str(work["w"]), "--data", str(work["data"]), "--phase", "full", "--questions", "all",
                   "--arms", arms, "--gates", str(gates)])


def test_full_run_requires_the_smoke_gates(work, tmp_path):
    g = tmp_path / "gates"
    g.mkdir()
    assert full(work, g) == 2
    R.write_json(g / "G7.json", {"pass": True})
    R.write_json(g / "G8.json", {"pass": True})
    R.write_json(g / "G9-projection.json", {"fits": False})
    assert full(work, g) == 2
    R.write_json(g / "owner-decisions.json", {"G9": "owner, 2026-12-05: run all arms"})
    assert full(work, g) == 0
    assert json.loads((work["w"] / "smoke-gates.json").read_text())["owner_decisions"]["G9"].startswith("owner")
    assert full(work, g, arms="N-3.11.2") == 2  # G2 missing (and its options)


@pytest.mark.skipif(not ENV_ALL, reason="needs LME_NOX_PKG_3113/3112, LME_M0_PYTHON, LME_NCORE_PYTHON")
def test_gates_behind_the_fake(work, monkeypatch):
    monkeypatch.setenv("GEMINI_API_KEY", "fake-key")
    monkeypatch.setenv("GOOGLE_API_KEY", "fake-key")
    opts = ["--pkg-3113", ENV["LME_NOX_PKG_3113"], "--pkg-3112", ENV["LME_NOX_PKG_3112"], "--m0-python", ENV["LME_M0_PYTHON"]]
    assert R.main(["run", "--work", str(work["w"]), "--data", str(work["data"]), "--phase", "smoke", "--questions", "all",
                   "--arms", ",".join(R.ARMS), "--wait-scale", "0", "--fake", "--ncore-python", ENV["LME_NCORE_PYTHON"], *opts]) == 0
    base = ["--work", str(work["w"]), "--data", str(work["data"]), "--fake", *opts]
    assert G.main(["g2", *base]) == 0
    g2 = json.loads((work["w"] / "gates" / "G2.json").read_text())
    assert g2["artifact"]["pass"] and g2["store"]["pass"] and g2["fixture"]["pass"]
    assert G.main(["g8", *base]) == 0, json.loads((work["w"] / "gates" / "G8.json").read_text())
    G.main(["g7", *base])
    g7 = json.loads((work["w"] / "gates" / "G7.json").read_text())
    # the fake derives each vector from the whole text: distinct inputs give distinct vectors
    assert all(p["valid"] and p["class"] == "unknown" for p in g7["paths"].values())
    assert g7["m0_turns_over_limit"] == 0 and g7["pass"] is True  # no M0 turn can exceed: nothing for the owner
    tags = {x["arm"] for x in R.read_jsonl(work["w"] / "ledger" / "ledger.jsonl")}
    assert {"gate:G2", "gate:G7", "gate:G8"} <= tags
