"""Regression tests for the pre-deposit review (2026-12-30): driver, scorer, analyser and adapters. Offline.
run: python3 -m pytest -q test_hardening.py"""
import json
import os
import signal
import subprocess
import time

import pytest

import analyse
import journal
import mem0_arm
import run_full
import score
from test_full_run import HERE, PAID, TURN_USD, UNITS, Job, last_line, start_and_hang, wait_for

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
    with pytest.raises(SystemExit, match="refused"):
        score.score(complete.work, complete.tmp / "manifest.json", tmp_path / "c",
                    {"doi": "d2", "date": "2027-01-01", "code_sha256": run_full.hashes(run_full.SCORING_CODE)})
    amended = deposit_of(doi="10.5281/zenodo.3", label="after results")
    score.score(complete.work, complete.tmp / "manifest.json", tmp_path / "b", amended)
    assert json.loads((tmp_path / "b" / "config.json").read_text())["amended_deposit"] == amended


def deposit_of(**change):
    d = {"doi": "10.5281/zenodo.1", "date": "2026-12-30", "protocol_sha256": run_full.sha_file(HERE / "PROTOCOL.md"),
         "code_sha256": run_full.hashes(run_full.FROZEN)}
    d.update(change)
    return {k: v for k, v in d.items() if v is not None}


@pytest.mark.parametrize("change,ok", [({}, True), ({"date": None}, False), ({"date": "soon"}, False),
                                       ({"date": "2999-01-01"}, False), ({"doi": ""}, False), ({"doi": "not-a-doi"}, False),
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
    step = "search" if arm == "N" else "config"
    good = full_config(arm, step)
    run_full.Run(a).check_config(arm, good, step)
    with pytest.raises(run_full.Stop, match=key):
        run_full.Run(a).check_config(arm, {**good, key: value}, step)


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


# second review (2026-12-30) -----------------------------------------------------------------------------------------

def stop_at_the_cap(tmp_path):
    """A run with a deposit, stopped at its cap: the job and the deposit."""
    job = Job(tmp_path)
    (tmp_path / "DEPOSIT.json").write_text(json.dumps(deposit_of()))
    args = ("--cap", str(2 * TURN_USD), "--deposit", str(tmp_path / "DEPOSIT.json"))
    assert job.run(*args).returncode == 3
    return job, args


def test_there_is_no_switch_that_skips_the_freeze():
    with pytest.raises(SystemExit):
        run_full.parser().parse_args(["--data", "x", "--work", "y", "--allow-driver-change"])


def new_version(**change):
    return deposit_of(**{"doi": "10.5281/zenodo.2", "date": "2026-12-30", "supersedes": "10.5281/zenodo.1",
                         "label": "before results", **change})


@pytest.mark.parametrize("change,ok", [({}, True), ({"doi": "10.5281/zenodo.1"}, False), ({"doi": "d2"}, False),
                                       ({"supersedes": None}, False), ({"label": None}, False),
                                       ({"date": "2999-01-01"}, False), ({"date": "2026-12-01"}, False),
                                       ({"code_sha256": {"score.py": "0"}}, False)])
def test_a_driver_changed_after_the_start_needs_a_new_external_version(tmp_path, change, ok):
    job, args = stop_at_the_cap(tmp_path)
    ledger = job.work / "ledger.jsonl"
    rows = journal.read(ledger)
    next(r for r in rows if r["event"] == "job_start")["pins"]["driver_code_sha256"]["run_full.py"] = "0" * 64
    ledger.write_text("".join(json.dumps(r) + "\n" for r in rows))
    r = job.run(*args)
    assert r.returncode == 2 and "driver_code_sha256" in r.stdout, r.stdout  # the old version does not cover it
    (tmp_path / "DEPOSIT.json").write_text(json.dumps(new_version(**change)))
    r = job.run(*args)
    assert r.returncode == (3 if ok else 2), r.stdout
    if ok:
        assert job.ledger("job_start")[-1]["deposit"]["doi"] == "10.5281/zenodo.2"
        assert job.run(*args).returncode == 3  # and it stays accepted
        config = json.loads((score_job(job) / "config.json").read_text())
        assert [d["doi"] for d in config["run_deposits"]] == ["10.5281/zenodo.1", "10.5281/zenodo.2"]


# only a run whose last job ended with rc 0 is analysed

def load_of(job):
    out = score_job(job)
    return analyse.load(out / "per_question.jsonl", job.tmp / "manifest.json")


def test_a_run_over_the_cap_at_the_last_unit_is_not_analysed(tmp_path):
    job = Job(tmp_path)
    hid, arms = plan_of(job)[-1]
    job.plan(big_search={"unit": f"{hid}:{arms[-1]}", "tokens": 2_000_000})
    assert job.run("--cap", "1").returncode == 3 and len(job.ledger("unit_done")) == UNITS
    with pytest.raises(SystemExit, match="rc=3"):
        load_of(job)
    assert json.loads((job.tmp / "deposit" / "config.json").read_text())["run"]["complete"] is False


@pytest.mark.parametrize("after,match", [([{"event": "job_start"}], "no job_end"),
                                         ([{"event": "job_start"}, {"event": "job_end", "rc": 5}], "rc=5")])
def test_a_job_without_a_final_rc_0_is_not_analysed(tmp_path, after, match):
    job = Job(tmp_path)
    assert job.run().returncode == 0
    start = job.ledger("job_start")[0]
    for row in after:
        journal.append(job.work / "ledger.jsonl", {**(start if row["event"] == "job_start" else {"at": 0}), **row})
    with pytest.raises(SystemExit, match=match):
        load_of(job)


def test_a_refused_rerun_does_not_undo_a_complete_run(tmp_path):
    job = Job(tmp_path)
    assert job.run().returncode == 0
    assert job.run("--cap", "5").returncode == 2
    assert len(load_of(job)[0]) == UNITS


# MN attribution comes from the ADD and UPDATE events alone

def test_an_mn_memory_without_provenance_holds_its_rank_and_no_turn():
    meta = {"id": 3, "tid": 1, "category": "simple", "gold": [1], "turns": 3}
    ingest = {"per_turn": [{"turn": 1, "events": [{"id": "a", "event": "ADD"}]},
                           {"turn": 2, "events": [{"id": "n", "event": "NONE"}]}]}
    search = {"queries": [{"attempts": 1, "error": None,
                           "results": [{"id": "n", "turns": [1]}, {"id": "a", "turns": [1]}]}]}
    row = score.question_row(meta, "MN", [], ingest, search)
    assert row["ranked_turns"] == [None, 1] and row["results_without_provenance"] == 1
    assert row["ndcg10"] == pytest.approx(1 / 1.5849625007211563)
    assert score.question_row(meta, "N", [], ingest, search)["results_without_provenance"] == 0


# the configuration check needs every field

def full_config(arm, step):
    piloted = run_full.piloted_config(arm)
    return {k: piloted[k] for k in run_full.config_fields(arm, step)}


@pytest.mark.parametrize("arm,step", [("M0", "config"), ("MN", "ingest"), ("N", "ingest"), ("N", "search")])
def test_a_missing_configuration_field_stops_the_job(tmp_path, arm, step):
    run = run_full.Run(run_full.parser().parse_args(["--data", "x", "--work", str(tmp_path), "--pkg", "x"]))
    run.check_config(arm, full_config(arm, step), step)
    for key in full_config(arm, step):
        with pytest.raises(run_full.Stop, match=key):
            run.check_config(arm, {k: v for k, v in full_config(arm, step).items() if k != key}, step)


def test_the_data_dependent_exceptions_are_narrow(tmp_path):
    run = run_full.Run(run_full.parser().parse_args(["--data", "x", "--work", str(tmp_path), "--pkg", "x"]))
    run.check_config("MN", {**full_config("MN", "ingest"), "entity_records": 12345}, "ingest")
    run.check_config("N", {**full_config("N", "ingest"), "embedding_dims": []}, "ingest", no_vectors=True)
    run.check_config("N", {**full_config("N", "search"), "switches": None}, "search", search_failed=True)
    for step, key, value in (("ingest", "embedding_dims", []), ("search", "switches", None)):
        with pytest.raises(run_full.Stop, match=key):
            run.check_config("N", {**full_config("N", step), key: value}, step)


# an output is decoded and checked before it counts

@pytest.mark.parametrize("step,text", [("ingest", "{not json"), ("ingest", '{"arm": "M0"}'), ("search", ""),
                                       ("search", '{"arm": "M0", "config": {}, "queries": []}')])
def test_an_unusable_output_with_rc_0_is_a_failed_attempt(tmp_path, step, text):
    bad = {"unit": "0:M0", "step": step, "text": text, "times": 1, "counter": str(tmp_path / "bad")}
    job = Job(tmp_path, bad_output=bad)
    r = job.run()
    assert r.returncode == 0, r.stdout + r.stderr
    assert len(job.ledger("attempt_failed")) == 1 and flags_of(job)["0:M0"] == []
    assert job.paid()["0:M0", 0] == 1  # journaled turns are not paid again


def test_an_output_that_is_never_usable_is_an_adapter_failure(tmp_path):
    bad = {"unit": "0:M0", "step": "ingest", "text": "[]", "times": 9, "counter": str(tmp_path / "bad")}
    job = Job(tmp_path, bad_output=bad)
    assert job.run().returncode == 0
    assert flags_of(job)["0:M0"] == ["adapter_failed", "ingestion_incomplete"]
    assert len(job.ledger("attempt_failed")) == 3 and not (job.work / "h0" / "M0" / "ingest.ok").exists()


# a repeated cid keeps both requests

def test_a_cid_repeated_after_a_crash_keeps_both_reservations(tmp_path):
    job = Job(tmp_path)
    marker = tmp_path / "marker"
    hang = {"unit": "1:M0", "turn": 1, "marker": str(marker)}
    job.plan(hang=hang, fixed_cid="same")
    proc, _ = start_and_hang_with(job, marker)
    os.killpg(proc.pid, signal.SIGKILL)
    proc.communicate()
    r = job.run()
    assert r.returncode == 0, r.stdout + r.stderr
    spent = float(last_line(r.stdout).split("spent_usd=")[1])
    assert spent == pytest.approx(PAID * TURN_USD + 4000 * 0.75e-6 + OUTPUT_USD, abs=1e-3)


def start_and_hang_with(job, marker):
    proc = subprocess.Popen(job.cmd(), env=job.env(), stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True,
                            start_new_session=True)
    wait_for(marker, proc)
    return proc, int(marker.read_text())


# §7: the projection of the pilot

def test_a_projection_above_the_cap_stops_before_the_first_call(tmp_path):
    parse = lambda *x: run_full.Run(run_full.parser().parse_args(["--data", "x", "--work", str(tmp_path), *x]))
    parse("--cap", "130").check_projection()
    for args in (("--cap", "60"), ("--cap", "64", "--prior-usd", "1.6")):
        with pytest.raises(run_full.Stop, match="projects"):
            parse(*args).check_projection()
