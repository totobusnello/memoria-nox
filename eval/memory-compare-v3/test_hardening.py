"""Regression tests for the pre-deposit review (2026-12-30): driver, scorer, analyser and adapters. Offline.
run: python3 -m pytest -q test_hardening.py"""
import json
import os
import signal
import time

import pytest

import analyse
import journal
import mem0_arm
import run_full
import score
from test_full_run import HERE, PAID, TURN_USD, UNITS, Job, last_line, start_and_hang

OUTPUT_USD = 128_000 * 4.50e-6  # the model's documented maximum output


def plan_of(job):
    return run_full.arm_order(job.manifest, skip=[4])


def score_job(job, manifest=None):
    score.score(job.work, manifest or job.tmp / "manifest.json", job.tmp / "deposit")
    return job.tmp / "deposit"


def flags_of(job):
    return {f"{u['id']}:{u['arm']}": u["flags"] for u in job.ledger("unit_done")}


# 2.1: only an output confirmed by rc 0 counts -------------------------------------------------------------------------

def test_an_adapter_that_fails_after_writing_its_output_is_a_failure(tmp_path):
    job = Job(tmp_path, faults={"0:M0": "output_then_fail"})
    r = job.run()
    assert r.returncode == 0, r.stdout + r.stderr
    assert flags_of(job)["0:M0"] == ["adapter_failed", "ingestion_incomplete"]
    assert len(job.ledger("attempt_failed")) == 3
    assert not (job.work / "h0" / "M0" / "ingest.json").exists()


@pytest.mark.parametrize("left", ['{"arm": "N", "tur', '{"arm": "N", "turns": 3, "per_turn": [], "store": '
                                  '{"records": 0, "turns_with_record": 0}}'])
def test_an_unconfirmed_or_partial_output_is_run_again(tmp_path, left):
    job = Job(tmp_path)
    (job.work / "h0" / "N").mkdir(parents=True)
    (job.work / "h0" / "N" / "ingest.json").write_text(left)
    r = job.run()
    assert r.returncode == 0, r.stdout + r.stderr
    assert flags_of(job)["0:N"] == [] and job.paid()["0:N", 0] == 1


# 2.6: a started attempt counts ----------------------------------------------------------------------------------------

def test_crashes_consume_attempts(tmp_path):
    job = Job(tmp_path)
    for n in range(3):
        (job.tmp / "marker").unlink(missing_ok=True)
        proc, _ = start_and_hang(job, "1:M0", n)
        os.killpg(proc.pid, signal.SIGKILL)
        proc.communicate()
    job.plan()
    r = job.run()
    assert r.returncode == 0, r.stdout + r.stderr
    assert flags_of(job)["1:M0"] == ["adapter_failed", "ingestion_incomplete"]
    assert sum(v for (unit, _), v in job.paid().items() if unit == "1:M0") == 2  # turns 0 and 1, nothing after


# 2.5: an unanswered request is charged at a bound ---------------------------------------------------------------------

def test_an_unanswered_request_is_charged_from_its_size_and_the_maximum_output(tmp_path):
    path = tmp_path / "calls.jsonl"
    journal.append(path, {"cid": "1", "phase": "start", "kind": "llm", "bytes": 1_000_000})
    journal.append(path, {"cid": "2", "phase": "start", "kind": "embed", "bytes": 1_000_000})
    llm, embed = [journal.cost(c, 4) for c in journal.calls(path)]
    assert llm == pytest.approx(0.75 + OUTPUT_USD) and embed == pytest.approx(0.15)
    with pytest.raises(KeyError):  # no size, no bound: never a made-up constant
        journal.cost({"kind": "llm", "unconfirmed": True}, 4)


# 2.3: the cap --------------------------------------------------------------------------------------------------------

@pytest.mark.parametrize("args", [("--cap", "130.01"), ("--cap", "nan"), ("--cap", "inf"), ("--cap", "0"),
                                  ("--prior-usd", "-1"), ("--prior-usd", "nan")])
def test_invalid_cap_or_prior_spend_is_refused(tmp_path, args):
    job = Job(tmp_path)
    r = job.run(*args)
    assert r.returncode == 2 and not job.paid(), r.stdout


def test_cap_and_prior_spend_are_fixed_at_the_first_start(tmp_path):
    job = Job(tmp_path)
    assert job.run("--cap", str(5 * TURN_USD)).returncode == 3
    paid = sum(job.paid().values())
    for args, name in (((), "cap"), (("--cap", str(5 * TURN_USD), "--prior-usd", "0.001"), "prior_usd")):
        r = job.run(*args)
        assert r.returncode == 2 and name in r.stdout, r.stdout
    assert sum(job.paid().values()) == paid


# 2.4: searches ---------------------------------------------------------------------------------------------------------

def test_a_cap_crossed_by_the_last_search_ends_with_rc_3(tmp_path):
    job = Job(tmp_path)
    hid, arms = plan_of(job)[-1]
    job.plan(big_search={"unit": f"{hid}:{arms[-1]}", "tokens": 2_000_000})  # US$ 1.50
    r = job.run("--cap", "1")
    assert r.returncode == 3 and "JOB_FIM rc=3" in last_line(r.stdout), r.stdout
    assert len(job.ledger("unit_done")) == UNITS  # the paid result is recorded, the job does not claim success


@pytest.mark.parametrize("arm", ["N", "M0", "MN"])
def test_a_search_receives_the_remaining_budget(tmp_path, arm):
    a = run_full.parser().parse_args(["--data", "x", "--work", str(tmp_path), "--pkg", str(tmp_path), "--cap", "7"])
    cmd, _ = fake_env(a).command(arm, "search", tmp_path, tmp_path, 4.0)
    assert cmd[cmd.index("--budget") + 1] == "7.0"
    assert "--usd-per-char" in cmd if arm == "N" else "--chars-per-token" in cmd


def fake_env(a):
    os.environ.setdefault("GEMINI_API_KEY", "x")
    os.environ.setdefault("OPENAI_API_KEY", "x")
    return run_full.Run(a)


def test_the_mem0_search_stops_before_a_retry_once_the_budget_is_spent(tmp_path, monkeypatch):
    class Meter:
        calls, other_hosts = [], {}

        def take(self):
            out, self.calls = self.calls, []
            return out

    meter = Meter()

    class Memory:
        searches = 0

        def search(self, *a, **kw):
            Memory.searches += 1
            meter.calls.append({"kind": "llm", "status": 200, "in": 1_000_000, "out": 0})
            return {"results": []}

    point = type("P", (), {"id": "a"})()
    monkeypatch.setattr(mem0_arm, "new_memory", lambda arm, store: (Memory(), type("W", (), {"count": {}})()))
    monkeypatch.setattr(mem0_arm, "points", lambda vs: [point])
    Memory.vector_store = None
    (tmp_path / "q.json").write_text('[{"qkey": "question", "query": "?"}]')
    args = type("A", (), {"store": str(tmp_path), "arm": "M0", "queries": str(tmp_path / "q.json"),
                          "out": str(tmp_path / "o.json"), "budget": 0.5, "chars_per_token": 4.0})
    with pytest.raises(SystemExit) as e:
        mem0_arm.cmd_search(args, meter)
    assert e.value.code == journal.BUDGET_EXIT and Memory.searches == 1


# 2.7: no paid search for a unit already condemned ----------------------------------------------------------------------

def test_an_incomplete_ingestion_is_not_searched(tmp_path):
    job = Job(tmp_path, faults={"0:N": "incomplete"})
    assert job.run().returncode == 0
    assert job.paid()["0:N", "search"] == 0 and flags_of(job)["0:N"] == ["ingestion_incomplete"]
    assert sum(job.paid().values()) == PAID - 1


# 1.1: MN attribution is for MN only ------------------------------------------------------------------------------------

@pytest.mark.parametrize("arm", ["M0", "B", "N"])
def test_arms_without_extraction_keep_the_turns_of_their_results(arm):
    meta = {"id": 3, "tid": 1, "category": "simple", "gold": [1], "turns": 3}
    ingest = {"per_turn": [{"turn": 0, "events": [{"id": "a", "event": "ADD"}]},
                           {"turn": 2, "events": [{"id": "a", "event": "UPDATE"}]}]}
    search = {"queries": [{"attempts": 1, "error": None, "results": [{"id": "a", "turns": [1]}]}]}
    assert score.question_row(meta, arm, [], ingest, search)["ranked_turns"] == [1]
    assert score.question_row(meta, "MN", [], ingest, search)["ranked_turns"] == [0, 2]


# 1.2 and 2.2: frozen code and manifest --------------------------------------------------------------------------------

@pytest.fixture(scope="module")
def complete(tmp_path_factory):
    job = Job(tmp_path_factory.mktemp("complete"))
    assert job.run().returncode == 0
    return job


def tampered(job, tmp_path, what):
    m = json.loads((job.tmp / "manifest.json").read_text())
    if what == "gold":
        m["retained"][0]["gold"] = [0]
    elif what == "tid":
        m["retained"][0]["tid"] = 9
    else:
        m["sample_ids"] = [0, 2, 4]
    (tmp_path / "other.json").write_text(json.dumps(m))
    return tmp_path / "other.json"


@pytest.mark.parametrize("what", ["gold", "tid", "sample_ids"])
def test_scorer_and_analyser_refuse_another_manifest(complete, tmp_path, what):
    other = tampered(complete, tmp_path, what)
    with pytest.raises(SystemExit, match="manifest"):
        score.score(complete.work, other, tmp_path / "bad")
    score.score(complete.work, complete.tmp / "manifest.json", tmp_path / "good")
    with pytest.raises(SystemExit, match="manifest"):
        analyse.load(tmp_path / "good" / "per_question.jsonl", other)
    rows, manifest, inputs = analyse.load(tmp_path / "good" / "per_question.jsonl", complete.tmp / "manifest.json")
    assert len(rows) == UNITS and set(inputs) == {"manifest_sha256", "scores_sha256", "analyser_sha256"}
    (tmp_path / "good" / "per_question.jsonl").write_text("")
    with pytest.raises(SystemExit, match="per_question"):
        analyse.load(tmp_path / "good" / "per_question.jsonl", complete.tmp / "manifest.json")


def test_the_deposit_holds_the_frozen_sources(complete, tmp_path):
    score.score(complete.work, complete.tmp / "manifest.json", tmp_path / "out")
    for name in ("score.py", "analyse.py", "test_score.py", "run_full.py", "PROTOCOL.md"):
        assert (tmp_path / "out" / "code" / name).read_bytes() == (HERE / name).read_bytes()
    assert "code/score.py" in (tmp_path / "out" / "SHA256SUMS").read_text()


def test_scorer_refuses_code_changed_after_the_run_started_unless_deposited_again(complete, tmp_path, monkeypatch):
    real = run_full.hashes
    monkeypatch.setattr(run_full, "hashes", lambda names: {**real(names), **({"score.py": "0" * 64}
                                                           if "score.py" in names else {})})
    with pytest.raises(SystemExit, match="score.py"):
        score.score(complete.work, complete.tmp / "manifest.json", tmp_path / "a")
    amended = {"doi": "d2", "date": "2027-01-01", "code_sha256": run_full.hashes(run_full.SCORING_CODE)}
    score.score(complete.work, complete.tmp / "manifest.json", tmp_path / "b", amended)
    assert json.loads((tmp_path / "b" / "config.json").read_text())["amended_deposit"] == amended


def deposit_of(**change):
    d = {"doi": "10.5281/zenodo.1", "date": "2026-12-30", "protocol_sha256": run_full.sha_file(HERE / "PROTOCOL.md"),
         "code_sha256": run_full.hashes(run_full.FROZEN)}
    d.update(change)
    return {k: v for k, v in d.items() if v is not None}


@pytest.mark.parametrize("change,ok", [({}, True), ({"date": None}, False), ({"date": "soon"}, False),
                                       ({"date": "2999-01-01"}, False), ({"doi": ""}, False),
                                       ({"code_sha256": None}, False), ({"code_sha256": {"score.py": "0"}}, False)])
def test_the_deposit_needs_doi_date_and_the_hashes_of_all_code(tmp_path, change, ok):
    (tmp_path / "DEPOSIT.json").write_text(json.dumps(deposit_of(**change)))
    a = run_full.parser().parse_args(["--data", "x", "--work", str(tmp_path), "--pkg", "x",
                                      "--deposit", str(tmp_path / "DEPOSIT.json")])
    if ok:
        assert run_full.Run(a).check_deposit()["doi"]
    else:
        with pytest.raises(run_full.Stop):
            run_full.Run(a).check_deposit()


# 1.3: the effective configuration is the piloted one ------------------------------------------------------------------

@pytest.mark.parametrize("arm,key,value", [("M0", "threshold", 0.2), ("M0", "embedding_dims", 768),
                                           ("MN", "embedder_model", "other"), ("MN", "llm_model", None),
                                           ("N", "top_k", 5)])
def test_a_configuration_that_differs_from_the_pilot_stops_the_job(tmp_path, arm, key, value):
    a = run_full.parser().parse_args(["--data", "x", "--work", str(tmp_path), "--pkg", "x"])
    piloted = run_full.piloted_config(arm)
    run_full.Run(a).check_config(arm, {**piloted, "entity_records": 0})
    with pytest.raises(run_full.Stop, match=key):
        run_full.Run(a).check_config(arm, {**piloted, key: value})


# 1.5: errors are deposited as a type only ------------------------------------------------------------------------------

def test_a_free_text_error_never_reaches_the_deposit(tmp_path):
    job = Job(tmp_path)
    assert job.run().returncode == 0
    path = job.work / "h0" / "M0" / "calls-search.jsonl"
    journal.append(path, {"cid": "z", "phase": "start", "kind": "llm", "bytes": 1})
    journal.append(path, {"cid": "z", "phase": "end", "kind": "llm", "status": None,
                          "error": "BadRequest: ZZDATASETTEXT u0.0"})
    out = score_job(job)
    assert "ZZDATASETTEXT u0.0" not in (out / "calls.jsonl").read_text()
    assert '"unsanitised"' in (out / "calls.jsonl").read_text()


# MN resume: the memories of the turn in flight are removed (§3) --------------------------------------------------------

def test_resume_deletes_the_memories_of_the_turn_in_flight(monkeypatch):
    point = lambda i, turn: type("P", (), {"id": i, "payload": {"turn": turn}})()
    monkeypatch.setattr(mem0_arm, "points", lambda vs: [point("a", 0), point("b", 1)])
    deleted = []
    m = type("M", (), {"vector_store": None, "delete": lambda self, i: deleted.append(i)})()
    done = {0: {"turn": 0, "events": [{"id": "a", "event": "ADD"}]}}
    assert mem0_arm.resume(m, done, 3) == done and deleted == ["b"]
