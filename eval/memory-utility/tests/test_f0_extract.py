"""Tests for f0_extract.py (PROTOCOL.md v2.1 §2-§4, §8, §9 lock). Standard library only.

Every fixture carries the sentinel in prompts, queries, commands, results, tool errors, working
directories, instruction blocks and MCP log lines; every output, log line and error is scanned.

    python3 -m unittest discover -s eval/memory-utility/tests -v
"""
from __future__ import annotations

import hashlib
import json
import os
import re
import stat
import subprocess
import sys
import tempfile
import unittest
from datetime import datetime, timedelta, timezone

HERE = os.path.dirname(os.path.abspath(__file__))
PKG = os.path.dirname(HERE)
SCRIPT = os.path.join(PKG, "f0_extract.py")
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

    def run(self, *extra, period="comparator", copy=False, run_time=RUN, data=None):
        with open(os.path.join(self.mcp, "log.jsonl"), "w") as fh:
            for rec in self.mcp_lines:
                fh.write(json.dumps(rec) + "\n")
        args = [sys.executable, "-I", SCRIPT, "extract", "--period", period, "--data-dir", data or self.data,
                "--projects-root", self.root, "--mcp-glob", os.path.join(self.mcp, "*.jsonl"),
                "--settings", self.settings, "--run-time", run_time, *extra]
        if copy:
            args += ["--copy-to", self.copy]
        return subprocess.run(args, capture_output=True, text=True)

    def records(self):
        files = [f for f in os.listdir(self.data) if f.endswith(".jsonl")]
        assert len(files) == 1, files
        with open(os.path.join(self.data, files[0])) as fh:
            return {r["session_id"]: r for r in map(json.loads, fh)}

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
        self.assertIs(schema["additionalProperties"], False)
        for key, sub in schema["properties"].items():
            types = sub["type"] if isinstance(sub["type"], list) else [sub["type"]]
            if "string" in types:
                self.assertTrue("enum" in sub or "pattern" in sub, key)

    def test_schema_errors_never_carry_the_value(self):
        schema = f0_extract.load_json(f0_extract.SCHEMA_PATH)
        rec = {k: None for k in schema["required"]}
        rec[SENTINEL] = SENTINEL
        with self.assertRaises(f0_extract.SchemaError) as ctx:
            f0_extract.validate(rec, schema)
        self.assertNotIn(SENTINEL, str(ctx.exception))
        rec.pop(SENTINEL)
        rec.update(schema_version="f0-record.v1", record_kind="session", session_id=sid(1),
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


class RegistrationLockTest(unittest.TestCase):
    """PROTOCOL.md §9 registers the sha256 of the extractor, schema and rules before extraction."""

    def test_registered_hashes_match_files(self):
        with open(os.path.join(PKG, "PROTOCOL.md"), encoding="utf-8") as fh:
            text = fh.read()
        for name in ("f0_extract.py", "f0_record.schema.json", "f0_rules.json"):
            m = re.search(r"`" + re.escape(name) + r"`[^\n|]*\|\s*`([0-9a-f]{64})`", text)
            self.assertIsNotNone(m, f"{name} not registered in PROTOCOL.md")
            self.assertEqual(m.group(1), f0_extract.sha256_file(os.path.join(PKG, name)), name)


if __name__ == "__main__":
    unittest.main()
