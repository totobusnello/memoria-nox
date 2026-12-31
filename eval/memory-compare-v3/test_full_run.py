"""Offline tests of the full-run driver with a fake adapter: no network, no dataset.
run: python3 -m pytest -q test_full_run.py"""
import collections
import hashlib
import json
import os
import signal
import subprocess
import sys
import time
from pathlib import Path

import pytest

import analyse
import journal
import run_full
import score

HERE = Path(__file__).resolve().parent
MARKER = "ZZDATASETTEXT"
KEY = "fake-key-ZZSECRET"
TURN_USD = 1000 * 0.75e-6


def synthetic(tmp: Path, histories=6, turns=3):
    """MemBench-shaped data and its manifest. History 2 has two marked turns, history 4 none."""
    rows, items = [], []
    for i in range(histories):
        gold = [] if i == 4 else [0, 1] if i == 2 else [1]
        items.append({"tid": i % 3, "message_list": [{"user": f"{MARKER} u{i}.{t}", "agent": f"{MARKER} a"}
                                                      for t in range(turns)],
                      "QA": {"question": f"{MARKER} q{i}?", "target_step_id": gold}})
        rows.append({"id": i, "tid": i % 3, "category": "simple", "gold": gold, "turns": turns})
    raw = json.dumps({"simple": {"g": items}}).encode()
    (tmp / "data").mkdir()
    (tmp / "data" / "FirstAgentDataLowLevel_multiple_0.json").write_bytes(raw)
    manifest = {"source_sha256": hashlib.sha256(raw).hexdigest(), "retained": rows, "sample_ids": [0, 2, 4, 5]}
    (tmp / "manifest.json").write_text(json.dumps(manifest))
    return manifest


class Job:
    def __init__(self, tmp: Path, **plan):
        tmp.mkdir(exist_ok=True)
        self.tmp, self.work = tmp, tmp / "work"
        self.manifest = synthetic(tmp)
        self.pay_log = tmp / "paid.jsonl"
        self.plan(**plan)

    def plan(self, **plan):
        (self.tmp / "plan.json").write_text(json.dumps({"pay_log": str(self.pay_log), **plan}))

    def cmd(self, *extra):
        return [sys.executable, str(HERE / "run_full.py"), "--data", str(self.tmp / "data"), "--work", str(self.work),
                "--manifest", str(self.tmp / "manifest.json"), "--fake-arms", str(HERE / "fake_arm.py"), *extra]

    def env(self):
        return {**os.environ, "FAKE_PLAN": str(self.tmp / "plan.json"), "GEMINI_API_KEY": KEY, "OPENAI_API_KEY": KEY}

    def run(self, *extra):
        return subprocess.run(self.cmd(*extra), env=self.env(), capture_output=True, text=True, timeout=120)

    def paid(self):
        return collections.Counter((r["unit"], r["what"]) for r in journal.read(self.pay_log))

    def ledger(self, event):
        return [r for r in journal.read(self.work / "ledger.jsonl") if r["event"] == event]

    def deposit(self):
        score.score(self.work, self.tmp / "manifest.json", self.tmp / "deposit")
        return [json.loads(line) for line in (self.tmp / "deposit" / "per_question.jsonl").read_text().splitlines()]


UNITS = 18  # 5 histories with a marked turn x N, M0, B + MN on histories 0, 2, 5 (4 is in the sample but has none)
PAID = UNITS * (3 + 1)


def last_line(text):
    return text.strip().splitlines()[-1]


def files_containing(root: Path, needle: str):
    return [p for p in root.rglob("*") if p.is_file() and needle.encode() in p.read_bytes()]


def test_complete_run_scores_and_analyses_without_text_or_keys(tmp_path):
    job = Job(tmp_path)
    r = job.run()
    assert r.returncode == 0, r.stdout + r.stderr
    assert "JOB_FIM rc=0" in last_line(r.stdout) and f"units={UNITS}/{UNITS}" in last_line(r.stdout)
    assert sum(job.paid().values()) == PAID and set(job.paid().values()) == {1}
    assert not files_containing(job.work, KEY), "a key reached disk"
    assert "<redacted>" in (job.work / "h0" / "N" / "ingest.log").read_text()
    assert KEY not in r.stdout + r.stderr
    rows = job.deposit()
    assert len(rows) == UNITS
    assert not files_containing(tmp_path / "deposit", MARKER), "dataset text reached the deposit"
    result = analyse.analyse(rows, job.manifest)
    assert result["confirmatory"]["difference"] == 0 and result["confirmatory"]["reading"] == "equivalent"
    assert result["removed_questions_without_gold"] == 1
    sums = dict(reversed(line.split("  ")) for line in (tmp_path / "deposit" / "SHA256SUMS").read_text().splitlines())
    assert all(hashlib.sha256((tmp_path / "deposit" / n).read_bytes()).hexdigest() == h for n, h in sums.items())
    assert "host" not in json.loads((tmp_path / "deposit" / "config.json").read_text())["pins"]
    assert (tmp_path / "deposit" / "stores.sha256").read_text().count("\n") == UNITS
    again = job.run()
    assert again.returncode == 0 and sum(job.paid().values()) == PAID


def test_the_export_keeps_chars_per_token_search_time_and_calls_of_unfinished_units(tmp_path):
    job = Job(tmp_path)
    proc, _ = start_and_hang(job, "1:M0", 2)  # two turns paid, the third in flight
    os.killpg(proc.pid, signal.SIGKILL)
    proc.wait()
    job.deposit()
    read = lambda name: [json.loads(x) for x in (tmp_path / "deposit" / name).read_text().splitlines()]
    aborted = [c for c in read("calls.jsonl") if not c["unit_done"]]
    assert {(c["id"], c["arm"]) for c in aborted} == {(1, "M0")} and len(aborted) == 3
    assert sum(bool(c.get("unconfirmed")) for c in aborted) == 1
    cpt = json.loads((tmp_path / "deposit" / "chars-per-token.json").read_text())
    assert cpt["1"] == 4.0
    units = read("units.jsonl")
    assert units and all(u["chars_per_token"] == cpt[str(u["id"])] and "search_ms" in u for u in units)
    costs = json.loads((tmp_path / "deposit" / "costs.json").read_text())
    assert costs["M0"]["usd_unfinished_units"] > 2 * TURN_USD and costs["N"]["usd_unfinished_units"] == 0


def test_arm_order_rotates_within_the_histories_that_have_the_same_arms():
    manifest = {"retained": [{"id": i} for i in range(12)], "sample_ids": [0, 2, 4, 6, 8, 10]}
    plan = run_full.arm_order(manifest)
    for size, each in ((3, 2), (4, None)):
        first = collections.Counter(arms[0] for _, arms in plan if len(arms) == size)
        assert each is None or set(first.values()) == {each}
        assert sum(first.values()) == 6 and max(first.values()) - min(first.values()) <= 1
    assert all(("MN" in arms) == (i % 2 == 0) for i, arms in plan)


def wait_for(path: Path, proc):
    end = time.time() + 60
    while not path.exists():
        assert proc.poll() is None and time.time() < end, "the job ended before reaching the hang point"
        time.sleep(0.02)


def start_and_hang(job, unit, turn):
    marker = job.tmp / "marker"
    job.plan(hang={"unit": unit, "turn": turn, "marker": str(marker)})
    proc = subprocess.Popen(job.cmd(), env=job.env(), stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True,
                            start_new_session=True)
    wait_for(marker, proc)
    return proc, int(marker.read_text())


@pytest.mark.parametrize("unit,turn", [("1:M0", 2), ("2:MN", 0), ("3:N", "search")])
def test_killed_in_the_middle_then_resumed_pays_nothing_twice(tmp_path, unit, turn):
    job = Job(tmp_path)
    proc, _ = start_and_hang(job, unit, turn)
    before = job.paid()
    os.killpg(proc.pid, signal.SIGKILL)  # as a reboot: driver and adapter die, no handler runs
    out = proc.communicate()[0]
    assert "JOB_FIM" not in out and before
    hid, arm = unit.split(":")
    assert not (job.work / f"h{hid}" / arm / f"{'search' if turn == 'search' else 'ingest'}.json").exists()
    r = job.run()
    assert r.returncode == 0, r.stdout + r.stderr
    assert sum(job.paid().values()) == PAID and set(job.paid().values()) == {1}
    assert len(job.ledger("unit_done")) == UNITS
    # the request in flight at the kill is charged at its bound: 4000 bytes in, the maximum output
    spent = float(last_line(r.stdout).split("spent_usd=")[1])
    assert spent == pytest.approx(PAID * TURN_USD + 4000 * 0.75e-6 + 128_000 * 4.50e-6, abs=1e-3)


def test_an_adapter_left_running_by_a_dead_driver_blocks_a_second_job(tmp_path):
    job = Job(tmp_path)
    proc, adapter = start_and_hang(job, "1:N", 1)
    proc.kill()
    proc.wait()
    try:
        r = job.run()
        assert r.returncode == 2 and "REFUSED" in r.stderr and "JOB_FIM" not in r.stdout
    finally:
        os.kill(adapter, signal.SIGKILL)
    time.sleep(0.3)
    assert job.run().returncode == 0 and set(job.paid().values()) == {1}


def test_sigterm_writes_job_fim_and_the_run_resumes(tmp_path):
    job = Job(tmp_path)
    proc, adapter = start_and_hang(job, "0:M0", 1)
    proc.terminate()
    out = proc.communicate(timeout=60)[0]
    assert proc.returncode == 5 and "JOB_FIM rc=5" in last_line(out)
    with pytest.raises(ProcessLookupError):
        os.kill(adapter, 0)
    assert job.run().returncode == 0 and set(job.paid().values()) == {1}


def test_stops_at_the_cap_and_stays_stopped(tmp_path):
    job = Job(tmp_path)
    cap = 9.5 * TURN_USD
    r = job.run("--cap", str(cap))
    assert r.returncode == 3, r.stdout + r.stderr
    assert "JOB_FIM rc=3" in last_line(r.stdout)
    paid = sum(job.paid().values())
    assert paid == 10  # stopped by the first operation at or over the cap, inside a unit
    again = job.run("--cap", str(cap))
    assert again.returncode == 3 and sum(job.paid().values()) == paid



def test_spend_outside_the_work_directory_counts(tmp_path):
    job = Job(tmp_path)
    assert job.run("--cap", "1", "--prior-usd", "1").returncode == 3 and not job.paid()


def test_failures_score_zero_are_counted_and_do_not_abort(tmp_path):
    job = Job(tmp_path, faults={"0:N": "incomplete", "1:M0": "empty", "2:N": "search_error", "3:M0": "crash",
                                "5:MN": "no_results"})
    r = job.run()
    assert r.returncode == 0, r.stdout + r.stderr
    flags = {f"{u['id']}:{u['arm']}": u["flags"] for u in job.ledger("unit_done")}
    assert flags["0:N"] == ["ingestion_incomplete"]
    assert flags["1:M0"] == ["empty_store", "ingestion_incomplete"]
    assert flags["2:N"] == ["search_error"]
    assert flags["3:M0"] == ["adapter_failed", "ingestion_incomplete"]
    assert flags["5:MN"] == ["no_results"]
    assert len(job.ledger("attempt_failed")) == 3  # one try and two retries, then it is counted
    rows = {f"{q['id']}:{q['arm']}": q for q in job.deposit()}
    assert all(rows[k]["ndcg10"] == 0 for k in ("0:N", "1:M0", "2:N", "3:M0", "5:MN"))
    assert rows["0:M0"]["ndcg10"] > 0
    result = analyse.analyse(list(rows.values()), job.manifest)
    assert result["descriptive"]["N"]["questions_scored_zero_by_failure"] == 2
    assert result["sensitivity_without_technical_failures"]["M0_minus_N"]["questions"] == 1  # history 5 only
    assert result["confirmatory"]["questions"] == 5


def test_units_failing_in_a_row_stop_the_job_for_the_owner(tmp_path):
    job = Job(tmp_path, faults={u: "incomplete" for u in ("0:N", "0:M0", "0:MN")})
    r = job.run()
    assert r.returncode == 4 and "JOB_FIM rc=4" in last_line(r.stdout)
    assert len(job.ledger("unit_done")) == 3


def test_the_cap_wins_over_the_breaker_on_the_same_unit(tmp_path):
    faults = {u: "incomplete" for u in ("0:N", "0:M0", "0:MN")}
    probe = Job(tmp_path / "probe", faults=faults)
    assert probe.run().returncode == 4
    job = Job(tmp_path / "job", faults=faults)
    # a cap that only the last operation of the third failed unit reaches
    r = job.run("--cap", str((sum(probe.paid().values()) - 0.5) * TURN_USD))
    assert r.returncode == 3 and "JOB_FIM rc=3" in last_line(r.stdout), r.stdout + r.stderr
    assert len(job.ledger("unit_done")) == 3


def test_resume_refuses_changed_adapter_code_or_data(tmp_path):
    job = Job(tmp_path)
    assert job.run("--cap", str(2 * TURN_USD)).returncode == 3
    ledger = job.work / "ledger.jsonl"
    rows = journal.read(ledger)
    next(r for r in rows if r["event"] == "job_start")["pins"]["adapter_code_sha256"]["mem0_arm.py"] = "0" * 64
    ledger.write_text("".join(json.dumps(r) + "\n" for r in rows))
    r = job.run()
    assert r.returncode == 2 and "adapter_code_sha256" in r.stdout


def test_fake_arms_refuse_the_real_manifest_and_a_real_run_needs_the_deposit(tmp_path):
    job = Job(tmp_path)
    r = subprocess.run([x if x != str(tmp_path / "manifest.json") else str(HERE / "manifest.json") for x in job.cmd()],
                       env=job.env(), capture_output=True, text=True)
    assert r.returncode == 2 and "synthetic" in r.stdout and not job.paid()
    r = subprocess.run([sys.executable, str(HERE / "run_full.py"), "--data", str(tmp_path / "data"), "--work",
                        str(tmp_path / "real"), "--pkg", str(tmp_path)], env=job.env(), capture_output=True, text=True)
    assert r.returncode == 2 and "deposit" in r.stdout
