#!/usr/bin/env python3
"""Full run of protocol v3: every retained history, arms in rotating order, one host. Resumable: rerun the same
command after a crash or a reboot. See RUNBOOK.md.

usage: run_full.py --data DIR --pkg DIR/node_modules/nox-mem --work DIR --deposit DEPOSIT.json [--cap USD<=130]
Needs GEMINI_API_KEY and OPENAI_API_KEY in the environment (never on the command line, never written).
--work holds dataset text and stores.

Exit codes, repeated on the last log line `JOB_FIM rc=...`: 0 complete; 1 unexpected error; 2 refused to start;
3 spend cap reached; 4 stopped for the owner (provider check, or units failing in a row); 5 interrupted.
A process killed outright (SIGKILL, reboot) writes no JOB_FIM."""
import argparse
import datetime
import fcntl
import hashlib
import json
import math
import os
import platform
import re
import shutil
import signal
import socket
import subprocess
import sys
import time
import traceback
from importlib import metadata
from pathlib import Path

import common
import gate_gold
import journal
from run_pilot import child_env

HERE = common.HERE
CAP_USD = 130.0
BREAKER = 3  # units failing in a row that stop the job: a provider outage must not zero the rest of the run
ADAPTER_CODE = ("common.py", "journal.py", "meter.py", "mem0_arm.py", "nox_arm.mjs", "bm25_arm.py")
DRIVER_CODE = ("run_full.py", "gate_gold.py", "run_pilot.py", "build_manifest.py")
SCORING_CODE = ("score.py", "analyse.py", "test_score.py")  # scorer, analyser and their synthetic fixtures
# what DEPOSIT.json pins by sha256, besides PROTOCOL.md
FROZEN = ADAPTER_CODE + DRIVER_CODE + SCORING_CODE + ("manifest.json", "requirements-v3.txt", "pilot/pilot.json")
MN_MODEL = "gpt-5.4-mini-2026-03-17"
DOI = re.compile(r"10\.\d{4,9}/\S+")
LABELS = ("before results", "after results")
# §8.6: the fields of each step of N; the Mem0 arms report every piloted field at every step
N_FIELDS = {"ingest": ("package_version", "top_k", "embedding_dims", "env_switches"),
            "search": ("package_version", "top_k", "switches")}


def sha_file(path: Path) -> str:
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def hashes(names) -> dict:
    return {p: sha_file(HERE / p) for p in names}


def piloted_config(arm: str) -> dict:
    """The effective configuration the pilot read back for this arm (pilot/pilot.json)."""
    histories = json.loads((HERE / "pilot" / "pilot.json").read_text())["histories"]
    return next(iter(histories.values()))["arms"][arm]["config"]


def config_fields(arm: str, step: str) -> tuple:
    return N_FIELDS[step] if arm == "N" else tuple(piloted_config(arm))


def check_version(deposit: dict, previous: dict = None):
    """§8.5: DEPOSIT.json describes the files next to the code. One that differs from the version the run used
    (previous) is a new external version and says which one it replaces and whether results existed."""
    if not DOI.fullmatch(str(deposit.get("doi") or "")) or deposit.get("protocol_sha256") != sha_file(HERE / "PROTOCOL.md"):
        raise ValueError("DEPOSIT.json needs a doi (10.xxxx/...) and the sha256 of this PROTOCOL.md")
    try:
        date = datetime.date.fromisoformat(str(deposit.get("date"))[:10])
    except ValueError:
        raise ValueError("DEPOSIT.json needs the date of the deposit (YYYY-MM-DD)")
    if date > datetime.datetime.now(datetime.timezone.utc).date():
        raise ValueError("DEPOSIT.json is dated in the future")
    frozen = deposit.get("code_sha256") or {}
    differ = [p for p, h in hashes(FROZEN).items() if frozen.get(p) != h]
    if differ:
        raise ValueError(f"code_sha256 of DEPOSIT.json lacks or differs for: {', '.join(differ)}")
    if previous is not None and deposit != previous:
        if (deposit["doi"] == previous["doi"] or deposit.get("supersedes") != previous["doi"]
                or deposit.get("label") not in LABELS or str(date) < str(previous["date"])[:10]):
            raise ValueError(f"a changed DEPOSIT.json is a new version: its own doi, supersedes={previous['doi']}, "
                             f"label one of {LABELS}, a date not before {previous['date']}")


def usable(arm: str, step: str, path: Path, turns: int) -> bool:
    """The output decodes and has the shape the driver and the scorer read."""
    try:
        out = json.loads(path.read_text())
        if out["arm"] != arm or not isinstance(out["config"], dict):
            return False
        if step == "ingest":
            return (out["turns"] == turns and isinstance(out["per_turn"], list)
                    and all(type(t["turn"]) is int and all("id" in e and "event" in e for e in t.get("events", []))
                            for t in out["per_turn"])
                    and all(type(out["store"][k]) is int for k in ("records", "turns_with_record")))
        queries = out["queries"]
        return (len(queries) == 1 and type(queries[0]["attempts"]) is int and "error" in queries[0]
                and isinstance(queries[0]["results"], list)
                and all(isinstance(r["turns"], list) and all(t is None or type(t) is int for t in r["turns"])
                        for r in queries[0]["results"]))
    except (ValueError, KeyError, TypeError, AttributeError):
        return False


class Stop(Exception):
    def __init__(self, rc, reason):
        super().__init__(reason)
        self.rc, self.reason = rc, reason


def arm_order(manifest: dict, skip=()) -> list:
    """[(history id, [arms in execution order])]. The arms of a history rotate by its rank among the histories that
    have the same set of arms, so each arm goes first equally often."""
    sample, rank, out = set(manifest["sample_ids"]), {}, []
    for row in manifest["retained"]:
        if row["id"] in skip:
            continue
        arms = [a for a in common.FULL_ARMS if a != "MN" or row["id"] in sample]
        k = rank.get(len(arms), 0)
        rank[len(arms)] = k + 1
        out.append((row["id"], arms[k % len(arms):] + arms[:k % len(arms)]))
    return out


def ingestion_flags(arm: str, ingest: dict) -> list:
    flags, store = [], ingest["store"]
    if store["records"] == 0:
        flags.append("empty_store")
    if arm == "MN":
        incomplete = any(t.get("failed") for t in ingest["per_turn"])  # a turn with no fact to store is not a failure
    else:
        incomplete = store["turns_with_record"] < ingest["turns"] or store.get("chunks_without_vector", 0) > 0
    if incomplete or len(ingest["per_turn"]) < ingest["turns"]:
        flags.append("ingestion_incomplete")
    return flags


def unit_flags(arm: str, ingest, search) -> list:
    """§4 failure flags of one unit from the adapter outputs (None: the adapter never produced one)."""
    if ingest is None:
        return ["adapter_failed", "ingestion_incomplete"]
    flags = ingestion_flags(arm, ingest)
    if flags:  # already scores 0: it is not searched (§4)
        return flags
    if search is None:
        return flags + ["adapter_failed", "search_error"]
    query = search["queries"][0]
    if query["error"]:
        flags.append("search_error")
    elif not query["results"]:
        flags.append("no_results")
    return flags


class Run:
    def __init__(self, a):
        self.a = a
        self.work = a.work.resolve()
        self.ledger = self.work / "ledger.jsonl"
        self.cpt, self.costs, self.child = {}, {}, None

    def log(self, text):
        line = f"{time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime())} {text}"
        print(line, flush=True)
        with open(self.work / "driver.log", "a") as f:
            f.write(line + "\n")

    def event(self, event, **kw):
        journal.append(self.ledger, {"event": event, "at": round(time.time(), 1), **kw})

    # -- spend ---------------------------------------------------------------------------------------------------
    def price_file(self, path: Path):
        hid = int(path.parent.parent.name[1:])
        self.costs[path] = sum(journal.cost(c, self.cpt[hid]) for c in journal.calls(path))

    def spent(self) -> float:
        return self.a.prior_usd + sum(self.costs.values())

    def check_cap(self):
        if self.spent() >= self.a.cap:
            raise Stop(3, f"spend cap reached: {self.spent():.4f} of {self.a.cap} USD")

    # -- environment ---------------------------------------------------------------------------------------------
    def pins(self) -> dict:
        a = self.a
        pins = {"host": socket.gethostname(), "manifest_sha256": sha_file(a.manifest),
                "protocol_sha256": sha_file(HERE / "PROTOCOL.md"),
                "cap": a.cap, "prior_usd": a.prior_usd, "scoring_code_sha256": hashes(SCORING_CODE),
                "adapter_code_sha256": hashes(ADAPTER_CODE), "driver_code_sha256": hashes(DRIVER_CODE),
                "python": platform.python_version(), "fake_arms": bool(a.fake_arms)}
        if a.fake_arms:
            return pins
        wrong = {}
        for line in (HERE / "requirements-v3.txt").read_text().splitlines():
            m = re.match(r"^([A-Za-z0-9_.\-]+)==(\S+)", line)
            if m:
                try:
                    have = metadata.version(m[1])
                except metadata.PackageNotFoundError:
                    have = None
                if have != m[2]:
                    wrong[m[1]] = [m[2], have]
        if wrong:
            raise Stop(2, f"Python packages differ from requirements-v3.txt [pinned, installed]: {wrong}")
        lock = a.pkg.resolve().parents[1] / "package-lock.json"
        package = json.loads(lock.read_text())["packages"]["node_modules/nox-mem"]
        piloted = json.loads((HERE / "pilot" / "pilot.json").read_text())["environment"]
        pins["node"] = subprocess.run(["node", "-v"], capture_output=True, text=True).stdout.strip()
        pins["nox_mem"] = {"version": package["version"], "integrity": package["integrity"],
                           "lockfile_sha256": sha_file(lock)}
        if (pins["nox_mem"], pins["node"], pins["python"]) != (piloted["nox_mem"], piloted["node"], piloted["python"]):
            raise Stop(2, f"package, Node or Python differ from the pilot: {pins['nox_mem']['version']} "
                          f"{pins['node']} {pins['python']}")
        return pins

    def check_pins(self, pins, deposit):
        """A resume runs what the last start ran. Only the driver may change, with a new external version (§8.5)."""
        last = next((r for r in reversed(journal.read(self.ledger)) if r["event"] == "job_start"), None)
        if not last:
            return
        previous = last.get("deposit")
        new_version = bool(deposit and previous and deposit != previous)
        if new_version:
            try:
                check_version(deposit, previous)
            except ValueError as e:
                raise Stop(2, str(e))
        changed = [k for k in pins if pins[k] != last["pins"].get(k)]
        if changed and not (new_version and changed == ["driver_code_sha256"]):
            raise Stop(2, f"this work directory was started with a different {', '.join(changed)}")

    def check_deposit(self):
        if not self.a.deposit:
            if self.a.fake_arms:
                return None
            raise Stop(2, "no --deposit: the protocol is deposited before the first scored call (§8.5)")
        try:
            deposit = json.loads(self.a.deposit.read_text())
            check_version(deposit)
        except ValueError as e:
            raise Stop(2, str(e))
        return deposit

    def check_projection(self):
        """§7: the run does not start when the pilot projects more than the cap."""
        projected = json.loads((HERE / "pilot" / "pilot.json").read_text())["projection"]["total_usd"]
        if projected + self.a.prior_usd > self.a.cap:
            raise Stop(2, f"the pilot projects {projected} USD plus {self.a.prior_usd} already spent, above the cap "
                          f"of {self.a.cap}")

    def check_config(self, arm: str, config: dict, step: str = "config", no_vectors=False, search_failed=False):
        """§8.6: every field of the step is there and is the piloted one. The values that depend on the data:
        entity_records (any); embedding_dims (empty when nothing was embedded); switches (none when the search
        failed)."""
        piloted, fields = piloted_config(arm), config_fields(arm, step)
        free = {"entity_records": lambda v: True, "embedding_dims": lambda v: v == [] and no_vectors,
                "switches": lambda v: v is None and search_failed}
        differ = sorted(set(fields) ^ set(config))
        differ += [k for k in fields if k in config and config[k] != piloted[k]
                   and not (k in free and free[k](config[k]))]
        if differ:
            raise Stop(2, f"effective configuration of {arm} differs from the pilot: {', '.join(differ)}")

    def check_configs(self):
        """Before the first ingestion: the Mem0 arms on an empty store (free). N is checked at its first steps."""
        for arm in ("M0", "MN"):
            d = self.work / "configcheck" / arm
            shutil.rmtree(d, ignore_errors=True)
            d.mkdir(parents=True)
            cmd, env = self.command(arm, "config", d, d, 1.0)
            if self.execute(cmd, env, d / "config.log") or not (d / "config.json").exists():
                raise Stop(2, f"cannot read the effective configuration of {arm} (configcheck/{arm}/config.log)")
            self.check_config(arm, json.loads((d / "config.json").read_text())["config"])

    def preflight(self):
        """Free calls that fail on a rejected key, before any history is ingested."""
        if self.a.fake_arms:
            return
        try:
            self.count_tokens("ping")
            from openai import OpenAI
            OpenAI().models.retrieve(MN_MODEL)
        except Exception as e:
            raise Stop(4, f"provider check failed: {type(e).__name__}")

    def count_tokens(self, text: str) -> int:
        from google import genai
        client = genai.Client(api_key=os.environ["GEMINI_API_KEY"])
        return client.models.count_tokens(model="gemini-embedding-001", contents=text).total_tokens

    def chars_per_token(self, hid: int, docs: list) -> float:
        if hid in self.cpt:
            return self.cpt[hid]
        cpt = 4.0
        if not self.a.fake_arms:
            text = "\n".join(docs)
            for attempt in range(1 + common.RETRIES):
                try:
                    cpt = len(text) / self.count_tokens(text)
                    break
                except Exception as e:
                    if attempt == common.RETRIES:
                        raise Stop(4, f"countTokens failed: {type(e).__name__}")
                    time.sleep(10)
        self.cpt[hid] = cpt
        self.event("history", id=hid, chars_per_token=cpt)
        return cpt

    # -- one step of one unit ------------------------------------------------------------------------------------
    def command(self, arm, step, base: Path, d: Path, cpt: float) -> tuple:
        out, store, calls = d / f"{step}.json", d / "store", d / f"calls-{step}.jsonl"
        keys = ["GEMINI_API_KEY"] if arm == "N" else ["GEMINI_API_KEY", "OPENAI_API_KEY"]
        if step == "config":
            cmd = [sys.executable, HERE / "mem0_arm.py", step, "--arm", arm, "--store", store, "--out", out]
            return [str(x) for x in cmd], child_env(self.work, keys)
        plain = arm in ("N", "B")  # these take one string per turn
        data = base / ("queries.json" if step == "search" else "docs.json" if plain else "turns.json")
        flag = "--queries" if step == "search" else "--docs" if plain else "--turns"
        if arm == "B" and not self.a.fake_arms:  # no provider, no key, nothing to journal or meter
            cmd = [sys.executable, HERE / "bm25_arm.py", step, "--store", store, "--out", out, flag, data]
            return [str(x) for x in cmd], child_env(self.work, [])
        common_args = ["--store", store, "--out", out, "--calls", calls, flag, data]
        common_args += ["--budget", self.a.cap - self.spent()]
        if step == "ingest":
            common_args += ["--journal", d / "journal.jsonl"]
        if self.a.fake_arms:
            cmd = [sys.executable, self.a.fake_arms.resolve(), step, "--arm", arm, *common_args,
                   "--chars-per-token", cpt]
            keys = [k for k in keys if k in os.environ] + [k for k in os.environ if k.startswith("FAKE_")]
        elif arm == "N":
            cmd = ["node", HERE / "nox_arm.mjs", step, "--pkg", self.a.pkg.resolve(), *common_args]
            cmd += ["--usd-per-char", common.PRICE["gemini-embedding-001"] / cpt]
        else:
            cmd = [sys.executable, HERE / "mem0_arm.py", step, "--arm", arm, *common_args, "--chars-per-token", cpt]
        return [str(x) for x in cmd], child_env(self.work, keys)

    def execute(self, cmd, env, log: Path) -> int:
        """Run an adapter, keys scrubbed from its output. It inherits the lock: while it lives no other driver runs."""
        secrets = [env[k].encode() for k in ("GEMINI_API_KEY", "OPENAI_API_KEY") if env.get(k)]
        with open(log, "ab") as f:
            self.child = subprocess.Popen(cmd, env=env, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                                          pass_fds=(self.lock.fileno(),))
            for line in self.child.stdout:
                for s in secrets:
                    line = line.replace(s, b"<redacted>")
                f.write(line)
                f.flush()
            rc = self.child.wait()
        self.child = None
        return rc

    def discard(self, out: Path):
        """An output whose adapter was not seen to succeed is set aside, never read."""
        journal.marker(out).unlink(missing_ok=True)
        if out.exists():
            os.replace(out, out.with_name(f"{out.stem}.rejected-{time.time_ns()}"))

    def step(self, hid, arm, step, base, d, cpt):
        """The output of the step, run now or before. None: every attempt started failed or died."""
        out = d / f"{step}.json"
        turns = len(json.loads((base / "docs.json").read_text()))
        while not journal.confirmed(out):
            started = sum(r["event"] == "attempt_started" and (r["id"], r["arm"], r["step"]) == (hid, arm, step)
                          for r in journal.read(self.ledger))
            self.discard(out)
            if started > common.RETRIES:
                return None
            self.check_cap()
            cmd, env = self.command(arm, step, base, d, cpt)
            self.event("attempt_started", id=hid, arm=arm, step=step)
            try:
                rc = self.execute(cmd, env, d / f"{step}.log")
            finally:
                calls = d / f"calls-{step}.jsonl"
                if calls.exists():
                    self.price_file(calls)
            if rc == journal.BUDGET_EXIT:
                raise Stop(3, f"spend cap reached inside h{hid} {arm}: {self.spent():.4f} of {self.a.cap} USD")
            if rc < 0:
                raise Stop(5, f"adapter of h{hid} {arm} {step} killed by signal {-rc}")
            unusable = not rc and not usable(arm, step, out, turns)  # decoded and checked before it is confirmed
            if rc or unusable:
                self.event("attempt_failed", id=hid, arm=arm, step=step, rc=rc, unusable_output=unusable)
                self.log(f"attempt failed h{hid} {arm} {step} rc={rc}{' unusable output' if unusable else ''} "
                         f"(log in the unit directory)")
                self.discard(out)
            else:
                journal.write_atomic(journal.marker(out), sha_file(out))
        return json.loads(out.read_text())

    def unit(self, hid, arm, base, cpt) -> list:
        d = base / arm
        d.mkdir(exist_ok=True)
        ingest, search = self.step(hid, arm, "ingest", base, d, cpt), None
        if ingest is not None:
            self.check_step_config(arm, "ingest", ingest)
            if not ingestion_flags(arm, ingest):
                search = self.step(hid, arm, "search", base, d, cpt)
        if search is not None:
            self.check_step_config(arm, "search", search)
        return unit_flags(arm, ingest, search)

    def check_step_config(self, arm: str, step: str, output: dict):
        if self.a.fake_arms or arm == "B":
            return
        store = output.get("store", {})
        self.check_config(arm, output["config"], step,
                          no_vectors=store.get("chunks", 0) == store.get("chunks_without_vector", 0),
                          search_failed=step == "search" and bool(output["queries"][0]["error"]))

    # -- the job ---------------------------------------------------------------------------------------------------
    def prepare(self, hid, history) -> tuple:
        base = self.work / f"h{hid}"
        base.mkdir(exist_ok=True)
        turns = history["message_list"]
        docs = [common.document(t) for t in turns]
        journal.write_atomic(base / "turns.json", json.dumps(turns))
        journal.write_atomic(base / "docs.json", json.dumps(docs))
        journal.write_atomic(base / "queries.json",
                             json.dumps([{"qkey": "question", "query": history["QA"]["question"]}]))
        return base, self.chars_per_token(hid, docs)

    def run(self):
        a = self.a
        if not (math.isfinite(a.cap) and 0 < a.cap <= CAP_USD and math.isfinite(a.prior_usd) and a.prior_usd >= 0):
            raise Stop(2, f"need 0 < --cap <= {CAP_USD:g} and --prior-usd >= 0")
        manifest = json.loads(a.manifest.read_text())
        if a.fake_arms and manifest["source_sha256"] == common.SHORT_SHA:
            raise Stop(2, "--fake-arms is for synthetic data: it refuses the MemBench manifest")
        if not a.fake_arms and a.manifest.resolve() != HERE / "manifest.json":
            raise Stop(2, "a real run uses the committed manifest.json")
        if not a.fake_arms:
            self.check_projection()
        deposit = self.check_deposit()
        pins = self.pins()
        self.check_pins(pins, deposit)
        histories = gate_gold.load(a.data, manifest)
        gate = gate_gold.check(manifest, histories)
        if not gate["passed"]:
            raise Stop(2, "gold gate failed (gate_gold.py)")
        self.cpt = {r["id"]: r["chars_per_token"] for r in journal.read(self.ledger) if r["event"] == "history"}
        for path in sorted(self.work.glob("h*/*/calls-*.jsonl")):
            self.price_file(path)
        plan = arm_order(manifest, skip=gate["empty_gold"])
        done = {(r["id"], r["arm"]) for r in journal.read(self.ledger) if r["event"] == "unit_done"}
        self.total, self.done = sum(len(arms) for _, arms in plan), len(done)
        self.event("job_start", pins=pins, deposit=deposit, cap=a.cap, prior_usd=a.prior_usd, gate=gate)
        self.log(f"JOB_INICIO pid={os.getpid()} units={self.done}/{self.total} spent_usd={self.spent():.4f} "
                 f"cap={a.cap} questions_without_gold={len(gate['empty_gold'])}")
        self.check_cap()
        (self.work / "home").mkdir(exist_ok=True)
        if self.done < self.total:
            if not a.fake_arms:
                self.check_configs()
            self.preflight()
        in_a_row = 0
        for hid, arms in plan:
            if all((hid, arm) in done for arm in arms):
                continue
            base, cpt = self.prepare(hid, histories[hid][2])
            for position, arm in enumerate(arms):
                if (hid, arm) in done:
                    continue
                flags = self.unit(hid, arm, base, cpt)
                self.event("unit_done", id=hid, arm=arm, order=arms, position=position, flags=flags)
                self.done += 1
                self.log(f"unit h{hid} {arm} done flags={','.join(flags) or '-'} units={self.done}/{self.total} "
                         f"spent_usd={self.spent():.4f}")
                in_a_row = in_a_row + 1 if set(flags) - {"no_results"} else 0
                self.check_cap()  # also after the last unit: a run over the cap never ends as rc 0
                if in_a_row >= BREAKER:  # after the cap: a run over it ends as rc 3, never as resumable
                    raise Stop(4, f"{in_a_row} units failed in a row: check providers before rerunning")

    def main(self) -> int:
        self.work.mkdir(parents=True, exist_ok=True)
        self.lock = open(self.work / "driver.lock", "a")
        try:
            fcntl.flock(self.lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            # no JOB_FIM here: the line would be read as the end of the job that holds the lock
            print("REFUSED: another driver, or an adapter it left running, holds the lock", file=sys.stderr)
            return 2
        self.total = self.done = 0

        def interrupted(number, frame):
            for s in (signal.SIGTERM, signal.SIGINT, signal.SIGHUP):
                signal.signal(s, signal.SIG_IGN)
            raise Stop(5, f"signal {number}")

        for s in (signal.SIGTERM, signal.SIGINT, signal.SIGHUP):
            signal.signal(s, interrupted)
        rc, reason = 0, "complete"
        try:
            self.run()
        except Stop as e:
            rc, reason = e.rc, e.reason
        except BaseException as e:  # type and place only: a message could quote dataset text
            where = traceback.extract_tb(e.__traceback__)[-1]
            rc, reason = 1, f"{type(e).__name__} at {Path(where.filename).name}:{where.lineno}"
        finally:
            if self.child and self.child.poll() is None:
                self.child.terminate()
                try:
                    self.child.wait(timeout=30)
                except subprocess.TimeoutExpired:
                    self.child.kill()
        self.event("job_end", rc=rc, reason=reason)
        self.log(f"JOB_FIM rc={rc} reason=\"{reason}\" units={self.done}/{self.total} spent_usd={self.spent():.4f}")
        return rc


def parser():
    ap = argparse.ArgumentParser()
    ap.add_argument("--data", required=True, type=Path)
    ap.add_argument("--work", required=True, type=Path)
    ap.add_argument("--pkg", type=Path)
    ap.add_argument("--deposit", type=Path)
    ap.add_argument("--manifest", type=Path, default=HERE / "manifest.json")
    ap.add_argument("--cap", type=float, default=CAP_USD)
    ap.add_argument("--prior-usd", type=float, default=0.0, help="spend outside this work directory that counts; fixed at the first start")
    ap.add_argument("--fake-arms", type=Path, help="tests only: a fake adapter; refuses the MemBench manifest")
    return ap


if __name__ == "__main__":
    a = parser().parse_args()
    if not a.fake_arms and not a.pkg:
        sys.exit("--pkg is required")
    sys.exit(Run(a).main())
