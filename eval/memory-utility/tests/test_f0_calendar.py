"""Tests of the F0 calendar runner (`f0_calendar.py`; PROTOCOL v2.3 §3, §8, §9.2). Fixtures only.

The chain's interpreter, osascript and launchctl are fakes that log their argv; the fake interpreter emulates
each step (and the extractor's three output lines and manifest) from a JSON config beside it. Nothing here
reads a transcript, a host or the real data directory, and nothing loads a launchd job.
"""
from __future__ import annotations

import ast
import contextlib
import glob
import hashlib
import io
import json
import os
import plistlib
import re
import shutil
import sys
import tempfile
import unittest
from datetime import datetime, timezone

HERE = os.path.dirname(os.path.abspath(__file__))
PKG = os.path.dirname(HERE)
sys.path.insert(0, PKG)
import f0_calendar as fc  # noqa: E402

SENTINEL = "SENTINEL-calendar-7f3a"

FAKE_PY = r'''#!{exe}
import hashlib, json, os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
CFG = os.path.join(HERE, "fake.json")
cfg = json.load(open(CFG))
argv = sys.argv[1:]
if argv[:2] == ["-I", "-c"]:
    print(cfg.get("version", "3.14.6"))
    sys.exit(0)
rest = argv[2:]
if rest[:2] == ["-m", "unittest"]:
    stage = "lock_test"
elif rest[:2] == ["stage0_checks.py", "status"]:
    stage = "stage0_status"
elif rest[:1] == ["trace_preflight.py"]:
    stage = "trace_preflight"
elif rest[:2] == ["f0_extract.py", "extract"]:
    stage = "extract"
elif rest[:2] == ["stage0_checks.py", "backup"]:
    stage = "backup"
else:
    stage = "unknown"
with open(os.path.join(HERE, "calls.jsonl"), "a") as fh:
    fh.write(json.dumps({"stage": stage, "argv": argv, "cwd": os.getcwd(), "path": os.environ.get("PATH"),
                         "env": sorted(os.environ)}) + "\n")
fails = cfg.get("fail", {})
if fails.get(stage, 0) > 0:
    fails[stage] -= 1
    with open(CFG, "w") as fh:
        json.dump(cfg, fh)
    print(cfg.get("sentinel", ""))
    print(cfg.get("sentinel", ""), file=sys.stderr)
    sys.exit(cfg.get("exit", 1))
if stage == "extract":
    period = rest[rest.index("--period") + 1]
    d = rest[rest.index("--data-dir") + 1]
    recs = cfg.get("records", {}).get(period, [])
    run_utc = cfg["run_utc"]
    stamp = run_utc.replace("-", "").replace(":", "")
    body = "".join(json.dumps(r, sort_keys=True, separators=(",", ":")) + "\n" for r in recs).encode()
    base = "f0-%s-%s" % (period, stamp)
    with open(os.path.join(d, base + ".jsonl"), "wb") as fh:
        fh.write(body)
    sha = hashlib.sha256(body).hexdigest()
    man = {"manifest_version": "f0-manifest.v2", "release": cfg.get("release", "F4-v4"), "period": period,
           "run_utc": run_utc, "records_written": len(recs), "records_sha256": sha}
    with open(os.path.join(d, base + ".manifest.json"), "w") as fh:
        json.dump(man, fh)
    sys.stdout.write(cfg.get("extract_stdout") or "records written: %d\nsha256: %s\ncopy: verified\n" % (len(recs), sha))
    sys.stdout.write("")
sys.exit(0)
'''

FAKE_LOGGER = r'''#!{exe}
import json, os, sys
with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "{name}.jsonl"), "a") as fh:
    fh.write(json.dumps(sys.argv[1:]) + "\n")
sys.exit(0)
'''


def rec(sid_n: int, start: str, stratum="owner", exposure="verified", complete=True, pop=True, deltas=1,
        kind="session") -> dict:
    return {"session_id": sid(sid_n), "start_utc": start, "stratum": stratum,
            "exposure_horizon": exposure, "horizon_complete": complete, "pop_2026_11_08": pop,
            "instruction_deltas": deltas, "record_kind": kind}


def sid(n: int) -> str:
    return "%08x-0000-4000-8000-000000000000" % n


LIVE_AT = "2026-12-13T23:59:54Z"  # the limit arm's go-live (§6, declared departures in §12); inside the window
PRE_ARM = "2026-12-13T20:00:00Z"  # a window start before it
POST_ARM = "2026-12-20T10:00:00Z"


def l5_spawns(recs) -> list:
    """Every record's session spawned in arm L5 (the shim's `spawn` event writes no limit)."""
    return [(r["session_id"], "L5", "spawn", None) for r in recs]


class Env:
    """A temporary data directory, copy directory, frozen fake package and fake tools."""

    def __init__(self):
        self.root = tempfile.mkdtemp(prefix="f0cal-")
        self.d = os.path.join(self.root, "data")
        self.c = os.path.join(self.root, "copy")
        self.pkg = os.path.join(self.root, "pkg")
        self.bin = os.path.join(self.root, "bin")
        self.plists = os.path.join(self.root, "LaunchAgents")
        self.arm_seq = 0
        for p in (self.d, self.pkg, self.bin, self.plists, os.path.join(self.pkg, "tests")):
            os.makedirs(p)
        # real: the rules, and census.py with its imports (the decision reads §6's arm through it)
        for name in ("f0_rules.json", "census.py", "f0_extract.py", "stage0_pilot.py", "stage0_pilot_export.py"):
            shutil.copy(os.path.join(PKG, name), self.pkg)
        for name in ("stage0_checks.py", "trace_preflight.py", os.path.join("tests", "t.py")):
            with open(os.path.join(self.pkg, name), "w") as fh:
                fh.write("# fake\n")
        self.python = self._script("python", FAKE_PY.replace("{exe}", sys.executable))
        self.osascript = self._script("osascript", FAKE_LOGGER.replace("{exe}", sys.executable).replace("{name}", "osascript"))
        self.launchctl = self._script("launchctl", FAKE_LOGGER.replace("{exe}", sys.executable).replace("{name}", "launchctl"))
        self.cfg({})
        self.freeze()

    def _script(self, name, text):
        path = os.path.join(self.bin, name)
        with open(path, "w") as fh:
            fh.write(text)
        os.chmod(path, 0o755)
        return path

    def cfg(self, value: dict):
        value.setdefault("sentinel", SENTINEL)
        with open(os.path.join(self.bin, "fake.json"), "w") as fh:
            json.dump(value, fh)

    def freeze(self):
        os.makedirs(os.path.join(self.d, "calendar"), exist_ok=True)
        with open(os.path.join(self.d, "calendar", "pkg-manifest.json"), "w") as fh:
            json.dump({"schema": "f0-calendar-pkg.v1", "files": fc.package_files(self.pkg)}, fh)

    def tick(self, now: str, run_utc: str = "", **cfg):
        if run_utc or cfg:
            base = self.read_cfg()
            base.update(cfg)
            if run_utc:
                base["run_utc"] = run_utc
            self.cfg(base)
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            code = fc.main(["tick", "--data-dir", self.d, "--copy-to", self.c, "--python", self.python,
                            "--host", "testhost", "--tick-now", now, "--pkg-dir", self.pkg,
                            "--osascript", self.osascript, "--launchctl", self.launchctl, "--plist-dir", self.plists])
        return code, out.getvalue()

    def read_cfg(self):
        with open(os.path.join(self.bin, "fake.json")) as fh:
            return json.load(fh)

    def calls(self):
        path = os.path.join(self.bin, "calls.jsonl")
        if not os.path.exists(path):
            return []
        with open(path) as fh:
            return [json.loads(x) for x in fh]

    def logged(self, name):
        path = os.path.join(self.bin, name + ".jsonl")
        if not os.path.exists(path):
            return []
        with open(path) as fh:
            return [json.loads(x) for x in fh]

    def runs(self, pattern="*"):
        return sorted(glob.glob(os.path.join(self.d, "runs", pattern)))

    def receipts(self):
        out = []
        for p in self.runs("receipt-*.json"):
            with open(p) as fh:
                out.append(json.load(fh))
        return out

    def mark(self, kind, key):
        os.makedirs(os.path.join(self.d, "runs"), exist_ok=True)
        body = {"schema": "f0-calendar-done.v1", "key": key, "records_written": 0,
                "records_file": None}
        with open(os.path.join(self.d, "runs", f"{kind}-{key}.json"), "w") as fh:
            json.dump(body, fh)

    def arm_log(self, events, live_at=LIVE_AT):
        """The shim's arm log as the shim writes it (§6; the format `census.read_arm_log` reads): a 0700
        directory D/shim-arm, one 0600 file per (session, arm, event, limit), and the deploy receipt."""
        d = os.path.join(self.d, "shim-arm")
        os.makedirs(d, exist_ok=True)
        os.chmod(d, 0o700)
        for sid, arm, event, limit in events:  # a sequence across calls, so no call overwrites another's file
            self.arm_seq += 1
            seq = self.arm_seq
            t = "2026-12-20T%02d:%02d:%02dZ" % (seq // 3600 % 24, seq // 60 % 60, seq % 60)
            p = os.path.join(d, "%s-4242-%06d.json" % (t.replace("-", "").replace(":", ""), seq))
            with open(p, "w", encoding="ascii") as fh:
                fh.write(json.dumps({"t": t, "session": sid, "arm": arm, "event": event, "limit": limit},
                                    separators=(",", ":")) + "\n")
            os.chmod(p, 0o600)
        if live_at is not None:
            with open(os.path.join(self.d, "limit-arm-deploy.json"), "w") as fh:
                json.dump({"live_at": live_at, "pr": 221, "switch": "fixture"}, fh)
            os.chmod(os.path.join(self.d, "limit-arm-deploy.json"), 0o600)
        return d

    def all_text(self):
        """Every byte written under the data and copy directories, for sentinel scans."""
        chunks = []
        for top in (self.d, self.c):
            for r, _ds, fs in os.walk(top):
                for f in fs:
                    with open(os.path.join(r, f), "rb") as fh:
                        chunks.append(fh.read())
        return b"\n".join(chunks)

    def close(self):
        shutil.rmtree(self.root, ignore_errors=True)


class Base(unittest.TestCase):
    def setUp(self):
        self.env = Env()

    def tearDown(self):
        self.env.close()

    def stages(self):
        return [c["stage"] for c in self.env.calls()]


CHAIN = ["lock_test", "stage0_status", "trace_preflight", "extract", "backup"]


class CalendarTableTests(unittest.TestCase):
    def test_calendar_is_section_3(self):
        self.assertEqual([(d, p) for d, p, _ in fc.CALENDAR], [
            ("2026-12-20", "comparator"), ("2026-12-20", "transition"), ("2026-12-20", "window"),
            ("2026-12-27", "window"), ("2027-01-03", "window"), ("2027-01-04", "window"),
            ("2027-01-10", "extension"), ("2027-01-17", "extension"), ("2027-01-18", "extension")])
        with open(os.path.join(PKG, "PROTOCOL.md"), encoding="utf-8") as fh:
            text = " ".join(fh.read().split())
        for phrase in ("comparator 2026-12-13 (F4-v1, §9.2) and 2026-12-20", "transition 2026-12-20",
                       "window 2026-12-20, 12-27, 2027-01-03, and 2027-01-04 at or after 14:34 UTC",
                       "extension, if used, 2027-01-10, 01-17, and 2027-01-18 at or after 14:34 UTC",
                       "≥ 40 window owner sessions with horizon exposure verified; ≥ 20 verified in the 2026-11-08 population",
                       "2026-12-14, conformity correction (§12): the ≥ 20 count only sessions in arm L5 or started "
                       "before the arm went live, as §4 reads the 2026-11-08 rule"):
            self.assertIn(phrase, text)

    def test_closing_runs_start_after_the_last_horizon(self):
        from datetime import timedelta
        periods = fc.read_periods(PKG)
        for day, period in (("2027-01-04", "window"), ("2027-01-18", "extension")):
            self.assertGreaterEqual(fc.due_at(day), periods[period][1] + timedelta(hours=24))  # §3, 24 h horizon
        self.assertEqual(fc.parse_utc(fc.CLOSING_WINDOW_RUN), periods["window"][1] + timedelta(hours=24))
        for day, _p, _n in fc.CALENDAR:  # every run is due within its own UTC day
            self.assertEqual(fc.due_at(day).date().isoformat(), day)

    def test_release_is_the_one_registered_last(self):
        import stage0_pilot
        self.assertEqual(stage0_pilot.registered_release()[0], fc.RELEASE)

    def test_interpreter_pin(self):
        self.assertEqual(fc.EXPECTED_PYTHON, (3, 14))
        self.assertIn("python@3.14", fc.DEFAULT_PYTHON)

    def test_runner_parses_as_python_3_9(self):
        with open(os.path.join(PKG, "f0_calendar.py"), encoding="utf-8") as fh:
            ast.parse(fh.read(), feature_version=(3, 9))

    def test_no_private_value_in_the_source(self):
        with open(os.path.join(PKG, "f0_calendar.py"), encoding="utf-8") as fh:
            src = fh.read()
        for bad in ("/Users/", "kvm", "srv1", "@nuvini", "@generantis"):
            self.assertNotIn(bad, src)
        self.assertIsNone(re.search(r"\b\d{1,3}\.\d{1,3}\.\d{1,3}\.\d{1,3}\b", src))


class DryRunTests(Base):
    def dry(self, now, *extra):
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            code = fc.main(["dry-run", "--now", now, "--data-dir", self.env.d, "--copy-to", self.env.c,
                            "--python", self.env.python, "--pkg-dir", self.env.pkg] + list(extra))
        self.assertEqual(code, 0)
        return out.getvalue()

    def test_each_calendar_date_lists_only_its_entries_and_runs_nothing(self):
        before = sorted(os.listdir(self.env.d))
        for day in sorted({d for d, _p, _n in fc.CALENDAR}):
            out = self.dry(f"{day}T15:05:00Z", "--assume", "on-time", "--assume-decision", "extend")
            want = [p for d, p, _ in fc.CALENDAR if d == day]
            got = re.findall(r"would run for (\w+) \(entries: ([^)]*)\)", out)
            self.assertEqual([g[0] for g in got], want, day)
            for period, entries in got:
                self.assertEqual(entries, f"{day}-{period}")
            self.assertEqual(out.count("trace_preflight.py"), len(want))
            self.assertIn("$NOX_PREFLIGHT_HOST", out)
            if day == "2027-01-04":
                self.assertIn("§3 extension decision, once", out)
                self.assertIn("the latter on L5 or pre-arm sessions only", out)
        self.assertEqual(self.env.calls(), [])
        self.assertEqual(self.env.logged("osascript"), [])
        self.assertEqual(sorted(os.listdir(self.env.d)), before)

    def test_before_15_utc_nothing(self):
        out = self.dry("2026-12-20T14:59:59Z", "--assume", "on-time")
        self.assertIn("would run: nothing", out)

    def test_extension_waits_for_the_decision_or_is_not_applicable(self):
        out = self.dry("2027-01-10T15:05:00Z", "--assume", "on-time")
        self.assertIn("2027-01-10 extension   waits for the extension decision", out)
        self.assertIn("would run: nothing", out)
        out = self.dry("2027-01-10T15:05:00Z", "--assume", "on-time", "--assume-decision", "no_extension")
        self.assertIn("would be marked not applicable", out)
        self.assertNotIn("would run for extension", out)

    def test_dry_run_reads_the_markers(self):
        for p in ("comparator", "transition", "window"):
            self.env.mark("done", f"2026-12-20-{p}")
        out = self.dry("2026-12-27T15:05:00Z")
        self.assertEqual(re.findall(r"would run for (\w+)", out), ["window"])


class TickTests(Base):
    def test_chain_in_order_once_per_period_and_idempotent(self):
        self.env.cfg({"run_utc": "2026-12-20T15:05:10Z", "records": {
            "window": [rec(1, "2026-12-14T10:00:00Z")]}})
        code, out = self.env.tick("2026-12-20T15:05:00Z")
        self.assertEqual(code, 0, out)
        self.assertEqual(self.stages(), CHAIN * 3)
        periods = [c["argv"][c["argv"].index("--period") + 1] for c in self.env.calls() if c["stage"] == "extract"]
        self.assertEqual(periods, ["comparator", "transition", "window"])
        for c in self.env.calls():
            self.assertEqual(c["path"], fc.SAFE_PATH)
            self.assertEqual(os.path.realpath(c["cwd"]), os.path.realpath(self.env.pkg))
            self.assertEqual(c["argv"][:2], ["-I", "-B"])
            self.assertNotIn("CLAUDECODE", c["env"])
        pre = [c for c in self.env.calls() if c["stage"] == "trace_preflight"][0]
        self.assertEqual(pre["argv"][-2:], ["--host", "testhost"])
        self.assertEqual(len(self.env.runs("done-*.json")), 3)
        [r] = self.env.receipts()
        self.assertEqual([e["result"] for e in r["entries"]], ["pass"] * 3)
        self.assertEqual([e["records_written"] for e in r["entries"]], [0, 0, 1])
        self.assertFalse(any(e["late"] for e in r["entries"]))
        for p in self.env.runs("*.json"):
            name = os.path.basename(p)
            if name == "last-tick.json":
                continue
            with open(p, "rb") as a, open(os.path.join(self.env.c, "runs", name), "rb") as b:
                self.assertEqual(hashlib.sha256(a.read()).hexdigest(), hashlib.sha256(b.read()).hexdigest())
            self.assertEqual(os.stat(p).st_mode & 0o777, 0o600)
        self.assertEqual(os.stat(os.path.join(self.env.d, "runs")).st_mode & 0o777, 0o700)
        n = len(self.env.calls())
        code, out = self.env.tick("2026-12-20T16:05:00Z")
        self.assertEqual(code, 0)
        self.assertIn("nothing due", out)
        self.assertEqual(len(self.env.calls()), n)
        self.assertEqual(len(self.env.receipts()), 1)

    def test_before_the_due_hour_nothing_runs(self):
        code, out = self.env.tick("2026-12-20T14:05:00Z", run_utc="2026-12-20T14:05:10Z")
        self.assertEqual(code, 0)
        self.assertIn("nothing due", out)
        self.assertEqual(self.stages(), [])
        self.assertEqual(self.env.receipts(), [])

    def test_a_missed_day_runs_late_and_is_notified(self):
        code, out = self.env.tick("2026-12-21T09:05:00Z", run_utc="2026-12-21T09:05:10Z")
        self.assertEqual(code, 0, out)
        [r] = self.env.receipts()
        self.assertTrue(all(e["late"] and e["result"] == "pass" for e in r["entries"]))
        notes = [a[1] for a in self.env.logged("osascript")]
        self.assertTrue(any("2026-12-20 feita com atraso em 2026-12-21" in n for n in notes), notes)

    def test_two_missed_window_entries_share_one_extraction(self):
        for p in ("comparator", "transition", "window"):
            self.env.mark("done", f"2026-12-20-{p}")
        code, out = self.env.tick("2027-01-03T15:05:00Z", run_utc="2027-01-03T15:05:10Z")
        self.assertEqual(code, 0, out)
        self.assertEqual(self.stages(), CHAIN)
        [r] = self.env.receipts()
        self.assertEqual([(e["key"], e["late"], e["result"]) for e in r["entries"]],
                         [("2026-12-27-window", True, "pass"), ("2027-01-03-window", False, "pass")])
        with open(self.env.runs("done-2026-12-27-window.json")[0]) as fh:
            self.assertEqual(json.load(fh)["shared_by"], 2)

    def test_failure_writes_a_receipt_notifies_once_and_retries(self):
        self.env.cfg({"run_utc": "2026-12-20T15:05:10Z", "fail": {"trace_preflight": 6}, "exit": 1})
        code, out = self.env.tick("2026-12-20T15:05:00Z")
        self.assertEqual(code, 1)
        [r] = self.env.receipts()
        self.assertEqual({(e["result"], e["stage"], e["exit_code"]) for e in r["entries"]},
                         {("fail", "trace_preflight", 1)})
        self.assertEqual(self.env.runs("done-*.json"), [])
        self.assertEqual(self.env.runs("extracted-*.json"), [])
        notes = [a[1] for a in self.env.logged("osascript")]
        self.assertEqual(len(notes), 3)  # one per period
        self.assertTrue(all("falhou em trace_preflight" in n for n in notes))
        self.assertNotIn(SENTINEL, out)
        self.assertNotIn(SENTINEL.encode(), self.env.all_text())
        code, out = self.env.tick("2026-12-20T16:05:00Z", run_utc="2026-12-20T16:05:10Z")
        self.assertEqual(code, 1)  # still failing: a second receipt, no second notification
        self.assertEqual(len(self.env.receipts()), 2)
        self.assertEqual(len(self.env.logged("osascript")), 3)
        code, out = self.env.tick("2026-12-20T17:05:00Z", run_utc="2026-12-20T17:05:10Z")
        self.assertEqual(code, 0, out)
        self.assertEqual(len(self.env.runs("done-*.json")), 3)
        self.assertEqual(self.stages().count("extract"), 3)

    def test_a_failed_backup_does_not_extract_again(self):
        for p in ("comparator", "transition"):
            self.env.mark("done", f"2026-12-20-{p}")
        self.env.cfg({"run_utc": "2026-12-20T15:05:10Z", "fail": {"backup": 1}})
        code, _ = self.env.tick("2026-12-20T15:05:00Z")
        self.assertEqual(code, 1)
        self.assertEqual(len(self.env.runs("extracted-2026-12-20-window.json")), 1)
        self.assertEqual(self.env.runs("done-2026-12-20-window.json"), [])
        code, out = self.env.tick("2026-12-20T16:05:00Z")
        self.assertEqual(code, 0, out)
        self.assertEqual(self.stages(), CHAIN + ["backup"])
        self.assertEqual(len(self.env.runs("done-2026-12-20-window.json")), 1)

    def test_unexpected_extract_output_fails_closed(self):
        for p in ("comparator", "transition"):
            self.env.mark("done", f"2026-12-20-{p}")
        self.env.cfg({"run_utc": "2026-12-20T15:05:10Z", "extract_stdout": "records written: 3\n" + SENTINEL + "\n"})
        code, out = self.env.tick("2026-12-20T15:05:00Z")
        self.assertEqual(code, 1)
        [r] = self.env.receipts()
        self.assertEqual(r["entries"][0]["stage"], "extract_output")
        self.assertNotIn(SENTINEL, out)
        self.assertNotIn(SENTINEL.encode(), self.env.all_text())

    def test_an_earlier_identical_run_is_not_taken_for_this_one(self):
        for p in ("comparator", "transition"):
            self.env.mark("done", f"2026-12-20-{p}")
        # an earlier window run whose records are byte-identical to the coming one (same sha256)
        self.env.cfg({"run_utc": "2026-12-19T10:00:00Z"})
        with contextlib.redirect_stdout(io.StringIO()):
            os.system(f"{self.env.python} -I -B f0_extract.py extract --period window --data-dir {self.env.d} "
                      f"--copy-to {self.env.c} > /dev/null")
        os.unlink(os.path.join(self.env.bin, "calls.jsonl"))
        code, out = self.env.tick("2026-12-20T15:05:00Z", run_utc="2026-12-20T15:05:10Z")
        self.assertEqual(code, 0, out)
        with open(self.env.runs("done-2026-12-20-window.json")[0]) as fh:
            self.assertEqual(json.load(fh)["records_file"], "f0-window-20261220T150510Z.jsonl")

    def test_wrong_interpreter_runs_nothing(self):
        self.env.cfg({"run_utc": "2026-12-20T15:05:10Z", "version": "3.9.6"})
        code, out = self.env.tick("2026-12-20T15:05:00Z")
        self.assertEqual(code, 1)
        self.assertEqual(self.stages(), [])
        [r] = self.env.receipts()
        self.assertEqual(r["health"], "interpreter")
        self.assertEqual(r["python_version"], "3.9.6")
        self.assertEqual({e["stage"] for e in r["entries"]}, {"interpreter"})

    def test_a_changed_package_file_runs_nothing(self):
        with open(os.path.join(self.env.pkg, "f0_extract.py"), "a") as fh:
            fh.write("# changed\n")
        code, _ = self.env.tick("2026-12-20T15:05:00Z", run_utc="2026-12-20T15:05:10Z")
        self.assertEqual(code, 1)
        self.assertEqual(self.stages(), [])
        self.assertEqual(self.env.receipts()[0]["health"], "package")

    def test_a_health_failure_with_nothing_due_is_notified_once_a_day(self):
        self.env.cfg({"version": "3.15.0"})
        code, out = self.env.tick("2026-12-15T10:05:00Z")
        self.assertEqual(code, 1)
        self.env.tick("2026-12-15T11:05:00Z")
        self.assertEqual(len(self.env.logged("osascript")), 1)
        self.assertEqual(self.env.receipts(), [])

    def test_a_held_lock_skips_the_tick(self):
        import fcntl
        os.makedirs(os.path.join(self.env.d, "runs"))
        with open(os.path.join(self.env.d, "runs", ".lock"), "a") as fh:
            fcntl.flock(fh.fileno(), fcntl.LOCK_EX)
            code, out = self.env.tick("2026-12-20T15:05:00Z", run_utc="2026-12-20T15:05:10Z")
        self.assertEqual(code, 0)
        self.assertIn("another tick holds the lock", out)
        self.assertEqual(self.stages(), [])

    def test_post_checks_flag_a_week_without_deltas_and_t2_lost(self):
        for p in ("comparator", "transition"):
            self.env.mark("done", f"2026-12-20-{p}")
        recs = [rec(1, "2026-12-14T10:00:00Z", deltas=0), rec(2, "2026-12-15T10:00:00Z", deltas=0),
                rec(3, "2026-12-16T10:00:00Z", stratum="worker", exposure="absent", deltas=0),
                rec(4, "2026-12-16T11:00:00Z", stratum="excluded", exposure="time_varying", deltas=0)]
        code, out = self.env.tick("2026-12-20T15:05:00Z", run_utc="2026-12-20T15:05:10Z", records={"window": recs})
        self.assertEqual(code, 0, out)
        [r] = self.env.receipts()
        e = r["entries"][0]
        self.assertEqual((e["week_sessions"], e["week_sessions_with_deltas"], e["delta_flag"], e["t2_lost_seen"]),
                         (4, 0, True, True))
        notes = " ".join(a[1] for a in self.env.logged("osascript"))
        self.assertIn("delta de instruções (§8)", notes)
        self.assertIn("T2 ausente ou variável (§3)", notes)

    def test_post_checks_quiet_when_deltas_and_no_absent_eligible_session(self):
        for p in ("comparator", "transition"):
            self.env.mark("done", f"2026-12-20-{p}")
        recs = [rec(1, "2026-12-14T10:00:00Z"), rec(2, "2026-12-01T10:00:00Z", deltas=0),
                rec(3, "2026-12-16T11:00:00Z", stratum="excluded", exposure="absent", deltas=0)]
        self.env.tick("2026-12-20T15:05:00Z", run_utc="2026-12-20T15:05:10Z", records={"window": recs})
        e = self.env.receipts()[0]["entries"][0]
        self.assertEqual((e["week_sessions"], e["week_sessions_with_deltas"], e["delta_flag"], e["t2_lost_seen"]),
                         (2, 1, False, False))
        self.assertEqual(self.env.logged("osascript"), [])

    def test_post_checks_ignore_comparator_and_transition(self):
        recs = [rec(1, "2026-12-01T10:00:00Z", exposure="absent", deltas=0)]
        self.env.tick("2026-12-20T15:05:00Z", run_utc="2026-12-20T15:05:10Z",
                      records={"comparator": recs, "window": [rec(2, "2026-12-14T10:00:00Z")]})
        e = self.env.receipts()[0]["entries"]
        self.assertIsNone(e[0]["t2_lost_seen"])
        self.assertFalse(e[2]["t2_lost_seen"])

    def test_receipts_are_closed(self):
        self.env.tick("2026-12-20T15:05:00Z", run_utc="2026-12-20T15:05:10Z")
        for p in self.env.runs("*.json"):
            with open(p) as fh:
                fc.closed(json.load(fh))
        with self.assertRaises(ValueError):
            fc.closed({"entries": [{"stage": "a free text with spaces"}]})
        with self.assertRaises(ValueError):
            fc.closed({"note": "/home/someone/file"})

    def test_notification_text_is_a_fixed_alphabet(self):
        self.assertTrue(fc.message_ok("F0 window de 2026-12-20: falhou em trace_preflight. Avise a sessão principal."))
        self.assertFalse(fc.message_ok('x" & do shell script "y'))
        self.assertFalse(fc.message_ok("a\\b"))
        r = fc.Runner(self.env.d, self.env.c, self.env.python, "testhost",
                      datetime(2026, 12, 20, 15, 5, tzinfo=timezone.utc), self.env.pkg, osascript=self.env.osascript)
        with self.assertRaises(ValueError):
            r.notify("fail", "all", "none", 'x" & do shell script "y')
        self.assertEqual(self.env.logged("osascript"), [])
        r.notify("fail", "all", "none", "Calendário F0: teste.")
        self.assertEqual(len(self.env.logged("osascript")), 1)


class DecisionTests(Base):
    def setUp(self):
        super().setUp()
        for d, p, _ in fc.CALENDAR:
            if d < "2027-01-04":
                self.env.mark("done", f"{d}-{p}")
        self.env.arm_log([])

    def window_records(self, owner_verified, pop_verified):
        """Every session in arm L5 (the shim log is written here), so the 2026-11-08 count is the old one."""
        recs, n = [], 0
        for _ in range(owner_verified):
            n += 1
            recs.append(rec(n, "2026-12-20T10:00:00Z", pop=n <= pop_verified))
        for _ in range(max(0, pop_verified - owner_verified)):
            n += 1
            recs.append(rec(n, "2026-12-20T10:00:00Z", stratum="worker"))
        recs.append(rec(900, "2026-12-21T10:00:00Z", exposure="absent", pop=True))
        recs.append(rec(901, "2027-01-03T10:00:00Z", complete=False))
        self.env.arm_log(l5_spawns(recs))
        return recs

    def decide_on(self, recs):
        code, out = self.env.tick("2027-01-04T15:05:00Z", run_utc="2027-01-04T15:05:10Z", records={"window": recs})
        found = self.env.runs("extension-decision.json")
        if not found:
            return code, out, None
        with open(found[0]) as fh:
            return code, out, json.load(fh)

    def mixed_arms(self, l5, pre_arm, l10):
        """40 owner sessions outside the 2026-11-08 population (L5), so only that count decides; then
        worker sessions of the population, verified: `l5` in arm L5, `pre_arm` started before the go-live
        (no log line, the shim's rule) and one that logged `pre_live` on a reconnect, `l10` in arm L10 (one
        with a default call injected at 10), and one each contaminated (L5 and L10), refused_trace, no_log,
        plus an L10 session in the population with exposure absent (never counted)."""
        recs, events, n = [], [], 0
        for _ in range(40):
            n += 1
            recs.append(rec(n, POST_ARM, pop=False))
            events.append((sid(n), "L5", "spawn", None))
        for _ in range(l5):
            n += 1
            recs.append(rec(n, POST_ARM, stratum="worker"))
            events.append((sid(n), "L5", "spawn", None))
            events.append((sid(n), "L5", "default_l5", None))
        for i in range(pre_arm):
            n += 1
            recs.append(rec(n, PRE_ARM, stratum="worker"))
            if i == 0:
                events.append((sid(n), "none", "pre_live", None))
        for i in range(l10):
            n += 1
            recs.append(rec(n, POST_ARM, stratum="worker"))
            events.append((sid(n), "L10", "spawn", None))
            if i == 0:
                events.append((sid(n), "L10", "default_injected", 10))
        n += 1
        recs.append(rec(n, POST_ARM, stratum="worker"))  # contaminated
        events += [(sid(n), "L5", "spawn", None), (sid(n), "L10", "default_injected", 10)]
        n += 1
        recs.append(rec(n, POST_ARM, stratum="worker"))  # refused_trace
        events.append((sid(n), "none", "refused_trace", None))
        n += 1
        recs.append(rec(n, POST_ARM, stratum="worker"))  # no_log: started after the go-live, no line
        n += 1
        recs.append(rec(n, POST_ARM, stratum="worker", exposure="absent"))
        events.append((sid(n), "L10", "spawn", None))
        self.env.arm_log(events)
        return recs

    def test_the_2026_11_08_count_is_l5_or_pre_arm_only(self):
        # 22 verified sessions of the population, all arms: the literal §3 count would say no_extension; on L5
        # or pre-arm sessions (§4) they are 8 + 6 = 14, so the minimum is unmet (conformity correction, §12)
        code, out, dec = self.decide_on(self.mixed_arms(l5=8, pre_arm=6, l10=5))
        self.assertEqual(code, 0, out)
        self.assertEqual(dec["schema"], "f0-calendar-extension-decision.v2")
        self.assertEqual(dec["rule"], fc.DECISION_RULE)
        self.assertEqual(dec["owner_verified"], 40)
        self.assertEqual(dec["pop_2026_11_08_verified_by_arm"],
                         {"l5": 8, "pre_live": 6, "l10": 5, "contaminated": 1, "refused_trace": 1, "no_log": 1})
        self.assertEqual(sum(dec["pop_2026_11_08_verified_by_arm"].values()), 22)
        self.assertEqual((dec["pop_2026_11_08_verified"], dec["decision"]), (14, "extend"))
        self.assertEqual(self.env.runs("not-applicable-*.json"), [])
        fc.closed(dec)

    def test_l5_and_pre_arm_reaching_20_is_met_whatever_l10_holds(self):
        code, out, dec = self.decide_on(self.mixed_arms(l5=14, pre_arm=6, l10=9))
        self.assertEqual(code, 0, out)
        self.assertEqual(dec["pop_2026_11_08_verified_by_arm"]["l10"], 9)
        self.assertEqual((dec["pop_2026_11_08_verified"], dec["decision"]), (20, "no_extension"))

    def test_l10_sessions_never_make_up_the_20(self):
        code, out, dec = self.decide_on(self.mixed_arms(l5=13, pre_arm=6, l10=30))
        self.assertEqual(code, 0, out)
        self.assertEqual((dec["pop_2026_11_08_verified"], dec["decision"]), (19, "extend"))

    def test_pre_arm_needs_the_go_live_instant(self):
        # the same sessions with the go-live moved before their start: without a log line they are no_log
        recs = self.mixed_arms(l5=0, pre_arm=20, l10=0)
        self.env.arm_log([], live_at="2026-12-13T19:00:00Z")
        code, out, dec = self.decide_on(recs)
        self.assertEqual(dec["pop_2026_11_08_verified_by_arm"]["pre_live"], 1)  # the one that logged pre_live
        self.assertEqual(dec["pop_2026_11_08_verified_by_arm"]["no_log"], 20)
        self.assertEqual(dec["decision"], "extend")

    def test_the_decision_fails_closed_without_a_readable_arm_log_or_receipt(self):
        recs = self.window_records(40, 20)
        log = os.path.join(self.env.d, "shim-arm")
        receipt = os.path.join(self.env.d, "limit-arm-deploy.json")
        stray = os.path.join(log, "notes.txt")

        def breaks(kind):
            if kind == "no_log_dir":
                shutil.move(log, log + ".away")
            elif kind == "open_dir":
                os.chmod(log, 0o755)
            elif kind == "stray_file":
                with open(stray, "w") as fh:
                    fh.write("x\n")
                os.chmod(stray, 0o600)
            elif kind == "no_receipt":
                shutil.move(receipt, receipt + ".away")

        def repairs(kind):
            if kind == "no_log_dir":
                shutil.move(log + ".away", log)
            elif kind == "open_dir":
                os.chmod(log, 0o700)
            elif kind == "stray_file":
                os.unlink(stray)
            elif kind == "no_receipt":
                shutil.move(receipt + ".away", receipt)

        for i, kind in enumerate(("no_log_dir", "open_dir", "stray_file", "no_receipt")):
            breaks(kind)
            when = "2027-01-04T%02d:05:00Z" % (15 + i)
            code, out = self.env.tick(when, run_utc="2027-01-04T15:05:10Z", records={"window": recs})
            self.assertEqual(code, 1, kind)
            self.assertEqual(self.env.runs("extension-decision.json"), [], kind)
            self.assertIsNone(self.env.receipts()[-1]["decision"], kind)
            repairs(kind)
        notes = " ".join(a[1] for a in self.env.logged("osascript"))
        self.assertIn("a decisão de extensão (§3) falhou", notes)
        code, out = self.env.tick("2027-01-04T19:05:00Z")
        self.assertEqual(code, 0, out)
        with open(self.env.runs("extension-decision.json")[0]) as fh:
            self.assertEqual(json.load(fh)["decision"], "no_extension")
        self.assertEqual(self.stages(), CHAIN)  # one extraction; the decision retried without extracting again

    def test_every_arm_class_of_the_census_is_mapped(self):
        import census
        with open(os.path.join(PKG, "census.py"), encoding="utf-8") as fh:
            src = fh.read()
        body = src[src.index("def arm_of("):src.index("# The shim's arm log")]
        returned = set(re.findall(r'return "([a-z_A-Z0-9]+)"', body)) | {"L5", "L10"}
        self.assertEqual(returned - {"not_live"}, set(fc.POP1108_ARMS))
        self.assertEqual(set(fc.POP1108_COUNTED), {"l5", "pre_live"})
        self.assertEqual(census.arm_of([], sid(1), fc.parse_utc(PRE_ARM), fc.parse_utc(LIVE_AT)), "pre_live")

    def test_minimum_met_no_extension_and_the_calendar_closes(self):
        code, out = self.env.tick("2027-01-04T15:05:00Z", run_utc="2027-01-04T15:05:10Z",
                                  records={"window": self.window_records(40, 20)})
        self.assertEqual(code, 0, out)
        with open(self.env.runs("extension-decision.json")[0]) as fh:
            dec = json.load(fh)
        self.assertEqual((dec["owner_verified"], dec["pop_2026_11_08_verified"], dec["decision"]), (40, 20, "no_extension"))
        self.assertEqual(len(self.env.runs("not-applicable-*.json")), 3)
        self.assertEqual(self.stages(), CHAIN)  # no extension run
        self.assertEqual(len(self.env.runs("closed.json")), 1)
        self.assertIn(["bootout", f"gui/{os.getuid()}/{fc.LABEL}"], self.env.logged("launchctl"))
        notes = " ".join(a[1] for a in self.env.logged("osascript"))
        self.assertIn("Decisão de extensão (§3): não", notes)
        self.assertNotIn("40", notes)
        code, out = self.env.tick("2027-01-10T15:05:00Z")
        self.assertIn("calendar closed", out)

    def test_pilot_sessions_are_out_and_the_latest_complete_record_counts(self):
        recs = self.window_records(40, 20)
        with open(os.path.join(self.env.d, "pilot-ids.txt"), "w") as fh:
            fh.write(recs[0]["session_id"] + "\n")
        code, out = self.env.tick("2027-01-04T15:05:00Z", run_utc="2027-01-04T15:05:10Z", records={"window": recs})
        with open(self.env.runs("extension-decision.json")[0]) as fh:
            dec = json.load(fh)
        self.assertEqual((dec["owner_verified"], dec["pop_2026_11_08_verified"], dec["decision"]), (39, 19, "extend"))
        self.assertEqual(self.env.runs("not-applicable-*.json"), [])
        self.assertEqual(self.env.runs("closed.json"), [])
        code, out = self.env.tick("2027-01-10T15:05:00Z", run_utc="2027-01-10T15:05:10Z")
        self.assertEqual(code, 0, out)
        self.assertEqual(self.stages(), CHAIN * 2)
        self.assertEqual(len(self.env.runs("done-2027-01-10-extension.json")), 1)

    def test_a_later_run_supersedes_an_earlier_record(self):
        early = [rec(n, "2026-12-20T10:00:00Z") for n in range(1, 41)]
        self.env.cfg({"run_utc": "2027-01-03T15:05:10Z", "records": {"window": early}})
        with contextlib.redirect_stdout(io.StringIO()):
            os.system(f"{self.env.python} -I -B f0_extract.py extract --period window --data-dir {self.env.d} "
                      f"--copy-to {self.env.c} > /dev/null")
        late = early[:-1] + [rec(40, "2026-12-20T10:00:00Z", exposure="time_varying")]
        self.env.tick("2027-01-04T15:05:00Z", run_utc="2027-01-04T15:05:10Z", records={"window": late})
        with open(self.env.runs("extension-decision.json")[0]) as fh:
            dec = json.load(fh)
        self.assertEqual((dec["owner_verified"], dec["window_runs"], dec["decision"]), (39, 2, "extend"))

    def test_the_decision_needs_the_closing_run_and_is_never_rewritten(self):
        self.env.cfg({"run_utc": "2027-01-04T10:00:00Z", "records": {"window": self.window_records(40, 20)}})
        with contextlib.redirect_stdout(io.StringIO()):
            os.system(f"{self.env.python} -I -B f0_extract.py extract --period window --data-dir {self.env.d} "
                      f"--copy-to {self.env.c} > /dev/null")
        r = fc.Runner(self.env.d, self.env.c, self.env.python, "testhost",
                      datetime(2027, 1, 4, 15, 5, tzinfo=timezone.utc), self.env.pkg)
        with self.assertRaises(fc.StepFailed):
            r.decide()  # the latest window run is before 2027-01-04 14:34 UTC
        self.env.tick("2027-01-04T15:05:00Z", run_utc="2027-01-04T15:05:10Z",
                      records={"window": self.window_records(10, 5)})
        path = self.env.runs("extension-decision.json")[0]
        with open(path, "rb") as fh:
            first = fh.read()
        self.assertEqual(json.loads(first)["window_runs"], 2)
        self.assertFalse(r.decision_pending())
        self.assertEqual(r.maybe_decide(), (None, False))
        with open(path, "rb") as fh:
            self.assertEqual(fh.read(), first)

    def test_extension_without_a_decision_is_blocked_and_notified(self):
        self.env.cfg({"run_utc": "2027-01-10T15:05:10Z", "fail": {"extract": 99}})
        code, out = self.env.tick("2027-01-10T15:05:00Z")
        self.assertEqual(code, 1)
        [r] = self.env.receipts()
        got = {(e["key"], e["result"], e["stage"]) for e in r["entries"]}
        self.assertIn(("2027-01-04-window", "fail", "extract"), got)
        self.assertIn(("2027-01-10-extension", "blocked", "decision_missing"), got)
        notes = " ".join(a[1] for a in self.env.logged("osascript"))
        self.assertIn("sem a decisão de extensão", notes)


class InstallTests(Base):
    def run_main(self, *argv):
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            code = fc.main(list(argv))
        return code, out.getvalue()

    def test_install_freezes_the_package_and_writes_the_plist(self):
        code, out = self.run_main("install", "--data-dir", self.env.d, "--copy-to", self.env.c, "--host", "testhost",
                                  "--python", self.env.python, "--launchctl", self.env.launchctl,
                                  "--osascript", self.env.osascript, "--plist-dir", self.env.plists, "--allow-dirty")
        self.assertEqual(code, 0, out)
        pkg = os.path.join(self.env.d, "calendar", "pkg")
        self.assertTrue(os.path.exists(os.path.join(pkg, "f0_calendar.py")))
        self.assertTrue(os.path.exists(os.path.join(pkg, "f4-v3", "f0_extract.py")))
        self.assertFalse(glob.glob(os.path.join(pkg, "**", "__pycache__"), recursive=True))
        with open(os.path.join(self.env.d, "calendar", "pkg-manifest.json")) as fh:
            self.assertEqual(json.load(fh)["files"], fc.package_files(pkg))
        self.assertEqual(self.stages(), ["lock_test"])
        with open(os.path.join(self.env.plists, fc.LABEL + ".plist"), "rb") as fh:
            pl = plistlib.load(fh)
        self.assertEqual(pl["Label"], fc.LABEL)
        self.assertEqual(pl["ProgramArguments"][:4], ["/usr/bin/python3", "-I", "-B", os.path.join(pkg, "f0_calendar.py")])
        self.assertEqual(pl["ProgramArguments"][4:], ["tick", "--data-dir", self.env.d, "--copy-to", self.env.c,
                                                      "--python", self.env.python])
        self.assertEqual(pl["EnvironmentVariables"], {"NOX_PREFLIGHT_HOST": "testhost", "PATH": fc.SAFE_PATH})
        self.assertEqual(pl["StartCalendarInterval"], {"Minute": 5})
        self.assertTrue(pl["RunAtLoad"])
        self.assertEqual(pl["Umask"], 0o077)
        self.assertEqual([a[0] for a in self.env.logged("launchctl")], ["bootout", "bootstrap"])
        with open(os.path.join(self.env.d, "calendar", "install.json")) as fh:
            fc.closed(json.load(fh))
        code, out = self.run_main("uninstall", "--launchctl", self.env.launchctl, "--plist-dir", self.env.plists)
        self.assertEqual(code, 0)
        self.assertFalse(os.path.exists(os.path.join(self.env.plists, fc.LABEL + ".plist")))
        self.assertTrue(os.path.exists(pkg))

    def test_install_refuses_a_wrong_interpreter_or_host(self):
        self.env.cfg({"version": "3.9.6"})
        code, out = self.run_main("install", "--data-dir", self.env.d, "--copy-to", self.env.c, "--host", "testhost",
                                  "--python", self.env.python, "--launchctl", self.env.launchctl,
                                  "--plist-dir", self.env.plists, "--allow-dirty")
        self.assertEqual(code, 3)
        code, out = self.run_main("install", "--data-dir", self.env.d, "--copy-to", self.env.c, "--host", "a b",
                                  "--python", self.env.python, "--launchctl", self.env.launchctl,
                                  "--plist-dir", self.env.plists, "--allow-dirty")
        self.assertEqual(code, 3)
        self.assertEqual(os.listdir(self.env.plists), [])


if __name__ == "__main__":
    unittest.main()
