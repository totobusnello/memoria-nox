"""End-to-end check of the smoke pipeline against the real nox-mem 3.11.6 package, offline: fixture
embeddings (8-d, deterministic, no provider), synthetic BEAM-like conversations. Covers the ingest driver
(including a file of more than 20 chunks completed by vectorize()), the origin map against the package's
real chunking, G5, one query embedding replayed to the five arms, trace parity, and the switch fixtures.

Needs BEAM_PKG = path of an installed node_modules/nox-mem 3.11.6 (skipped otherwise; the CI of this repo
does not install it). Example:  BEAM_PKG=/path/node_modules/nox-mem python3 -m pytest -q .
"""
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

HERE = Path(__file__).parent
sys.path.insert(0, str(HERE))
import beam_core as bc  # noqa: E402
import parse_gold as pg  # noqa: E402
import prepare as pr  # noqa: E402
import redaction as rd  # noqa: E402
import run_smoke as rs  # noqa: E402
import scorer as sc  # noqa: E402

PKG = os.environ.get("BEAM_PKG")
pytestmark = pytest.mark.skipif(not PKG or not shutil.which("node"), reason="BEAM_PKG (nox-mem 3.11.6) or node not available")


def m(i, role, content, index=None):
    return {"id": i, "role": role, "content": content, "index": index, "question_type": "main_question" if index else None,
            "time_anchor": "March-15-2024" if index else None}


def conversation(cid, salt):
    long_sections = "\n".join(f"## Part {k} {salt}\n" + " ".join(f"tok{salt}{k}w{j}" for j in range(30)) for k in range(26))
    big = " ".join(f"para{salt}{j}" for j in range(650))
    chat = [
        [m(0, "user", f"I want to plan the {salt} garden project with raised beds ->-> 1,1", "1,1"),
         m(1, "assistant", f"Sure.\r\nHere is a plan for {salt}:\n### Step one\nbuy soil 😀\n\n### Step two\nplant seeds"),
         m(2, "user", f"Thanks, what about watering the {salt} beds? ->-> 1,2", "1,1"),
         m(3, "assistant", big)],
        [m(4, "user", f"New topic {salt}: summarize my notes ->-> 2,1", "2,1"),
         m(5, "assistant", long_sections),
         m(6, "user", "ok"),
         m(7, "assistant", "ok")],
    ]
    pq = {"abstention": [{"question": "not answerable?", "rubric": []}],
          "information_extraction": [{"question": f"What soil did I buy for the {salt} garden?", "source_chat_ids": [1]},
                                     {"question": f"How should the {salt} beds be watered?", "source_chat_ids": [2, 2, 3]}],
          "summarization": [{"question": f"Summarize the notes of {salt}", "source_chat_ids": "[5, 4]"}],
          "knowledge_update": [{"question": f"What changed in the {salt} plan?", "source_chat_ids": {"original_info": [0], "updated_info": [4]}}]}
    return {"conversation_id": cid, "chat": chat, "probing_questions": repr(pq)}


def test_smoke_pipeline_offline(tmp_path):
    root = tmp_path / "root"
    rows = {"100K": [conversation("1", "alpha")], "1M": [conversation("2", "omega")]}
    # one secret-shaped line inside a message (not its first line): redacted in both arms, the map holds
    rows["1M"][0]["chat"][0][1]["content"] += "\nDB_PASSWORD=" + "".join(chr(97 + i % 26) for i in range(12))
    index = {}
    red = rd.PackageRedactor(PKG)
    for split, rs_ in rows.items():
        for r in rs_:
            qs, review, _ = pg.parse_conversation(split, r, red)
            assert not review
            elig = {q["qid"] for q in qs if q["status"] == "eligible"}
            gold = {q["qid"]: q for q in qs}
            e = pr.prepare_conversation(root, "test-seed", split, r, elig, gold, "smoke", red)
            assert e.pop("redaction_gate")["pass"]
            index[f"{split}:{r['conversation_id']}"] = e
    (root / "index.json").write_text(json.dumps(index))
    out = tmp_path / "out"
    # relative --root/--out, as on the research host (the first smoke run failed on them)
    p = subprocess.run([sys.executable, str(HERE / "run_smoke.py"), "--root", "root", "--pkg", PKG, "--out", "out", "--fixture", "--workers", "4"],
                       capture_output=True, text=True, timeout=900, cwd=tmp_path)
    rep = json.loads((out / "smoke-report.json").read_text())
    assert p.returncode == 0, (rep.get("result"), json.dumps(rep.get("gates"))[:3000], p.stderr[-2000:])
    g = rep["gates"]
    assert g["redaction"]["pass"] and g["redaction"]["counts"]["1M:2"]["redacted_messages"] == 1
    assert g["ingest"]["pass"] and g["origin_map"]["pass"] and g["embed"]["pass"] and g["search"]["pass"]
    assert g["search"]["states"] == {"valid": 2 * 4 * 5 * 2}
    ing = rep["measure"]["ingest"]
    # the 26-section message makes a C file of more than 20 chunks: the inline cap leaves some chunks without a
    # vector and vectorize() completes them
    over = [v for v in ing.values() if v["inline"]["missing_after_inline"] > 0]
    assert over and all(v["vectorize"]["embedded"] == v["inline"]["missing_after_inline"] for v in over)
    assert "EC@4k" not in json.dumps(rep) and "nDCG" not in json.dumps(rep)


def _fake(prefix, n):
    """A secret-shaped value built at run time (no secret-shaped literal in git)."""
    return prefix + "".join(chr(97 + i % 26) for i in range(n))


def _ingest_c(tmp_path, r):
    """Parse and prepare one conversation with the real redact(), ingest its C store with fixture vectors,
    and return (entry, gate, map check, C table, chunks by file)."""
    root = tmp_path / "root"
    red = rd.PackageRedactor(PKG)
    qs, _, _ = pg.parse_conversation("100K", r, red)
    elig = {q["qid"] for q in qs if q["status"] == "eligible"}
    entry = pr.prepare_conversation(root, "seed", "100K", r, elig, {q["qid"]: q for q in qs}, "smoke", red)
    gate = entry.pop("redaction_gate")
    sk = entry["stores"]["C"]
    p = rs.node(["ingest", "--pkg", PKG, "--store", str(root / "stores" / sk), "--fixture"], rs.base_env(True, key=True))
    assert p.returncode == 0, p.stderr
    table = json.loads((root / "scorer" / f"{sk}.json").read_text())
    res = rs.check_map(root, sk, rs._contents(root, entry["stores"]["B"], table))
    return entry, gate, res, table, rs.snapshot_chunks(root / "stores" / sk), root


def test_amendment1_secret_inside_one_message(tmp_path):
    """Fixture 1 (real package): a secret inside one message is redacted in its eligible content, the gate
    passes, and the origin map validates against the persisted chunk_text."""
    r = conversation("3", "beta")
    r["chat"][0][1]["content"] = "My key is " + _fake("sk-proj-", 40) + " for now."
    _, gate, res, table, _, _ = _ingest_c(tmp_path, r)
    assert gate["pass"] and gate["counts"]["redacted_messages"] == 1
    assert "integrity" not in res and res["uncovered_non_ws_chars"] == 0 and res["bijection"]
    m1 = [m for m in table["messages"] if m["pos"] == 1][0]
    assert m1["content"] == "My key is [REDACTED:openai-key] for now." and m1["redactions"] == 1


def test_amendment1_secret_at_the_start_of_a_content_line(tmp_path):
    """Fixture 2 (real package): env-secret is a line-start pattern. On a later content line both arms
    redact it and the gate passes; on the first content line the role prefix hides it from the C and B
    files, and the gate stops."""
    r = conversation("4", "gamma")
    r["chat"][0][1]["content"] = "Set it like this:\nDB_PASSWORD=" + _fake("", 12) + "\nthen restart"
    _, gate, res, table, _, _ = _ingest_c(tmp_path / "a", r)
    assert gate["pass"] and "integrity" not in res
    assert [m for m in table["messages"] if m["pos"] == 1][0]["content"] == "Set it like this:\n[REDACTED:env-secret]\nthen restart"
    r = conversation("5", "delta")
    r["chat"][0][1]["content"] = "DB_PASSWORD=" + _fake("", 12) + "\nthen restart"
    red = rd.PackageRedactor(PKG)
    qs, _, _ = pg.parse_conversation("100K", r, red)
    e = pr.prepare_conversation(tmp_path / "b", "seed", "100K", r, set(), {}, "smoke", red)
    g = e["redaction_gate"]
    assert not g["pass"] and g["mismatches"]["C_line"] and g["mismatches"]["B_file"]


def test_amendment1_redacted_gold_delivered_whole(tmp_path):
    """Fixture 3 (real package): a gold message with a redacted span, delivered whole by its persisted
    chunks, scores EC = ER = 1 at 4k (the marker is eligible content of its message)."""
    r = conversation("6", "eps")
    r["chat"][0][1]["content"] = "Use " + _fake("sk-proj-", 40) + " here."
    entry, gate, res, table, chunks, root = _ingest_c(tmp_path, r)
    assert gate["pass"] and "integrity" not in res
    f = [f for f in table["files"] if f["layout"][0]["pos"] == 1][0]
    rows = chunks[f["key"]]
    m = sc.store_map(table, {x["key"]: rd_text(table, x) for x in table["files"]}, chunks, rs._contents(root, entry["stores"]["B"], table))
    units = [t for _, t in rows]
    ivs = [m[cid] for cid, _ in rows]
    L = [x for x in table["messages"] if x["pos"] == 1][0]["length"]
    q = sc.question_metrics([1], {1: L}, ivs, units)
    assert q["EC@4k"] == 1.0 and q["ER@4k"] == 1.0
    assert "[REDACTED:openai-key]" in "".join(units)


def rd_text(table, f):
    import stores as st  # noqa: PLC0415
    return st.eligible_file_text(table, f)


def test_switch_fixtures(tmp_path):
    p = subprocess.run(["node", str(HERE / "switch_fixtures.mjs"), "run", "--pkg", PKG, "--root", str(tmp_path / "sw")], capture_output=True, text=True, timeout=300)
    rep = json.loads(p.stdout)
    assert p.returncode == 0 and rep["pass"], rep


def test_identity_reidentify_and_resume(tmp_path):
    """Identity format 2 (streamed, blobs hashed before serialization): recomputed from the snapshot through a
    disposable copy it equals the ingest's; `ingest --resume` on a store whose nox.db holds the ingested content
    (no snapshot yet) passes every check without a provider call and gives the same identity."""
    root = tmp_path / "root"
    r = conversation("7", "zeta")
    red = rd.PackageRedactor(PKG)
    qs, _, _ = pg.parse_conversation("100K", r, red)
    entry = pr.prepare_conversation(root, "seed", "100K", r, set(), {}, "smoke", red)
    sk = entry["stores"]["C"]
    sdir = root / "stores" / sk
    env = rs.base_env(True, key=True)
    p = rs.node(["ingest", "--pkg", PKG, "--store", str(sdir), "--fixture"], env)
    assert p.returncode == 0, p.stderr
    rep = json.loads((sdir / "ingest-report.json").read_text())
    ident = rep["identity"]
    assert ident["format"] == 2 and not rep["resumed"]
    # reidentify: a report with an identity of the first format is recomputed from the snapshot, equal
    rep["identity"] = {k: v for k, v in ident.items() if k != "format"}
    (sdir / "ingest-report.json").write_text(json.dumps(rep))
    p = rs.node(["reidentify", "--pkg", PKG, "--store", str(sdir)], rs.base_env(True, key=False))
    assert p.returncode == 0, p.stderr
    rep2 = json.loads((sdir / "ingest-report.json").read_text())
    assert rep2["identity"] == ident and rep2["identity_previous"] == rep["identity"]
    # resume: same files, nox.db = the ingested content, no snapshot, no report
    s2 = tmp_path / "copy" / sk
    shutil.copytree(sdir / "ws", s2 / "ws")
    shutil.copy(sdir / "store.json", s2 / "store.json")
    shutil.copy(sdir / "snapshot.db", s2 / "nox.db")
    p = rs.node(["ingest", "--resume", "--pkg", PKG, "--store", str(s2), "--fixture"], env)
    assert p.returncode == 0, p.stderr
    rep3 = json.loads((s2 / "ingest-report.json").read_text())
    assert rep3["resumed"] and rep3["identity"] == ident and not rep3["g3"] and not rep3["errors"]
    assert rep3["measure"]["calls"] == 0 and not (s2 / "nox.db").exists()
    # without --resume an existing nox.db is refused
    shutil.copy(sdir / "snapshot.db", tmp_path / "x.db")
    p = rs.node(["ingest", "--pkg", PKG, "--store", str(s2), "--fixture"], env)
    assert p.returncode != 0


def _primary_root(tmp_path):
    """Two synthetic conversations prepared as the primary part, and their manifest."""
    root = tmp_path / "root"
    rows = {"100K": [conversation("1", "alpha")], "1M": [conversation("2", "omega")]}
    rows["1M"][0]["chat"][0][1]["content"] += "\nDB_PASSWORD=" + "".join(chr(97 + i % 26) for i in range(12))
    index, mrows = {}, []
    red = rd.PackageRedactor(PKG)
    for split, rs_ in rows.items():
        for r in rs_:
            qs, review, _ = pg.parse_conversation(split, r, red)
            assert not review
            elig = {q["qid"] for q in qs if q["status"] == "eligible"}
            e = pr.prepare_conversation(root, "test-seed", split, r, elig, {q["qid"]: q for q in qs}, "primary", red)
            assert e.pop("redaction_gate")["pass"]
            index[f"{split}:{r['conversation_id']}"] = e
            mrows += [{"conversation": f"{split}:{r['conversation_id']}", "qid": q["qid"], "part": "primary", "status": q["status"]} for q in qs]
    (root / "index.json").write_text(json.dumps(index))
    (tmp_path / "manifest.json").write_text(json.dumps({"rows": mrows}))
    return root, index


def _run_full(tmp_path, *extra):
    p = subprocess.run([sys.executable, str(HERE / "run_full.py"), "--root", "root", "--pkg", PKG, "--out", "out", "--manifest", "manifest.json",
                        "--fixture", "--workers", "4", "--ingest-workers", "2", "--heartbeat-s", "1", *extra],
                       capture_output=True, text=True, timeout=900, cwd=tmp_path)
    return p, json.loads((tmp_path / "out" / "full-report.json").read_text())


def _score(tmp_path):
    return subprocess.run([sys.executable, str(HERE / "score_full.py"), "--root", "root", "--run", "out", "--results", "res.json",
                           "--per-question", "pq.jsonl", "--workers", "2"], capture_output=True, text=True, timeout=600, cwd=tmp_path)


def test_full_run_offline_resume_and_scoring(tmp_path):
    root, index = _primary_root(tmp_path)
    n_q = sum(e["questions"] for e in index.values())
    # scoring before any search is refused
    (tmp_path / "out").mkdir()
    s = _score(tmp_path)
    assert s.returncode == 3 and "REFUSED" in s.stderr
    p, rep = _run_full(tmp_path)
    assert p.returncode == 0, (rep.get("result"), json.dumps(rep.get("gates"))[:3000], p.stderr[-2000:])
    g = rep["gates"]
    assert g["preflight"]["manifest"]["pass"] and g["switch_fixtures"]["pass"] and g["redaction"]["pass"]
    assert g["ingest"]["pass"] and g["origin_map"]["pass"] and g["embed"]["pass"] and g["search"]["pass"]
    assert g["search"]["states"]["primary_pairs"] == {"executed": n_q, "not_executed": 0}
    assert all(v == {"valid": n_q} for v in g["search"]["states"]["scored"].values())
    assert "EC@4k" not in json.dumps(rep)
    assert (tmp_path / "out" / "progress.json").exists()
    # no disposable copy left behind
    assert not list((tmp_path / "out" / "attempts").rglob("nox.db"))
    lines = (tmp_path / "out" / "search-states.jsonl").read_text().splitlines()
    assert len(lines) == n_q * 5 * 2

    # a run without --resume on a used root refuses before touching anything
    p2, rep2 = _run_full(tmp_path)
    assert p2.returncode == 1 and "use --resume" in rep2["result"]

    # interruption: three final lines lost (their attempt dirs stay): --resume re-runs exactly those, reuses the stores
    kept = lines[:-3]
    (tmp_path / "out" / "search-states.jsonl").write_text("\n".join(kept) + "\n")
    p3, rep3 = _run_full(tmp_path, "--resume")
    assert p3.returncode == 0, (rep3.get("result"), p3.stderr[-2000:])
    assert rep3["measure"]["interrupted_attempt_dirs_moved"] == 3
    assert all(v["how"] == "reused" for v in rep3["measure"]["ingest"].values())
    assert rep3["measure"]["embed"] == {}
    after = (tmp_path / "out" / "search-states.jsonl").read_text().splitlines()
    assert len(after) == len(lines) and after[:-3] == kept

    s = _score(tmp_path)
    assert s.returncode == 0, s.stderr[-2000:]
    res = json.loads((tmp_path / "res.json").read_text())
    assert res["n_questions"] == n_q and res["n_conversations"] == 2
    assert res["primary"]["decision"]["call"] in ("C-k10 better", "C-k10 worse", "no difference shown")
    assert res["completeness"]["primary_not_executed"] == 0
    pq = [json.loads(l) for l in (tmp_path / "pq.jsonl").read_text().splitlines()]
    assert len(pq) == n_q and all(set(r["metrics"]) == {"B", "C-k10", "C-dense", "C-default", "B-k10id"} for r in pq)
    assert all(0.0 <= r["metrics"][a]["EC@4k"] <= 1.0 for r in pq for a in r["metrics"])
    assert any(r["metrics"]["B"]["EC@4k"] > 0 for r in pq)

    # a primary line removed: scoring refuses again
    (tmp_path / "out" / "search-states.jsonl").write_text("\n".join(l for l in after if not ('"arm": "C-k10"' in l and '"trace": true' in l)) + "\n")
    s = _score(tmp_path)
    assert s.returncode == 3 and "not executed" in s.stderr


def test_partial_store_is_resumed_or_set_aside(tmp_path):
    """A store whose package ingest had completed is finished by ingest --resume (no provider call); a store cut
    inside the package's ingest is moved to discarded-1/ and ingested again."""
    root, index = _primary_root(tmp_path)
    e = index["100K:1"]
    env = rs.base_env(True, key=True)
    sk_done, sk_cut = e["stores"]["B"], e["stores"]["C"]
    p = rs.node(["ingest", "--pkg", PKG, "--store", str(root / "stores" / sk_done), "--fixture"], env)
    assert p.returncode == 0, p.stderr
    # the package's ingest finished, the driver died before its snapshot: the database is still nox.db
    (root / "stores" / sk_done / "snapshot.db").rename(root / "stores" / sk_done / "nox.db")
    (root / "stores" / sk_done / "ingest-report.json").unlink()
    p = rs.node(["ingest", "--pkg", PKG, "--store", str(root / "stores" / sk_cut), "--fixture"], env)
    assert p.returncode == 0, p.stderr
    import sqlite3
    (root / "stores" / sk_cut / "snapshot.db").rename(root / "stores" / sk_cut / "nox.db")
    (root / "stores" / sk_cut / "ingest-report.json").unlink()
    assert (root / "stores" / sk_cut / "nox.db").stat().st_size > 0
    con = sqlite3.connect(f"file:{root / 'stores' / sk_cut / 'nox.db'}?mode=rw", uri=True)
    con.execute("UPDATE chunks SET chunk_text = chunk_text || ' cut' WHERE id = (SELECT max(id) FROM chunks)")
    con.commit()
    con.close()
    p, rep = _run_full(tmp_path, "--resume")
    assert p.returncode == 0, (rep.get("result"), json.dumps(rep.get("gates"))[:2000], p.stderr[-2000:])
    ing = rep["measure"]["ingest"]
    assert ing[sk_done]["how"] == "resumed"
    dd = root / "stores" / sk_cut / "discarded-1"
    assert ing[sk_cut]["how"] == "ingest" and (dd / "snapshot.db").exists() and "exit 2" in (dd / "note.txt").read_text()
    assert ing[sk_cut]["state"] == ing[sk_done]["state"] == "valid"


def test_missing_vectors_after_vectorize_are_retried_not_stopped(tmp_path):
    """An attempt that ends with chunks still without a vector (provider failure inside vectorize()) is a
    technical failure of the attempt: the next one puts the database back and completes it by ingest --resume."""
    import sqlite3
    root, index = _primary_root(tmp_path)
    sk = index["100K:1"]["stores"]["B"]
    sdir = root / "stores" / sk
    p = rs.node(["ingest", "--pkg", PKG, "--store", str(sdir), "--fixture"], rs.base_env(True, key=True))
    assert p.returncode == 0, p.stderr
    con = sqlite3.connect(f"file:{sdir / 'snapshot.db'}?mode=rw", uri=True)
    cid = con.execute("SELECT max(chunk_id) FROM vec_chunk_map").fetchone()[0]
    try:
        con.execute("DELETE FROM vec_chunk_map WHERE chunk_id = ?", (cid,))
    except sqlite3.OperationalError as e:
        pytest.skip(f"vec_chunk_map not writable without vec0: {e}")
    con.commit()
    con.close()
    r = json.loads((sdir / "ingest-report.json").read_text())
    r["g3"] = [f"x: chunk {cid} has no vector"]
    (sdir / "ingest-report.json").write_text(json.dumps(r))
    p, rep = _run_full(tmp_path, "--resume")
    assert p.returncode == 0, (rep.get("result"), json.dumps(rep.get("gates"))[:2000], p.stderr[-2000:])
    ing = rep["measure"]["ingest"][sk]
    assert ing["how"] == "resumed-vectorize" and ing["state"] == "valid" and ing["vectorize"]["embedded"] == 1
    assert (sdir / "ingest-report.missing-vectors.1.json").exists()
