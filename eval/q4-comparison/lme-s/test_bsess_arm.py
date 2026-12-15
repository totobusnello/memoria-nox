"""Tests of the B-sess driver (PROTOCOL.md §3, G3, G4, G5, G6, G8). Stdlib only: they run everywhere."""
from __future__ import annotations

import json
import shutil
import sqlite3
import subprocess
import sys
from pathlib import Path

import pytest

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import bsess_arm as S  # noqa: E402
import build_input as B  # noqa: E402


def sess(sid, date, *contents):
    return sid, date, [{"role": "user", "content": c} for c in contents]


def question(qid, text, sessions):
    return {"question_id": qid, "question_type": "single-session-user", "question": text, "question_date": "2023/06/01",
            "answer": "x", "answer_session_ids": [sessions[0][0]],
            "haystack_session_ids": [s[0] for s in sessions], "haystack_dates": [s[1] for s in sessions],
            "haystack_sessions": [s[2] for s in sessions]}


def data():
    return [
        question("q1", "Which café did I visit in Lyon?", [
            sess("answer_1", "2023/05/01", "I visited a café in Lyon"),
            sess("s_2", "2023/05/02", "lyon lyon lyon is a city"),
            sess("s_3", "2023/05/03", "nothing relevant here"),
            sess("s_4", "2023/05/04", "still nothing relevant"),
            sess("s_5", "2023/05/05", "cafe"),
        ]),
        question("q2", "? !", [sess("answer_9", "2023/05/01", "a b"), sess("s_8", "2023/05/02", "c d")]),
    ]


def run(*args):
    p = subprocess.run([sys.executable, str(HERE / "bsess_arm.py"), *args], capture_output=True, text=True, timeout=120)
    return p.returncode, p.stderr


@pytest.fixture()
def built(tmp_path):
    arm, _ = B.build(data())
    (tmp_path / "arm.jsonl").write_text("".join(B.dumps(r) + "\n" for r in arm))
    recs = {r["query"]: r for r in arm}
    out = {}
    for q, rec in recs.items():
        store = tmp_path / rec["store_key"]
        code, err = run("ingest", "--arm-input", str(tmp_path / "arm.jsonl"), "--store-key", rec["store_key"], "--store", str(store))
        assert code == 0, err
        out[q] = (rec, store)
    return tmp_path, out


def search(store, att):
    code, err = run("search", "--store", str(store), "--attempt", str(att))
    res = json.loads((att / "result.json").read_text()) if (att / "result.json").exists() else None
    return code, res, err


def test_query_tokens():
    assert S.fts_query("What's the CAR? the car, é ok_x Ünïcode 2023") == '"what" OR "the" OR "car" OR "ok" OR "ünïcode" OR "2023"'
    assert S.fts_query("? ! a") is None


def test_ranking_matches_then_the_rest_in_key_order(built):
    tmp, out = built
    rec, store = out["Which café did I visit in Lyon?"]
    code, res, err = search(store, tmp / "a1")
    assert code == 0, err
    assert res["state"] == "valid" and res["legs"] == {"fts": "ok"} and res["query_vector"] == "not_applicable"
    units = res["units"]
    assert [u["rank"] for u in units] == list(range(1, 6)) and res["returned"] == res["requested_depth"] == 5
    by_text = {s["key"]: s["turns"][0]["content"] for s in rec["sessions"]}
    matched = [u for u in units if u["matched"]]
    rest = [u for u in units if not u["matched"]]
    assert units[: len(matched)] == matched  # every match before every non-match
    # remove_diacritics 2: "cafe" matches the query's "café"
    assert {by_text[u["session_key"]] for u in matched} == {"I visited a café in Lyon", "lyon lyon lyon is a city", "cafe"}
    assert [u["score"] for u in matched] == sorted(u["score"] for u in matched) and all(u["score"] < 0 for u in matched)
    assert [u["session_key"] for u in rest] == sorted(u["session_key"] for u in rest) and all(u["score"] == 0.0 for u in rest)
    con = sqlite3.connect(store / "snapshot.db")
    rows = dict(con.execute("SELECT rowid, key FROM s").fetchall())
    con.close()
    assert all(rows[int(u["unit_id"])] == u["session_key"] for u in units)  # G5: key read from the row


def test_ties_are_broken_by_session_key(tmp_path):
    arm, _ = B.build([question("q3", "zebra", [sess("answer_1", "2023/05/01", "zebra"), sess("s_2", "2023/05/01", "zebra"),
                                                   sess("s_3", "2023/05/01", "zebra")])])
    (tmp_path / "arm.jsonl").write_text("".join(B.dumps(r) + "\n" for r in arm))
    k = arm[0]["store_key"]
    assert run("ingest", "--arm-input", str(tmp_path / "arm.jsonl"), "--store-key", k, "--store", str(tmp_path / "st"))[0] == 0
    code, res, _ = search(tmp_path / "st", tmp_path / "a")
    keys = [u["session_key"] for u in res["units"]]
    assert code == 0 and len({u["score"] for u in res["units"]}) == 1 and keys == sorted(keys)


def test_question_without_tokens_lists_every_session_in_key_order(built):
    tmp, out = built
    rec, store = out["? !"]
    code, res, _ = search(store, tmp / "a2")
    assert code == 0 and res["state"] == "valid" and res["legs"] == {"fts": "zero_matches"}
    assert res["leg_runs"]["fts"][0]["no_tokens"] is True
    assert [u["session_key"] for u in res["units"]] == sorted(s["key"] for s in rec["sessions"])


@pytest.mark.parametrize("sql", ["UPDATE s SET text = text || ' x' WHERE rowid = 1",
                                 "DELETE FROM s_docsize WHERE id = 1"])
def test_tampered_snapshot_aborts(built, sql):
    tmp, out = built
    _, store = out["Which café did I visit in Lyon?"]
    con = sqlite3.connect(store / "snapshot.db")
    con.execute(sql)
    con.commit()
    con.close()
    code, _, err = search(store, tmp / "a3")
    assert code == 2 and "G6" in err


def test_fts_error_is_a_technical_failure(built, monkeypatch, tmp_path):
    _, out = built
    _, store = out["Which café did I visit in Lyon?"]
    monkeypatch.setattr(S, "fts_query", lambda q: 'AND ("')
    code = S.main(["search", "--store", str(store), "--attempt", str(tmp_path / "a4")])
    res = json.loads((tmp_path / "a4" / "result.json").read_text())
    assert code == 4 and res["state"] == "technical_failure" and res["legs"] == {"fts": "error"} and res["units"] == []


def test_refuses_to_reingest(built):
    tmp, out = built
    rec, store = out["? !"]
    code, err = run("ingest", "--arm-input", str(tmp / "arm.jsonl"), "--store-key", rec["store_key"], "--store", str(store))
    assert code == 2 and "not empty" in err


def test_ingest_report(built):
    _, out = built
    for rec, store in out.values():
        rep = json.loads((store / "ingest-report.json").read_text())
        assert rep["errors"] == [] and rep["g3"] == [] and rep["rows"] == len(rec["sessions"])
        assert rep["identity"]["fts_integrity"] == "ok"
        con = sqlite3.connect(store / "snapshot.db")
        assert {r[0] for r in con.execute("SELECT key FROM s")} == {s["key"] for s in rec["sessions"]}  # G4
        con.close()
