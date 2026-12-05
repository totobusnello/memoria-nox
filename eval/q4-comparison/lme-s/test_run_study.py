"""Tests of the orchestrator (PROTOCOL.md §4: execution states, attempts, G3 rebuild, G4, G5, G9 and
resume). The stdlib tests drive the B-sess arm and stand-in driver commands; the end-to-end test runs
every arm behind the fake Gemini and needs LME_NOX_PKG_3113, LME_NOX_PKG_3112, LME_M0_PYTHON and
LME_NCORE_PYTHON.
"""
from __future__ import annotations

import json
import os
import sys
from pathlib import Path

import pytest

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import build_input as B  # noqa: E402
import ledger as L  # noqa: E402
import run_study as R  # noqa: E402
import scorer as SC  # noqa: E402
from test_build_input import toy  # noqa: E402

PY = sys.executable
ENV_ALL = all(os.environ.get(k) for k in ("LME_NOX_PKG_3113", "LME_NOX_PKG_3112", "LME_M0_PYTHON", "LME_NCORE_PYTHON"))


@pytest.fixture()
def work(tmp_path, monkeypatch):
    for k in [k for k in os.environ if k.startswith("NOX_")]:
        monkeypatch.delenv(k)
    data = toy()
    (tmp_path / "data.json").write_text(json.dumps(data))
    arm, table = B.build(data)
    w = tmp_path / "w"
    (w / "input").mkdir(parents=True)
    B.write_jsonl(w / "input" / "arm-input.jsonl", arm)
    B.write_jsonl(w / "input" / "scorer-table.jsonl", table)
    L.init(w / "ledger", 30.0)
    R.write_json(w / "run-meta.json", {"ledger": str(w / "ledger")})
    return {"w": w, "data": tmp_path / "data.json", "arm": arm, "table": table}


def run(work, *extra, arms="B-sess", phase="smoke"):
    return R.main(["run", "--work", str(work["w"]), "--data", str(work["data"]), "--phase", phase, "--questions", "all",
                   "--arms", arms, "--wait-scale", "0", *extra])


def state(work, arm, sk):
    f = work["w"] / "state" / arm / f"{sk}.json"
    return json.loads(f.read_text()) if f.exists() else None


def stand_in(monkeypatch, codes, sleep=0):
    """Replace the search command by one that exits with the next code of `codes`."""
    it = iter(codes)

    def cmd(self, arm, sk, att):
        return [PY, "-c", f"import time,sys; time.sleep({sleep}); sys.exit({next(it)})"]

    monkeypatch.setattr(R.Run, "search_cmd", cmd)


def test_bsess_end_to_end_export_and_resume(work, tmp_path):
    assert run(work) == 0
    for r in work["arm"]:
        st = state(work, "B-sess", r["store_key"])
        assert st["state"] == "valid" and st["scored_attempt"] == 1 and len(st["attempts"]) == 1
    before = sorted(p.name for p in (work["w"] / "attempts").rglob("*"))
    assert run(work) == 0  # resume: decided pairs are not run again
    assert sorted(p.name for p in (work["w"] / "attempts").rglob("*")) == before
    assert R.main(["export", "--work", str(work["w"]), "--out", str(tmp_path / "arms")]) == 0
    recs = R.read_jsonl(tmp_path / "arms" / "B-sess.jsonl")
    assert {r["state"] for r in recs} == {"valid"} and all(r["units"] for r in recs)
    assert {r["state"] for r in R.read_jsonl(tmp_path / "arms" / "M0.jsonl")} == {"not_executed"}
    table = SC.index_table(R.read_jsonl(work["w"] / "input" / "scorer-table.jsonl"))
    SC.validate_arm("B-sess", recs, table)  # the scorer accepts the export


def test_three_technical_failures(work, monkeypatch):
    stand_in(monkeypatch, [4, 4, 4, 4, 4, 4])
    assert run(work) == 0
    st = state(work, "B-sess", work["arm"][0]["store_key"])
    assert st["state"] == "technical_failure" and st["scored_attempt"] is None and [a["exit"] for a in st["attempts"]] == [4, 4, 4]


def test_timeout_is_a_technical_attempt(work, monkeypatch):
    monkeypatch.setattr(R, "SEARCH_TIMEOUT_S", 1)
    stand_in(monkeypatch, [0] * 6, sleep=5)
    assert run(work) == 0
    st = state(work, "B-sess", work["arm"][0]["store_key"])
    assert st["state"] == "technical_failure" and [a["exit"] for a in st["attempts"]] == [None, None, None]


def test_integrity_exit_aborts_the_run(work, monkeypatch):
    stand_in(monkeypatch, [4, 2])
    assert run(work) == 2
    sk = sorted(work["arm"], key=lambda r: [t for t in work["table"] if t["store_key"] == r["store_key"]][0]["question_id"])[0]["store_key"]
    assert state(work, "B-sess", sk) is None
    assert (work["w"] / "state" / "B-sess" / f"{sk}.aborted.json").exists()


def test_resume_continues_the_attempt_count(work, monkeypatch):
    sk = {t["question_id"]: t["store_key"] for t in work["table"]}
    first = sk[sorted(sk)[0]]
    R.write_json(work["w"] / "state" / "B-sess" / f"{first}.progress.json",
                 {"attempts": [{"attempt": 1, "exit": 4}, {"attempt": 2, "exit": None}]})
    stand_in(monkeypatch, [4, 0, 0, 0])
    real = R.Run.reconcile
    monkeypatch.setattr(R.Run, "reconcile", lambda *a: [])
    calls = []
    orig_search = R.Run.search

    def spy(self, arm, s):
        calls.append(s)
        return orig_search(self, arm, s)

    monkeypatch.setattr(R.Run, "search", spy)
    assert run(work) == 2  # the second question's stand-in exits 0 without a result.json -> abort
    st = state(work, "B-sess", first)
    assert st["state"] == "technical_failure" and [a["attempt"] for a in st["attempts"]] == [1, 2, 3]
    monkeypatch.setattr(R.Run, "reconcile", real)


def test_g3_shortfall_rebuilds_once_then_aborts(work, monkeypatch):
    real = R.Run.ingest_cmd
    seq = iter([3, None, 3, 3, None])  # a third build of the second store would ingest for real

    def cmd(self, system, sk):
        c = next(seq)
        return real(self, system, sk) if c is None else [PY, "-c", f"import sys; sys.exit({c})"]

    monkeypatch.setattr(R.Run, "ingest_cmd", cmd)
    assert run(work) == 2
    assert state(work, "B-sess", sorted(work["table"], key=lambda t: t["question_id"])[0]["store_key"])["state"] == "valid"
    order = sorted(work["table"], key=lambda t: t["question_id"])
    ok = json.loads((work["w"] / "state" / "ingest-bsess" / f"{order[0]['store_key']}.json").read_text())
    assert ok["state"] == "ok" and [t["exit"] for t in ok["tries"]] == [3, 0]
    second = order[1]["store_key"]
    assert sorted(p.name for p in (work["w"] / "logs").glob(f"ingest-bsess-{second}-*")) == \
        [f"ingest-bsess-{second}-b1.log", f"ingest-bsess-{second}-b2.log"]
    assert not (work["w"] / "state" / "ingest-bsess" / f"{second}.json").exists()


def test_unexpected_ingest_failure_pauses(work, monkeypatch):
    monkeypatch.setattr(R.Run, "ingest_cmd", lambda self, system, sk: [PY, "-c", "import sys; sys.exit(1)"])
    assert run(work) == R.EXIT_PAUSE


def test_g4_scan(work):
    assert run(work) == 0
    r = R.Run(R.argparse.Namespace(work=str(work["w"]), data=str(work["data"]), phase="smoke"))
    sk = work["arm"][0]["store_key"]
    st = r.store("bsess", sk)
    assert r.g4_scan("bsess", sk) == []
    (st / "note.json").write_text(json.dumps({"h": "0" * 20 + "e3c4aa01" + "0" * 36}))
    (st / "memory-map.json").write_text(json.dumps({"x": {"session_key": "e3c4aa01"}}))
    leaks = r.g4_scan("bsess", sk)
    assert len(leaks) == 1 and "memory-map.json" in leaks[0]  # the digest passes, the exact id does not
    (st / "answer_a1.txt").write_text("")
    assert any(x.startswith("paths") for x in r.g4_scan("bsess", sk))


def test_g5_swapped_sessions_fail(work):
    assert run(work) == 0
    r = R.Run(R.argparse.Namespace(work=str(work["w"]), data=str(work["data"]), phase="smoke"))
    rec = next(x for x in work["arm"] if len(x["sessions"]) == 3)
    sk = rec["store_key"]
    st = state(work, "B-sess", sk)
    units = json.loads((Path(st["attempts"][0]["dir"]) / "result.json").read_text())["units"]
    assert r.reconcile("B-sess", sk, units) == []
    swapped = [dict(u) for u in units]
    swapped[0]["session_key"], swapped[1]["session_key"] = units[1]["session_key"], units[0]["session_key"]
    assert len(r.reconcile("B-sess", sk, swapped)) == 2
    # M0: the unit's session comes from the payload; the external map must agree with it
    m0 = r.store("m0", sk)
    m0.mkdir(parents=True)
    keys = [s["key"] for s in rec["sessions"]]
    mm = {"u1": {"session_key": keys[0]}, "u2": {"session_key": keys[1]}}
    (m0 / "memory-map.json").write_text(json.dumps(mm))
    good = [{"unit_id": "u1", "session_key": keys[0]}, {"unit_id": "u2", "session_key": keys[1]}]
    assert r.reconcile("M0", sk, good) == []
    mm["u1"], mm["u2"] = mm["u2"], mm["u1"]
    (m0 / "memory-map.json").write_text(json.dumps(mm))
    assert len(r.reconcile("M0", sk, good)) == 2


def test_refusals(work, monkeypatch):
    assert run(work, phase="full") == 2  # --wait-scale in the full run
    assert R.main(["run", "--work", str(work["w"]), "--data", str(work["data"]), "--phase", "full",
                   "--arms", "N-3.11.2", "--pkg-3113", "x", "--pkg-3112", "y"]) == 2  # no G2
    assert run(work, arms="M0") == 2  # --m0-python missing
    monkeypatch.setenv("NOX_SALIENCE_MODE", "off")
    assert run(work) == 2


def test_projection(work):
    w = work["w"]
    recs = {r["store_key"]: r for r in work["arm"]}
    sk = sorted(recs)[0]
    led = L.Ledger(w / "ledger", {"arm": "M0", "store_key": sk, "phase": "smoke"})
    led.reserve(2_000_000_000, "embed")
    L.Ledger(w / "ledger", {"arm": "M0", "store_key": sk, "phase": "full"}).reserve(9, "embed")  # not smoke
    assert R.main(["project", "--work", str(w)]) == 0
    plan = json.loads((w / "gates" / "G9-projection.json").read_text())
    total = sum(R.haystack_chars(r) for r in recs.values())
    scale = total / R.haystack_chars(recs[sk]) * 1.3
    assert plan["arms"]["M0"]["projected_usd"] == round(2.0 / 1.2 * scale, 4)  # an embedding: reservation / 1.2
    assert plan["arms"]["M0"]["projected_reserved_usd"] == round(2.0 * scale, 4)
    assert plan["committed_so_far_usd"] == (2_000_000_000 + 9) / L.NANO
    assert plan["fits"] is (plan["projected_total_usd"] <= 30)


def test_projection_over_the_cap_lists_the_drop_order(work):
    w = work["w"]
    sk = sorted(r["store_key"] for r in work["arm"])[0]
    for arm, usd in (("N-core", 5), ("M0-off", 5), ("M0", 1)):
        L.Ledger(w / "ledger", {"arm": arm, "store_key": sk, "phase": "smoke"}).reserve(usd * L.NANO, "embed")
    assert R.main(["project", "--work", str(w)]) == 1
    plan = json.loads((w / "gates" / "G9-projection.json").read_text())
    assert plan["drop"][0] == "N-core" and "owner" in plan["note"]


@pytest.mark.skipif(not ENV_ALL, reason="needs LME_NOX_PKG_3113/3112, LME_M0_PYTHON, LME_NCORE_PYTHON")
def test_all_arms_behind_the_fake(work, tmp_path, monkeypatch):
    monkeypatch.setenv("GEMINI_API_KEY", "fake-key")
    monkeypatch.setenv("GOOGLE_API_KEY", "fake-key")
    code = R.main(["run", "--work", str(work["w"]), "--data", str(work["data"]), "--phase", "smoke", "--questions", "all",
                   "--arms", ",".join(R.ARMS), "--wait-scale", "0", "--fake",
                   "--pkg-3113", os.environ["LME_NOX_PKG_3113"], "--pkg-3112", os.environ["LME_NOX_PKG_3112"],
                   "--m0-python", os.environ["LME_M0_PYTHON"], "--ncore-python", os.environ["LME_NCORE_PYTHON"]])
    assert code == 0, [p.read_text()[-400:] for p in (work["w"] / "logs").glob("*.log")] + \
        [p.read_text()[-400:] for p in (work["w"] / "attempts").rglob("*.log")]
    for arm in R.ARMS:
        for r in work["arm"]:
            assert state(work, arm, r["store_key"])["state"] == "valid", (arm, r["store_key"])
    tot = L.read_total(work["w"] / "ledger")
    lines = R.read_jsonl(work["w"] / "ledger" / "ledger.jsonl")
    assert tot["reservations"] > 0 and {x["arm"] for x in lines} >= {"N-3.11.3", "N-3.11.2", "M0", "M0-off", "N-core"}
    assert R.main(["export", "--work", str(work["w"]), "--out", str(tmp_path / "arms")]) == 0
    table = SC.index_table(R.read_jsonl(work["w"] / "input" / "scorer-table.jsonl"))
    for arm in R.ARMS:
        SC.validate_arm(arm, R.read_jsonl(tmp_path / "arms" / f"{arm}.jsonl"), table)


def test_a_swapped_result_aborts_the_run(work, monkeypatch):
    """G5 inside the run: a driver whose result.json swaps two sessions makes the run abort."""
    real = R.Run.search_cmd

    def cmd(self, arm, sk, att):
        swap = ("import json,subprocess,sys,pathlib; c=subprocess.run(" + json.dumps(real(self, arm, sk, att)) + ").returncode; "
                f"p=pathlib.Path({str(att)!r})/'result.json'; r=json.loads(p.read_text()); u=r['units']; "
                "u[0]['session_key'],u[-1]['session_key']=u[-1]['session_key'],u[0]['session_key']; "
                "p.write_text(json.dumps(r)); sys.exit(c)")
        return [PY, "-c", swap]

    monkeypatch.setattr(R.Run, "search_cmd", cmd)
    assert run(work) == 2


def test_a_leaky_store_aborts_the_run(work, monkeypatch):
    """G4 inside the run: an ingest that leaves a file named with a session id makes the run abort."""
    real = R.Run.ingest_cmd

    def cmd(self, system, sk):
        st = self.store(system, sk)
        return [PY, "-c", "import subprocess,sys,pathlib; c=subprocess.run(" + json.dumps(real(self, system, sk)) + ").returncode; "
                f"(pathlib.Path({str(st)!r})/'sharegpt_x.md').write_text(''); sys.exit(c)"]

    monkeypatch.setattr(R.Run, "ingest_cmd", cmd)
    assert run(work) == 2


def test_reading_a_wal_snapshot_leaves_nothing_beside_it(tmp_path):
    db = tmp_path / "snapshot.db"
    con = R.sqlite3.connect(db)
    con.execute("PRAGMA journal_mode=WAL")
    con.execute("CREATE TABLE t(x)")
    con.execute("INSERT INTO t VALUES (1)")
    con.commit()
    con.execute("PRAGMA wal_checkpoint(TRUNCATE)")
    con.close()
    assert sorted(p.name for p in tmp_path.iterdir()) == ["snapshot.db"]
    ro = R.read_only(db)
    assert ro.execute("SELECT x FROM t").fetchall() == [(1,)]
    ro.close()
    assert sorted(p.name for p in tmp_path.iterdir()) == ["snapshot.db"]


def test_waits_between_attempts_are_10_and_60_seconds(work, monkeypatch):
    slept, real_sleep = [], R.time.sleep
    # subprocess polls with short sleeps of its own; only the orchestrator's waits are recorded
    monkeypatch.setattr(R.time, "sleep", lambda s: slept.append(s) if s >= 1 else real_sleep(s))
    stand_in(monkeypatch, [4] * 6)
    assert R.main(["run", "--work", str(work["w"]), "--data", str(work["data"]), "--phase", "smoke",
                   "--questions", "all", "--arms", "B-sess"]) == 0
    assert slept == [10, 60, 10, 60]


def test_projection_counts_reconciled_usage(work):
    w = work["w"]
    sk = sorted(r["store_key"] for r in work["arm"])[0]
    led = L.Ledger(w / "ledger", {"arm": "N-3.11.2", "store_key": sk, "phase": "smoke"})
    rid = led.reserve(1_000_000, "generate")
    led.reconcile(rid, 1_000_000, 12_000)
    R.main(["project", "--work", str(w)])
    plan = json.loads((w / "gates" / "G9-projection.json").read_text())
    assert plan["arms"]["N-3.11.2"]["smoke_usd"] == 12_000 / L.NANO


def test_full_run_continues_the_smoke_ledger(work, tmp_path, monkeypatch):
    (tmp_path / "manifest.json").write_text("{}")
    a = R.argparse.Namespace(data=str(work["data"]), manifest=str(tmp_path / "manifest.json"), work=str(tmp_path / "full"),
                             cap=30.0, ledger=str(work["w"] / "ledger"))
    monkeypatch.setattr(R.B, "main", lambda argv: 0)  # G0 needs the real file's sha256; not under test here
    assert R.cmd_init(a) == 0
    meta = json.loads((tmp_path / "full" / "run-meta.json").read_text())
    assert meta["ledger"] == str((work["w"] / "ledger").resolve())
    a.cap = 31.0
    assert R.cmd_init(R.argparse.Namespace(**{**vars(a), "work": str(tmp_path / "full2")})) == 2  # another cap
