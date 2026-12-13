"""Tests for f0_extract.py F4-v2 (PROTOCOL.md v2.2 §2-§4, §6, §8, §9.2 lock). Standard library only.

Every fixture carries the sentinel in prompts, queries, commands, results, tool errors, working
directories, instruction blocks and MCP log lines; every output, log line and error is scanned.
`ConformityV2Tests` are the round-3 regression tests: each runs the frozen F4-v1 copy in `f4-v1/`
and F4-v2 on the same synthetic fixture, so the divergence is shown without real data.

    python3 -m unittest discover -s eval/memory-utility/tests -v
"""
from __future__ import annotations

import contextlib
import hashlib
import io
import json
import os
import re
import stat
import subprocess
import sys
import tempfile
import unittest
from datetime import datetime, timedelta, timezone
from unittest import mock

HERE = os.path.dirname(os.path.abspath(__file__))
PKG = os.path.dirname(HERE)
SCRIPT = os.path.join(PKG, "f0_extract.py")
SCRIPT_V1 = os.path.join(PKG, "f4-v1", "f0_extract.py")
sys.path.insert(0, PKG)
import f0_extract  # noqa: E402

SENTINEL = "SENTINEL-7f3a91c2"
T2_BLOCK = "## nox-mem\n" + (SENTINEL + " ") * 97 + "x" * (1750 - 18 * 97)
assert len(T2_BLOCK) == 1761
T2_DIGEST = hashlib.sha256(T2_BLOCK.encode()).hexdigest()
OTHER_BLOCK = "## other-server\n" + SENTINEL
BASE = datetime(2026, 11, 20, 12, 0, 0, tzinfo=timezone.utc)  # inside the comparator period
RUN = "2026-12-13T18:00:00Z"


def iso(dt: datetime) -> str:
    return dt.strftime("%Y-%m-%dT%H:%M:%S.") + f"{dt.microsecond // 1000:03d}Z"


def sid(n: int) -> str:
    return f"{n:08x}-0000-4000-8000-000000000000"


class Builder:
    """Writes one session transcript; times are minutes after `start`."""

    def __init__(self, session: str, start: datetime = BASE, cwd: str = f"/Users/x/{SENTINEL}/repo"):
        self.session, self.start, self.cwd, self.lines, self.n = session, start, cwd, [], 0

    def _base(self, minute: float, kind: str, **extra) -> dict:
        self.n += 1
        rec = {"type": kind, "sessionId": self.session, "uuid": f"{self.session}-{self.n}",
               "timestamp": iso(self.start + timedelta(minutes=minute)), "cwd": self.cwd,
               "entrypoint": "cli", "version": "2.9.1", "isSidechain": False}
        rec.update(extra)
        self.lines.append(rec)
        return rec

    def prompt(self, m, text=f"please {SENTINEL}", **kw):
        kw.setdefault("promptSource", "typed")
        return self._base(m, "user", message={"role": "user", "content": text}, **kw)

    def delta(self, m, added=(), blocks=(), removed=()):
        return self._base(m, "attachment", attachment={
            "type": "mcp_instructions_delta", "addedNames": list(added), "addedBlocks": list(blocks),
            "removedNames": list(removed)})

    def use(self, m, tool_id, name, tool_input, msg_id=None, usage=None, **kw):
        msg = {"id": msg_id or f"msg-{tool_id}", "role": "assistant",
               "content": [{"type": "tool_use", "id": tool_id, "name": name, "input": tool_input}]}
        if usage:
            msg["usage"] = usage
        return self._base(m, "assistant", message=msg, **kw)

    def result(self, m, tool_id, content, is_error=False, **kw):
        block = {"type": "tool_result", "tool_use_id": tool_id, "content": content}
        if is_error:
            block["is_error"] = True
        return self._base(m, "user", message={"role": "user", "content": [block]}, **kw)

    def text(self, m, msg_id, text=f"done {SENTINEL}", usage=None):
        msg = {"id": msg_id, "role": "assistant", "content": [{"type": "text", "text": text}]}
        if usage:
            msg["usage"] = usage
        return self._base(m, "assistant", message=msg)

    def search(self, m, tool_id, result=None, result_minute=None, is_error=False, limit=None):
        inp = {"query": f"what {SENTINEL}"}
        if limit is not None:
            inp["limit"] = limit
        self.use(m, tool_id, "mcp__nox-mem__nox_mem_search", inp)
        if result is not None:
            self.result(result_minute if result_minute is not None else m + 0.1, tool_id, result, is_error)

    def write(self, root: str, project: str = "-Users-x-repo") -> str:
        d = os.path.join(root, project)
        os.makedirs(d, exist_ok=True)
        path = os.path.join(d, self.session + ".jsonl")
        with open(path, "w") as fh:
            for rec in self.lines:
                fh.write(json.dumps(rec) + "\n")
            fh.write('{"broken json ' + SENTINEL + "\n")
        return path


HIT = f"#1 [0.9] memory/{SENTINEL}.md · chunk 7\n{SENTINEL} body\n\n---\n\n#2 [0.8] b.md\n{SENTINEL}"


class Env:
    def __init__(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = os.path.join(self.tmp.name, "projects")
        self.data = os.path.join(self.tmp.name, "data")
        self.copy = os.path.join(self.tmp.name, "copy")
        self.mcp = os.path.join(self.tmp.name, "mcp")
        self.settings = os.path.join(self.tmp.name, "settings.json")
        os.makedirs(self.root)
        os.makedirs(self.mcp)
        with open(self.settings, "w") as fh:
            json.dump({"theme": SENTINEL}, fh)
        self.mcp_lines = []

    def freeze(self, digest=T2_DIGEST):
        os.makedirs(self.data, exist_ok=True)
        path = os.path.join(self.data, "expected-t2.sha256")
        with open(path, "w") as fh:
            fh.write(digest + "\n")
        os.chmod(path, 0o600)

    def connect(self, session: str, when: datetime):
        self.mcp_lines.append({"debug": f"Starting connection with {SENTINEL}", "timestamp": iso(when - timedelta(seconds=2)),
                               "sessionId": session, "cwd": f"/Users/x/{SENTINEL}"})
        self.mcp_lines.append({"debug": "Connection established with capabilities", "timestamp": iso(when),
                               "sessionId": session, "cwd": f"/Users/x/{SENTINEL}"})
        self.mcp_lines.append({"error": f"tool failed {SENTINEL}", "timestamp": iso(when),
                               "sessionId": session, "cwd": f"/Users/x/{SENTINEL}"})

    def write_mcp(self):
        with open(os.path.join(self.mcp, "log.jsonl"), "w") as fh:
            for rec in self.mcp_lines:
                fh.write(json.dumps(rec) + "\n")

    def args(self, period="comparator", run_time=RUN, data=None):
        return ["extract", "--period", period, "--data-dir", data or self.data,
                "--projects-root", self.root, "--mcp-glob", os.path.join(self.mcp, "*.jsonl"),
                "--settings", self.settings, "--run-time", run_time]

    def run(self, *extra, period="comparator", copy=False, run_time=RUN, data=None, script=SCRIPT):
        self.write_mcp()
        args = [sys.executable, "-I", script, *self.args(period, run_time, data), *extra]
        if copy:
            args += ["--copy-to", self.copy]
        return subprocess.run(args, capture_output=True, text=True)

    def records(self, data=None):
        data = data or self.data
        files = [f for f in os.listdir(data) if f.endswith(".jsonl")]
        assert len(files) == 1, files
        with open(os.path.join(data, files[0])) as fh:
            return {r["session_id"]: r for r in map(json.loads, fh)}

    def run_both(self, period="comparator"):
        """F4-v2 into the data directory, the frozen F4-v1 copy into its own; both records."""
        v1_data = os.path.join(self.tmp.name, "data-v1")
        os.makedirs(v1_data, exist_ok=True)
        with open(os.path.join(v1_data, "expected-t2.sha256"), "w") as fh:
            fh.write(T2_DIGEST + "\n")
        p2 = self.run(period=period)
        p1 = self.run(period=period, data=v1_data, script=SCRIPT_V1)
        assert p2.returncode == 0 and p1.returncode == 0, (p2.stderr, p1.stderr)
        return self.records(), self.records(v1_data)

    def all_output_bytes(self, proc) -> str:
        chunks = [proc.stdout, proc.stderr]
        for d in (self.data, self.copy):
            if os.path.isdir(d):
                for name in os.listdir(d):
                    with open(os.path.join(d, name), errors="replace") as fh:
                        chunks.append(fh.read())
        return "\n".join(chunks)


def standard_session(env: Env, n: int, **kw) -> Builder:
    """Owner session: connection, T2 delta, a delivered search, then an Edit."""
    b = Builder(sid(n), **kw)
    env.connect(b.session, b.start + timedelta(seconds=5))
    b.prompt(0)
    b.delta(0.2, added=["nox-mem", "other"], blocks=[T2_BLOCK, OTHER_BLOCK])
    b.search(1, f"s{n}", result=HIT)
    b.use(2, f"e{n}", "Edit", {"file_path": f"/x/{SENTINEL}", "old_string": SENTINEL, "new_string": SENTINEL})
    b.text(3, f"t{n}")
    return b


class PrivacyTests(unittest.TestCase):
    def setUp(self):
        self.env = Env()
        self.env.freeze()

    def tearDown(self):
        self.env.tmp.cleanup()

    def test_no_sentinel_in_any_output_and_stdout_is_closed(self):
        standard_session(self.env, 1).write(self.env.root)
        b = Builder(sid(2))
        b.prompt(0)
        b.search(1, "s2", result=f"Error {SENTINEL}", is_error=True)
        b.use(2, "b2", "Bash", {"command": f"git commit -m '{SENTINEL}'"})
        b.write(self.env.root)
        self.env.connect(sid(3), BASE + timedelta(hours=1))  # a lost session with a sentinel cwd
        proc = self.env.run(copy=True)
        self.assertEqual(proc.returncode, 0, proc.stderr)
        self.assertNotIn(SENTINEL, self.env.all_output_bytes(proc))
        lines = proc.stdout.splitlines()
        self.assertEqual(len(lines), 3)
        self.assertRegex(lines[0], r"^records written: \d+$")
        self.assertRegex(lines[1], r"^sha256: [0-9a-f]{64}$")
        self.assertEqual(lines[2], "copy: verified")
        self.assertEqual(proc.stderr, "")

    def test_no_text_field_can_exist_in_schema(self):
        schema = f0_extract.load_json(f0_extract.SCHEMA_PATH)

        def walk(node, path):
            types = node["type"] if isinstance(node["type"], list) else [node["type"]]
            if "string" in types:
                self.assertTrue("enum" in node or "pattern" in node, path)
            if "object" in types:
                self.assertIs(node.get("additionalProperties"), False, path)
                for key, sub in node["properties"].items():
                    walk(sub, f"{path}.{key}")
            if "array" in types:
                walk(node["items"], f"{path}[]")

        walk(schema, "record")
        self.assertIn("search_calls", schema["properties"])  # nested objects are covered too

    def test_schema_errors_never_carry_the_value(self):
        schema = f0_extract.load_json(f0_extract.SCHEMA_PATH)
        rec = {k: None for k in schema["required"]}
        rec[SENTINEL] = SENTINEL
        with self.assertRaises(f0_extract.SchemaError) as ctx:
            f0_extract.validate(rec, schema)
        self.assertNotIn(SENTINEL, str(ctx.exception))
        rec.pop(SENTINEL)
        rec.update(schema_version="f0-record.v2", record_kind="session", session_id=sid(1),
                   period="comparator", start_utc="2026-11-20T12:00:00Z", files_merged=1, cwd_class="other")
        rec["client_version"] = SENTINEL
        with self.assertRaises(f0_extract.SchemaError) as ctx:
            f0_extract.validate(rec, schema)
        self.assertNotIn(SENTINEL, str(ctx.exception))
        self.assertIn("client_version", str(ctx.exception))

    def test_exception_messages_are_sanitized(self):
        os.makedirs(os.path.join(self.env.tmp.name, SENTINEL))
        self.env.settings = os.path.join(self.env.tmp.name, SENTINEL)  # a directory: open() fails
        standard_session(self.env, 1).write(self.env.root)
        proc = self.env.run()
        self.assertEqual(proc.returncode, 2)
        self.assertEqual(proc.stdout, "")
        self.assertRegex(proc.stderr.strip(), r"^error: [A-Za-z]+ at extract$")
        self.assertNotIn(SENTINEL, proc.stderr)

    def test_files_are_private(self):
        standard_session(self.env, 1).write(self.env.root)
        proc = self.env.run(copy=True)
        self.assertEqual(proc.returncode, 0, proc.stderr)
        for d in (self.env.data, self.env.copy):
            self.assertEqual(stat.S_IMODE(os.stat(d).st_mode), 0o700)
            for name in os.listdir(d):
                self.assertEqual(stat.S_IMODE(os.stat(os.path.join(d, name)).st_mode), 0o600, name)

    def test_retention_below_minimum_refuses(self):
        with open(self.env.settings, "w") as fh:
            json.dump({"cleanupPeriodDays": 7}, fh)
        proc = self.env.run()
        self.assertEqual(proc.returncode, 3)
        self.assertEqual(proc.stdout, "")

    def test_rerun_with_same_time_refuses(self):
        standard_session(self.env, 1).write(self.env.root)
        self.assertEqual(self.env.run().returncode, 0)
        self.assertEqual(self.env.run().returncode, 3)


class DigestTests(unittest.TestCase):
    def setUp(self):
        self.env = Env()

    def tearDown(self):
        self.env.tmp.cleanup()

    def test_missing_empty_and_malformed_digest_refuse(self):
        standard_session(self.env, 1).write(self.env.root)
        self.assertEqual(self.env.run().returncode, 3)  # missing
        for value in ("", "abc", SENTINEL):
            self.env.freeze(value)
            proc = self.env.run()
            self.assertEqual(proc.returncode, 3)
            self.assertNotIn(SENTINEL, proc.stderr)

    def test_wrong_digest_never_gives_verified(self):
        self.env.freeze("0" * 64)
        standard_session(self.env, 1).write(self.env.root)
        self.assertEqual(self.env.run().returncode, 0)
        rec = self.env.records()[sid(1)]
        self.assertEqual(rec["exposure_at_index"], "other_digest")
        self.assertEqual(rec["exposure_horizon"], "other_digest")

    def test_a_stale_shim_cache_is_never_read(self):
        cache = os.path.join(self.env.tmp.name, "handshake.json")
        with open(cache, "w") as fh:
            json.dump({"initialize": {"instructions": SENTINEL}}, fh)
        self.env.freeze()
        standard_session(self.env, 1).write(self.env.root)
        self.assertEqual(self.env.run().returncode, 0)
        self.assertEqual(self.env.records()[sid(1)]["exposure_at_index"], "verified")
        with open(f0_extract.__file__) as fh:
            self.assertNotIn("handshake", fh.read())

    def _freeze_run(self):
        return subprocess.run([sys.executable, "-I", SCRIPT, "freeze-digest", "--data-dir", self.env.data,
                               "--projects-root", self.env.root], capture_output=True, text=True)

    def test_freeze_from_pre_loss_records(self):
        b = Builder(sid(9), start=datetime(2026, 11, 16, 10, 0, tzinfo=timezone.utc))
        b.prompt(0)
        b.delta(0.1, added=["nox-mem"], blocks=[T2_BLOCK])
        b.write(self.env.root)
        late = Builder(sid(10), start=datetime(2026, 11, 20, 10, 0, tzinfo=timezone.utc))  # outside the source window
        late.delta(0.1, added=["nox-mem"], blocks=["## nox-mem\nshort " + SENTINEL])
        late.write(self.env.root)
        proc = self._freeze_run()
        self.assertEqual(proc.returncode, 0, proc.stderr)
        self.assertEqual(proc.stdout, "expected digest frozen\n")
        path = os.path.join(self.env.data, "expected-t2.sha256")
        self.assertEqual(stat.S_IMODE(os.stat(path).st_mode), 0o600)
        with open(path) as fh:
            self.assertEqual(fh.read().strip(), T2_DIGEST)
        self.assertEqual(self._freeze_run().returncode, 3)  # never overwritten

    def test_freeze_refuses_two_digests_or_wrong_length(self):
        b = Builder(sid(9), start=datetime(2026, 11, 16, 10, 0, tzinfo=timezone.utc))
        b.delta(0.1, added=["nox-mem"], blocks=["## nox-mem\n" + "y" * 10])
        b.write(self.env.root)
        proc = self._freeze_run()
        self.assertEqual(proc.returncode, 3)
        self.assertFalse(os.path.exists(os.path.join(self.env.data, "expected-t2.sha256")))


class ClassificationTests(unittest.TestCase):
    def setUp(self):
        self.env = Env()
        self.env.freeze()

    def tearDown(self):
        self.env.tmp.cleanup()

    def extract(self):
        proc = self.env.run()
        self.assertEqual(proc.returncode, 0, proc.stderr)
        return self.env.records()

    def test_verified_timely_delivered(self):
        standard_session(self.env, 1).write(self.env.root)
        r = self.extract()[sid(1)]
        self.assertEqual((r["stratum"], r["exclusion"]), ("owner", "none"))
        self.assertEqual(r["index_kind"], "edit")
        self.assertEqual((r["exposure_at_index"], r["exposure_horizon"]), ("verified", "verified"))
        self.assertEqual((r["timely_attempted"], r["timely_executed"], r["timely_delivered"]), (True, True, True))
        self.assertEqual(r["search_result_counts"], [2])
        self.assertEqual(r["searches_delivered"], 1)
        self.assertTrue(r["horizon_complete"])
        self.assertEqual(r["bad_lines"], 1)

    def test_absent_and_late_addition_is_time_varying(self):
        b = Builder(sid(2))
        self.env.connect(b.session, b.start + timedelta(seconds=5))
        b.prompt(0)
        b.delta(0.2, added=["other"], blocks=[OTHER_BLOCK])
        b.use(1, "e2", "Write", {"file_path": SENTINEL, "content": SENTINEL})
        b.delta(5, added=["nox-mem"], blocks=[T2_BLOCK])
        b.search(6, "s2", result=HIT)
        b.write(self.env.root)
        c = Builder(sid(3))
        self.env.connect(c.session, c.start + timedelta(seconds=5))
        c.prompt(0)
        c.delta(0.2, added=["other"], blocks=[OTHER_BLOCK])
        c.use(1, "e3", "Write", {"file_path": SENTINEL, "content": SENTINEL})
        c.write(self.env.root)
        recs = self.extract()
        self.assertEqual((recs[sid(2)]["exposure_at_index"], recs[sid(2)]["exposure_horizon"]),
                         ("absent", "time_varying"))
        self.assertFalse(recs[sid(2)]["timely_attempted"])
        self.assertEqual(recs[sid(2)]["searches_attempted"], 1)
        self.assertEqual((recs[sid(3)]["exposure_at_index"], recs[sid(3)]["exposure_horizon"]), ("absent", "absent"))

    def test_unknown_without_connection_or_delta_and_removal(self):
        a = Builder(sid(4))  # no connection at all
        a.prompt(0)
        a.delta(0.2, added=["nox-mem"], blocks=[T2_BLOCK])
        a.use(1, "e4", "Edit", {})
        a.write(self.env.root)
        b = Builder(sid(5))  # connection only after the index decision
        self.env.connect(b.session, b.start + timedelta(minutes=10))
        b.prompt(0)
        b.delta(0.2, added=["nox-mem"], blocks=[T2_BLOCK])
        b.use(1, "e5", "Edit", {})
        b.write(self.env.root)
        c = Builder(sid(6))  # added, used, then removed before the index decision
        self.env.connect(c.session, c.start + timedelta(seconds=5))
        c.prompt(0)
        c.delta(0.2, added=["nox-mem"], blocks=[T2_BLOCK])
        c.use(0.5, "r6", "Read", {"file_path": SENTINEL})
        c.delta(1, removed=["nox-mem"])
        c.use(2, "e6", "Edit", {})
        c.write(self.env.root)
        recs = self.extract()
        self.assertEqual((recs[sid(4)]["exposure_at_index"], recs[sid(4)]["exposure_horizon"]), ("unknown", "unknown"))
        self.assertEqual(recs[sid(5)]["exposure_at_index"], "unknown")
        self.assertEqual((recs[sid(6)]["exposure_at_index"], recs[sid(6)]["exposure_horizon"]), ("absent", "time_varying"))

    def test_same_block_or_late_result_is_not_timely(self):
        b = Builder(sid(7))
        self.env.connect(b.session, b.start + timedelta(seconds=5))
        b.prompt(0)
        b.delta(0.2, added=["nox-mem"], blocks=[T2_BLOCK])
        b.search(1, "s7", result=HIT, result_minute=3)  # result after the Edit
        b.use(2, "e7", "Edit", {})
        b.write(self.env.root)
        r = self.extract()[sid(7)]
        self.assertEqual((r["timely_attempted"], r["timely_executed"], r["timely_delivered"]), (True, False, False))

    def test_error_empty_unparsed_and_explicit_limit(self):
        b = Builder(sid(8))
        self.env.connect(b.session, b.start + timedelta(seconds=5))
        b.prompt(0)
        b.delta(0.2, added=["nox-mem"], blocks=[T2_BLOCK])
        b.search(1, "a", result=f"boom {SENTINEL}", is_error=True)
        b.search(2, "b", result="No results found.", limit=10)
        b.search(3, "c", result=[{"type": "text", "text": f"odd {SENTINEL}"}])
        b.use(4, "e8", "Bash", {"command": "ls -la"})
        b.use(5, "e9", "Bash", {"command": f"cd /x && git commit -m '{SENTINEL}'"})
        b.write(self.env.root)
        r = self.extract()[sid(8)]
        self.assertEqual(r["index_kind"], "bash_mutating")
        self.assertEqual((r["searches_attempted"], r["searches_error"], r["searches_executed"]), (3, 1, 2))
        self.assertEqual((r["searches_delivered"], r["searches_unparsed"], r["searches_explicit_limit"]), (0, 1, 1))
        self.assertEqual(r["search_result_counts"], [0])
        self.assertEqual((r["timely_executed"], r["timely_delivered"]), (True, False))

    def test_index_decision_kinds_and_none(self):
        rules = f0_extract.Rules(f0_extract.load_json(f0_extract.RULES_PATH))
        self.assertEqual(rules.index_kind("mcp__github__create_issue", {}), "mcp_write")
        self.assertEqual(rules.index_kind("mcp__claude_ai_Gmail__sendEmail", {}), "mcp_write")
        self.assertIsNone(rules.index_kind("mcp__nox-mem__nox_mem_decision_set", {}))
        self.assertIsNone(rules.index_kind("mcp__github__get_issue", {}))
        self.assertEqual(rules.index_kind("Agent", {}), "agent")
        for cmd in ("git push origin x", "rm -rf build", "cat > f.txt <<EOF", "gh pr create --draft",
                    "ssh host uptime", "npm publish", "crontab -", "launchctl load x.plist",
                    "ls && rm x", "find . -name x | xargs rm -f", "sudo mv a b", "cd x\nmv a b"):
            self.assertEqual(rules.index_kind("Bash", {"command": cmd}), "bash_mutating", cmd)
        for cmd in ("ls", "git status", "git log --oneline", "crontab -l", "echo hi 2>&1", "cat a > /dev/null",
                    "grep -rn rm src", "git diff -- rm.txt"):
            self.assertIsNone(rules.index_kind("Bash", {"command": cmd}), cmd)
        b = Builder(sid(11))
        self.env.connect(b.session, b.start + timedelta(seconds=5))
        b.prompt(0)
        b.delta(0.2, added=["nox-mem"], blocks=[T2_BLOCK])
        b.search(1, "s11", result=HIT)
        b.text(2, "t11")
        b.write(self.env.root)
        r = self.extract()[sid(11)]
        self.assertEqual((r["index_kind"], r["exposure_at_index"]), ("none", "no_index_decision"))
        self.assertEqual((r["timely_attempted"], r["timely_executed"], r["timely_delivered"]), (None, None, None))
        self.assertEqual(r["exposure_horizon"], "verified")

    def test_exclusion_precedes_strata(self):
        cases = {
            20: dict(entrypoint="sdk-cli"),
            21: dict(scheduledTaskId="x"),
            22: dict(cwd="/private/tmp/" + SENTINEL),
            23: dict(promptSource="sdk"),
            24: dict(agentName="worker-a", promptSource="sdk"),
        }
        for n, kw in cases.items():
            cwd = kw.pop("cwd", f"/Users/x/{SENTINEL}")
            b = Builder(sid(n), cwd=cwd)
            if kw.get("entrypoint"):
                ep = kw.pop("entrypoint")
                b.prompt(0, entrypoint=ep)
            else:
                b.prompt(0, **kw)
            b.use(1, f"e{n}", "Edit", {})
            b.text(2, f"t{n}a")
            b.text(3, f"t{n}b")
            b.write(self.env.root)
        side = standard_session(self.env, 25)
        side.use(4, "sc", "Read", {}, isSidechain=True)
        side.write(self.env.root)
        recs = self.extract()
        got = {n: (recs[sid(n)]["exclusion"], recs[sid(n)]["stratum"]) for n in (20, 21, 22, 23, 24, 25)}
        self.assertEqual(got, {20: ("sdk_cli", "excluded"), 21: ("scheduled", "excluded"),
                               22: ("tmp_or_eval_cwd", "excluded"), 23: ("no_class", "excluded"),
                               24: ("none", "worker"), 25: ("none", "owner")})
        self.assertFalse(recs[sid(25)]["pop_2026_11_08"])  # a sidechain record: historical filter only
        self.assertTrue(recs[sid(25)]["rule1108_sidechain"])

    def test_rule_1108_unit_reproduced(self):
        b = Builder(sid(30))
        b.prompt(0)
        b.search(1, "s30", result=HIT)
        b.write(self.env.root)  # 1 assistant record: < 3
        recs = self.extract()
        r = recs[sid(30)]
        self.assertEqual((r["rule1108_assistant_records"], r["rule1108_searches"]), (1, 1))
        self.assertEqual(r["rule1108_result_chars"], len(HIT))
        self.assertFalse(r["pop_2026_11_08"])
        self.assertEqual(r["stratum"], "owner")  # the 3-message cut is not a prospective filter

    def test_dedup_merge_carryover_tokens_subagents(self):
        b = standard_session(self.env, 40)
        usage = {"input_tokens": 10, "cache_creation_input_tokens": 5, "cache_read_input_tokens": 7, "output_tokens": 3}
        b.text(4, "split", usage=usage)
        b.text(4.1, "split", usage=dict(usage, output_tokens=9))
        path = b.write(self.env.root)
        with open(path) as fh:
            lines = fh.readlines()
        other = Builder(sid(41))
        other.search(0.5, "carried", result=HIT)  # another session's history, copied in
        with open(path, "a") as fh:
            fh.writelines(json.dumps(r) + "\n" for r in other.lines)
        d2 = os.path.join(self.env.root, "-Users-x-other")
        os.makedirs(d2)
        with open(os.path.join(d2, sid(40) + ".jsonl"), "w") as fh:
            fh.writelines(lines[:6])  # duplicate records by uuid
        subdir = os.path.join(os.path.dirname(path), sid(40), "subagents")
        os.makedirs(subdir)
        sub = Builder(sid(40))
        sub.search(1.5, "sub1")
        with open(os.path.join(subdir, "agent-a.jsonl"), "w") as fh:
            fh.writelines(json.dumps(r) + "\n" for r in sub.lines)
        r = self.extract()[sid(40)]
        self.assertEqual(r["files_merged"], 2)
        self.assertEqual(r["searches_attempted"], 1)
        self.assertEqual(r["subagent_searches"], 1)
        self.assertEqual((r["tokens_input"], r["tokens_cache_creation"], r["tokens_cache_read"], r["tokens_output"]),
                         (10, 5, 7, 9))

    def test_periods_horizon_and_lost(self):
        early = standard_session(self.env, 50, start=datetime(2026, 11, 17, 14, 23, tzinfo=timezone.utc))
        early.write(self.env.root)
        trans = standard_session(self.env, 51, start=datetime(2026, 12, 13, 14, 35, tzinfo=timezone.utc))
        trans.write(self.env.root)
        late = standard_session(self.env, 52, start=datetime(2026, 12, 13, 10, 0, tzinfo=timezone.utc))
        late.search(60 * 30, "after-horizon", result=HIT)
        late.write(self.env.root)
        self.env.connect(sid(53), datetime(2026, 12, 1, 9, 0, tzinfo=timezone.utc))
        recs = self.extract()
        self.assertNotIn(sid(50), recs)
        self.assertNotIn(sid(51), recs)
        self.assertFalse(recs[sid(52)]["horizon_complete"])
        self.assertEqual(recs[sid(52)]["searches_attempted"], 1)
        lost = recs[sid(53)]
        self.assertEqual((lost["record_kind"], lost["stratum"], lost["exposure_at_index"]), ("lost", None, None))
        self.assertEqual(lost["cwd_class"], "other")


class ConformityV2Tests(unittest.TestCase):
    """Round-3 findings (PROTOCOL v2.2 §12): F4-v1 on the left, F4-v2 on the right, same fixture."""

    def setUp(self):
        self.env = Env()
        self.env.freeze()

    def tearDown(self):
        self.env.tmp.cleanup()

    # (a) Codex 1, Grok 1, Kimi 1: no acting moment ⇒ unknown, never the state at the horizon's end
    def test_no_tool_after_connection_is_unknown(self):
        b = Builder(sid(60))
        self.env.connect(b.session, b.start + timedelta(seconds=5))
        b.prompt(0)
        b.delta(0.2, added=["nox-mem"], blocks=[T2_BLOCK])
        b.text(1, "t60")
        b.write(self.env.root)
        v2, v1 = self.env.run_both()
        self.assertEqual(v1[sid(60)]["exposure_horizon"], "verified")  # the F4-v1 divergence
        self.assertEqual(v2[sid(60)]["exposure_horizon"], "unknown")
        self.assertEqual((v2[sid(60)]["stratum"], v2[sid(60)]["exposure_at_index"]), ("owner", "no_index_decision"))

    def test_tools_only_before_connection_is_unknown(self):
        b = Builder(sid(61))
        self.env.connect(b.session, b.start + timedelta(minutes=10))
        b.prompt(0)
        b.delta(0.2, added=["nox-mem"], blocks=[T2_BLOCK])
        b.use(1, "r61", "Read", {"file_path": SENTINEL})
        b.use(2, "e61", "Edit", {})
        b.text(20, "t61")
        b.write(self.env.root)
        v2, v1 = self.env.run_both()
        self.assertEqual(v1[sid(61)]["exposure_horizon"], "verified")
        self.assertEqual(v2[sid(61)]["exposure_horizon"], "unknown")
        self.assertEqual(v2[sid(61)]["exposure_at_index"], "unknown")

    def test_no_known_moment_is_unknown(self):
        b = Builder(sid(62))  # acting moments exist, none of known class (no delta before them)
        self.env.connect(b.session, b.start + timedelta(seconds=5))
        b.prompt(0)
        b.use(1, "r62", "Read", {"file_path": SENTINEL})
        b.delta(10, added=["nox-mem"], blocks=[T2_BLOCK])
        b.text(11, "t62")
        b.write(self.env.root)
        c = Builder(sid(63))  # no tool use and no connection at all
        c.prompt(0)
        c.delta(0.2, added=["nox-mem"], blocks=[T2_BLOCK])
        c.write(self.env.root)
        v2, v1 = self.env.run_both()
        for n in (62, 63):
            self.assertEqual(v1[sid(n)]["exposure_horizon"], "unknown")
            self.assertEqual(v2[sid(n)]["exposure_horizon"], "unknown")

    # (b) Kimi: the 2026-11-08 unit counts the session's own, deduplicated records
    def test_rule1108_counts_after_dedup(self):
        b = Builder(sid(64))
        b.prompt(0)
        b.search(1, "s64", result=HIT)
        path = b.write(self.env.root)
        with open(path) as fh:
            lines = fh.readlines()
        d2 = os.path.join(self.env.root, "-Users-x-dup")
        os.makedirs(d2)
        with open(os.path.join(d2, sid(64) + ".jsonl"), "w") as fh:
            fh.writelines(lines)  # the same records again, same uuids
        other = Builder(sid(65), start=BASE - timedelta(days=1))  # another session's history, copied in
        other.text(0, "o1")
        other.text(1, "o2")
        other.search(2, "o3", result=HIT)
        with open(path, "a") as fh:
            fh.writelines(json.dumps(r) + "\n" for r in other.lines)
        v2, v1 = self.env.run_both()
        self.assertTrue(v1[sid(64)]["pop_2026_11_08"])  # F4-v1 counted the copies
        self.assertGreater(v1[sid(64)]["rule1108_assistant_records"], 3)
        r = v2[sid(64)]
        self.assertEqual((r["rule1108_assistant_records"], r["rule1108_searches"]), (1, 1))
        self.assertEqual(r["rule1108_result_chars"], len(HIT))
        self.assertFalse(r["pop_2026_11_08"])

    # (c) Grok: subagent searches once per record uuid across the two sources
    def test_subagent_searches_dedup_by_uuid(self):
        b = standard_session(self.env, 66)
        rec = b.use(1.5, "sub66", "mcp__nox-mem__nox_mem_search", {"query": SENTINEL}, isSidechain=True)
        path = b.write(self.env.root)
        subdir = os.path.join(os.path.dirname(path), sid(66), "subagents")
        os.makedirs(subdir)
        with open(os.path.join(subdir, "agent-a.jsonl"), "w") as fh:
            fh.write(json.dumps(rec) + "\n")  # the same record in the subagent file
        v2, v1 = self.env.run_both()
        self.assertEqual(v1[sid(66)]["subagent_searches"], 2)
        self.assertEqual(v2[sid(66)]["subagent_searches"], 1)
        self.assertEqual(v2[sid(66)]["searches_attempted"], 1)  # the session's own search only

    # Codex 2: eligibility from initial metadata; start from own non-sidechain records
    def test_late_metadata_cannot_change_eligibility(self):
        for n, late in ((67, {"entrypoint": "sdk-cli"}), (68, {"cwd": "/private/tmp/" + SENTINEL})):
            b = Builder(sid(n))
            self.env.connect(b.session, b.start + timedelta(seconds=5))
            b.prompt(0)
            b.delta(0.2, added=["nox-mem"], blocks=[T2_BLOCK])
            b.use(1, f"e{n}", "Edit", {})
            for rec in b.lines:
                rec.pop("entrypoint", None)
                rec.pop("cwd", None)
            b.text(25 * 60, f"late{n}")  # 25 h later, outside the horizon
            b.lines[-1].update(late)
            b.write(self.env.root)
        v2, v1 = self.env.run_both()
        self.assertEqual(v1[sid(67)]["exclusion"], "sdk_cli")
        self.assertEqual(v1[sid(68)]["exclusion"], "tmp_or_eval_cwd")
        for n in (67, 68):
            self.assertEqual((v2[sid(n)]["exclusion"], v2[sid(n)]["stratum"]), ("none", "owner"), n)

    def test_metadata_after_the_first_prompt_is_not_initial(self):
        b = Builder(sid(69))
        b.prompt(0)
        b.use(1, "e69", "Edit", {})
        for rec in b.lines:
            rec.pop("entrypoint", None)
        b.text(60, "t69")  # one hour later, inside the horizon but after the first prompt
        b.lines[-1]["entrypoint"] = "sdk-cli"
        b.write(self.env.root)
        v2, _ = self.env.run_both()
        self.assertEqual((v2[sid(69)]["exclusion"], v2[sid(69)]["entrypoint_class"]), ("none", "missing"))

    def test_start_ignores_sidechain_records(self):
        b = standard_session(self.env, 70)
        b.use(-30, "side70", "Read", {}, isSidechain=True)  # a sidechain record before the main thread
        b.write(self.env.root)
        v2, v1 = self.env.run_both()
        self.assertEqual(v1[sid(70)]["start_utc"], "2026-11-20T11:30:00Z")
        self.assertEqual(v2[sid(70)]["start_utc"], "2026-11-20T12:00:00Z")

    def test_older_file_of_the_same_session_sets_the_start(self):
        lo = datetime(2026, 11, 17, 14, 24, tzinfo=timezone.utc)
        old = Builder(sid(71), start=lo - timedelta(hours=2))  # started before the comparator
        old.prompt(0)
        old.text(1, "t71a")
        old_path = old.write(self.env.root, project="-Users-x-old")
        stamp = (lo - timedelta(hours=1)).timestamp()
        os.utime(old_path, (stamp, stamp))  # last changed before the period: v1 dropped this file
        new = Builder(sid(71), start=lo + timedelta(hours=3))
        new.n = 100  # distinct uuids
        new.prompt(0)
        new.use(1, "e71", "Edit", {})
        new.write(self.env.root, project="-Users-x-new")
        v2, v1 = self.env.run_both()
        self.assertIn(sid(71), v1)  # F4-v1 read only the newer file and took its start
        self.assertNotIn(sid(71), v2)  # F4-v2: the session started before the comparator

    def test_period_from_earliest_timestamp_not_first_line(self):
        b = standard_session(self.env, 72)
        b.text(24 * 60 * 30, "late72")  # a record 30 days on, written as the file's first line
        b.lines.insert(0, b.lines.pop())
        b.write(self.env.root)
        v2, v1 = self.env.run_both()
        self.assertNotIn(sid(72), v1)
        self.assertEqual(v2[sid(72)]["start_utc"], "2026-11-20T12:00:00Z")

    # Codex 4, Grok 5: the size stays tied to its call and to the limit it was sent with
    def test_search_calls_keep_each_size_with_its_call(self):
        b = Builder(sid(73))
        self.env.connect(b.session, b.start + timedelta(seconds=5))
        b.prompt(0)
        b.delta(0.2, added=["nox-mem"], blocks=[T2_BLOCK])
        b.search(1, "a", result=HIT)
        b.search(2, "b", result="No results found.", limit=10)
        b.search(3, "c", result=f"boom {SENTINEL}", is_error=True)
        b.search(4, "d")  # no result recorded
        b.search(5, "e", result=[{"type": "text", "text": f"odd {SENTINEL}"}], limit=3)
        b.write(self.env.root)
        v2, _ = self.env.run_both()
        self.assertEqual(v2[sid(73)]["search_calls"], [
            {"limit": "default", "state": "executed", "chars": len(HIT), "lines": 2},
            {"limit": "explicit", "state": "executed", "chars": len("No results found."), "lines": 0},
            {"limit": "default", "state": "error", "chars": None, "lines": None},
            {"limit": "default", "state": "no_result", "chars": None, "lines": None},
            {"limit": "explicit", "state": "executed_unparsed", "chars": len(f"odd {SENTINEL}"), "lines": None},
        ])
        self.assertEqual(v2[sid(73)]["searches_explicit_limit"], 2)

    # Codex 10: a week without instruction deltas is visible in the records
    def test_instruction_deltas_counted_in_the_horizon(self):
        b = standard_session(self.env, 74)
        b.delta(5, added=["other"], blocks=[OTHER_BLOCK])
        b.delta(6, added=["x"], blocks=[OTHER_BLOCK])
        b.lines[-1]["isSidechain"] = True
        b.delta(25 * 60, removed=["nox-mem"])  # after the horizon
        b.write(self.env.root)
        c = Builder(sid(75))
        c.prompt(0)
        c.write(self.env.root)
        v2, _ = self.env.run_both()
        self.assertEqual((v2[sid(74)]["instruction_deltas"], v2[sid(75)]["instruction_deltas"]), (2, 0))

    # Grok 7, Kimi 5: a schema error names the field and the rule, never the value
    def test_schema_error_names_field_and_rule(self):
        standard_session(self.env, 76).write(self.env.root)
        self.env.write_mcp()
        orig = f0_extract.Session.record

        def bad(sess, period):
            rec = orig(sess, period)
            rec["client_version"] = SENTINEL
            return rec

        out, err = io.StringIO(), io.StringIO()
        with mock.patch.object(f0_extract.Session, "record", bad), \
                contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            rc = f0_extract.main(self.env.args())
        self.assertEqual(rc, 2)
        self.assertEqual(out.getvalue(), "")
        self.assertEqual(err.getvalue(), "error: SchemaError at extract: record.client_version: pattern\n")
        self.assertFalse([f for f in os.listdir(self.env.data) if f.endswith(".jsonl")])

    # Codex 9, Kimi 6: full write; second copy through a verified 0600 temporary file
    def test_copy_is_verified_before_the_rename(self):
        src = os.path.join(self.env.data, "src.jsonl")
        f0_extract.write_private(src, (SENTINEL * 50).encode())
        os.makedirs(self.env.copy)
        dst = os.path.join(self.env.copy, "src.jsonl")
        real = f0_extract.sha256_file
        with mock.patch.object(f0_extract, "sha256_file",
                               side_effect=lambda p: "0" * 64 if p.endswith(".tmp") else real(p)):
            with self.assertRaises(f0_extract.Refusal):
                f0_extract.copy_verified(src, dst)
        self.assertEqual(os.listdir(self.env.copy), [])  # nothing under the final or the temporary name
        f0_extract.copy_verified(src, dst)
        self.assertEqual(real(dst), real(src))
        self.assertEqual(stat.S_IMODE(os.stat(dst).st_mode), 0o600)
        self.assertEqual(os.listdir(self.env.copy), ["src.jsonl"])
        with self.assertRaises(f0_extract.Refusal):
            f0_extract.copy_verified(src, dst)  # never overwritten

    def test_write_is_complete_under_short_writes_and_clean_on_failure(self):
        data = (SENTINEL * 40).encode()
        path = os.path.join(self.env.data, "w.jsonl")
        real_write = os.write
        with mock.patch("os.write", side_effect=lambda fd, b: real_write(fd, bytes(b[:7]))):
            f0_extract.write_private(path, data)
        with open(path, "rb") as fh:
            self.assertEqual(fh.read(), data)
        bad = os.path.join(self.env.data, "x.jsonl")
        with mock.patch("os.write", return_value=0):
            with self.assertRaises(OSError):
                f0_extract.write_private(bad, data)
        self.assertFalse(os.path.exists(bad))
        self.assertFalse(os.path.exists(bad + ".tmp"))


class BashCalibrationCases(unittest.TestCase):
    """Codex round 3, §3.3: synthetic cases of the closed Bash list, pinned as registered.

    The list is unchanged in F4-v2 (Grok round 3: do not change `f0_rules.json`; the owner decides
    the conflicting Codex request, PROTOCOL v2.2 §12). Known false positives move the index decision
    earlier (P_timely conservative); known false negatives move it later. Stage 0 checks ≥ 19/20."""

    def setUp(self):
        self.rules = f0_extract.Rules(f0_extract.load_json(f0_extract.RULES_PATH))

    def test_declared_false_positives(self):
        for cmd in ("git tag", "git tag -l", "echo git push", "ssh host date", "ls | tee out.txt"):
            self.assertEqual(self.rules.index_kind("Bash", {"command": cmd}), "bash_mutating", cmd)

    def test_declared_false_negatives(self):
        for cmd in ("git add x", "ls > file", 'sqlite3 db "delete from t"'):
            self.assertIsNone(self.rules.index_kind("Bash", {"command": cmd}), cmd)

    def test_correct_non_write(self):
        self.assertIsNone(self.rules.index_kind("Bash", {"command": "echo x > /dev/null"}))


V1_REGISTERED = {  # PROTOCOL v2.1 §9.2, commit 676a346e; F4-v1 ran with these bytes on 2026-12-13
    "f4-v1/f0_extract.py": "d6fbe56a445c4c1dc99a2a736087dcc5f3492089e4a24a5ba6ce93f5aa257f99",
    "f4-v1/f0_record.schema.json": "928f94047f8948cbacb9b16d90e4c1bcf1c859d9c672a45a5091ac079ef5bde6",
    "f4-v1/f0_rules.json": "41b722d91de9a082a87cda74e07b99b4d94ca58a633802122729499828c6437c",
}


class RegistrationLockTest(unittest.TestCase):
    """PROTOCOL.md §9.2 registers F4-v1 and F4-v2 separately; each row must match its file."""

    def setUp(self):
        with open(os.path.join(PKG, "PROTOCOL.md"), encoding="utf-8") as fh:
            self.text = fh.read()

    def registered(self, name: str) -> str:
        found = re.findall(r"`" + re.escape(name) + r"`[^\n|]*\|\s*`([0-9a-f]{64})`", self.text)
        self.assertEqual(len(found), 1, f"{name} must be registered exactly once in PROTOCOL.md")
        return found[0]

    def test_f4_v1_frozen_copy_keeps_its_registration(self):
        for name, digest in V1_REGISTERED.items():
            self.assertEqual(self.registered(name), digest, name)
            self.assertEqual(f0_extract.sha256_file(os.path.join(PKG, name)), digest, name)

    def test_f4_v2_registered_hashes_match_files(self):
        for name in ("f0_extract.py", "f0_record.schema.json", "f0_rules.json"):
            self.assertEqual(self.registered(name), f0_extract.sha256_file(os.path.join(PKG, name)), name)


if __name__ == "__main__":
    unittest.main()
