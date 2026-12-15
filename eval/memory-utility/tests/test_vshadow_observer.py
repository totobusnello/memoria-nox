"""Tests for the V-shadow observer (PROTOCOL §7, §8; owner decision F6). Standard library only.

A fixture tree stands for the production host: briefs, the OpenClaw config, the claude-cli backend and
transcripts under the three roots, with the sentinel in every item, prompt, tool result and reply. A
fake `ssh` runs the program the observer sends, locally, on that tree. Proven here:

- the host program opens nothing for writing and makes no SQLite, process, network or file-system
  mutation call (audit hook: any such event fails the run);
- on the Mac, every file opened for writing is under the data directory or the copy directory;
- every record is in its closed schema; no sentinel reaches any written file, stdout or stderr;
- presence, change indicators, run classes, deduplication across roots, the 14-day window, the
  automatic stop, a failed ssh, the second copy and the launchd install.

    python3 -m unittest discover -s eval/memory-utility/tests -v
"""
from __future__ import annotations

import json
import os
import plistlib
import re
import subprocess
import sys
import tempfile
import textwrap
import unittest
from datetime import datetime, timezone

HERE = os.path.dirname(os.path.abspath(__file__))
PKG = os.path.dirname(HERE)
sys.path.insert(0, PKG)
import vshadow_observer as vo  # noqa: E402

SENTINEL = "SENTINEL-VSHADOW-c41e"
SCRIPT = os.path.join(PKG, "vshadow_observer.py")


def read(path: str) -> str:
    with open(path, encoding="utf-8") as fh:
        return fh.read()


def ts(s: str) -> float:
    return datetime.strptime(s, "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=timezone.utc).timestamp()


def brief_text(generated: str, items: list) -> str:
    head = ("<!-- AUTO-GERADO por nox-mem-brief-refresh.sh (cron */15) — NÃO EDITAR.\n"
            "     Session Priming Loop F3 — brief por salience do nox-mem.\n"
            "     Detalhe de qualquer item: nox_mem_search por id/título. -->\n\n")
    lines = [f"# nox-mem brief — scope=global agent=x — {generated} — {len(items)} items"]
    lines += [f"[decision|pain 0.{i}|{age}d] {SENTINEL} title {i} — {SENTINEL} one liner {i} (chk {100 + i})"
              for i, age in items]
    return head + "\n".join(lines) + "\n"


def jl(*recs) -> str:
    return "".join(json.dumps(r) + "\n" for r in recs)


def user(sid, text, t="2026-12-14T10:00:00.000Z", **kw):
    return {"type": "user", "sessionId": sid, "timestamp": t, "message": {"role": "user", "content": text}, **kw}


def asst(sid, rid, t, usage=None, **kw):
    return {"type": "assistant", "sessionId": sid, "requestId": rid, "timestamp": t,
            "message": {"id": "msg_" + rid, "content": [{"type": "text", "text": SENTINEL + " reply"}],
                        "usage": usage or {}}, **kw}


class Fixture:
    def __init__(self, tmp: str, hook=True):
        self.tmp = tmp
        self.host = os.path.join(tmp, "host")
        self.data = os.path.join(tmp, "data")
        self.copy = os.path.join(tmp, "copy")
        self.bin = os.path.join(tmp, "bin")
        os.makedirs(self.bin)
        self.ssh_log = os.path.join(tmp, "ssh-calls.log")
        self.lctl_log = os.path.join(tmp, "launchctl.log")
        ws = self.w("root/.openclaw/workspace")
        for a in vo.AGENTS:
            if a == "lex":
                continue  # one agent without a brief file
            d = os.path.join(ws, "brief") if a == "main" else os.path.join(ws, "agents", a, "brief")
            os.makedirs(d, exist_ok=True)
        self.set_brief("2026-12-14T09:52:00.000Z", [(1, 3), (2, 5)], "2026-12-14T09:52:00Z")
        cfg = {"hooks": {"internal": {"entries": {"bootstrap-extra-files": {"enabled": hook, "paths": ["brief/MEMORY.md"]}}}},
               "channels": {"x": {"systemPrompt": SENTINEL}}}
        self.put("root/.openclaw/openclaw.json", json.dumps(cfg))
        self.put("usr/lib/node_modules/openclaw/dist/cli-backend-abc.mjs",
                 'x = { systemPromptFileArg: "--append-system-prompt-file", systemPromptWhen: "always" };')
        sid, sid2 = "11111111-1111-4111-8111-111111111111", "22222222-2222-4222-8222-222222222222"
        u = lambda i, cw, cr, o: {"input_tokens": i, "cache_creation_input_tokens": cw, "cache_read_input_tokens": cr, "output_tokens": o}
        nox = jl(
            {"type": "queue-operation", "sessionId": sid},
            user(sid, f"[cron:abc daily] {SENTINEL} do it"),
            asst(sid, "r1", "2026-12-14T10:05:00.000Z", u(10, 2000, 0, 5)),
            asst(sid, "r1", "2026-12-14T10:05:01.000Z", u(10, 2000, 0, 40)),
            user(sid, [{"type": "tool_result", "content": f"{SENTINEL} tool output"}], isMeta=False),
            user(sid, f"[MESSAGE FROM NON-USER SOURCE - NOT USER INPUT]\n{SENTINEL} read HEARTBEAT.md", isMeta=True),
            asst(sid, "r2", "2026-12-14T10:10:00.000Z", u(3, 100, 9000, 7)),
            asst(sid, "rS", "2026-12-14T10:11:00.000Z", u(1, 1, 1, 1), isSidechain=True),
            user(sid, f"[Sun 2026-12-14 08:30 GMT-3] {SENTINEL} human asks"),
            asst(sid, "r3", "2026-12-14T11:30:00.000Z", u(4, 0, 8000, 9)),
            user(sid, f"[MESSAGE FROM NON-USER SOURCE - NOT USER INPUT]\n{SENTINEL} exec done", isMeta=True),
            asst(sid, "r4", "2026-12-14T10:12:00.000Z", u(1, 0, 0, 1)),
            user(sid, f"{SENTINEL} plain prompt"),
            asst(sid, "r5", "2026-12-15T10:00:00.000Z", u(1, 0, 0, 1)),
        ) + "{not json " + SENTINEL + "\n"
        self.put(f"root/.claude/projects/-root--openclaw-workspace-agents-nox/{sid}.jsonl", nox)
        self.put(f"var/lib/nox-mem/action-archive/-root--openclaw-workspace-agents-nox/{sid}.jsonl", nox)
        self.put(f"root/.claude-nuvini-team/projects/-root--openclaw-workspace/{sid2}.jsonl",
                 jl(asst(sid2, "m1", "2026-12-14T10:06:00.000Z", u(2, 0, 0, 2))))
        self.put(f"root/.claude/projects/-tmp/{sid2}.jsonl", jl(asst(sid2, "t1", "2026-12-14T10:06:00.000Z")))
        self.put(f"root/.claude/projects/-root--openclaw-workspace-agents-nox/{sid}/subagents/a.jsonl",
                 jl(asst(sid, "sub", "2026-12-14T10:06:00.000Z")))
        self.fake_ssh = os.path.join(self.bin, "ssh")
        with open(self.fake_ssh, "w") as fh:
            fh.write(textwrap.dedent(f"""\
                #!{sys.executable} -B
                import os, subprocess, sys
                a = sys.argv[1:]
                with open({self.ssh_log!r}, "a") as fh:
                    fh.write("call\\n")
                if os.environ.get("FAKE_SSH_FAIL"):
                    sys.exit(255)
                while a and a[0] == "-o":
                    a = a[2:]
                host, cmd = a[0], a[1]
                assert "python3 -I -B -" in cmd, "the host python must run with -B"
                cmd = cmd.replace("python3 -I -B -", {sys.executable!r} + " -I -B -")
                sys.exit(subprocess.run(["sh", "-c", cmd], stdin=sys.stdin).returncode)
                """))
        os.chmod(self.fake_ssh, 0o755)
        self.fake_lctl = os.path.join(self.bin, "launchctl")
        with open(self.fake_lctl, "w") as fh:
            fh.write(f"#!/bin/sh\necho \"$@\" >> {self.lctl_log}\n")
        os.chmod(self.fake_lctl, 0o755)

    def w(self, rel):
        return os.path.join(self.host, rel)

    def put(self, rel, text):
        p = self.w(rel)
        os.makedirs(os.path.dirname(p), exist_ok=True)
        with open(p, "w", encoding="utf-8") as fh:
            fh.write(text)

    def set_brief(self, generated, items, mtime):
        for a in vo.AGENTS:
            if a == "lex":
                continue
            rel = "root/.openclaw/workspace/" + ("brief/MEMORY.md" if a == "main" else f"agents/{a}/brief/MEMORY.md")
            self.put(rel, brief_text(generated, items))
            os.utime(self.w(rel), (ts(mtime), ts(mtime)))
        for d in ("root/.claude/projects", "var/lib/nox-mem/action-archive", "root/.claude-nuvini-team/projects"):
            for dp, _, fs in os.walk(self.w(d)):
                for f in fs:
                    os.utime(os.path.join(dp, f), (ts("2026-12-15T12:00:00Z"),) * 2)

    def run(self, now, extra_env=None, audit=True, command="tick"):
        """Run the observer in a subprocess with an audit hook: a write-mode open outside the data and
        copy directories, or any SQLite connection, makes it exit 97."""
        wrapper = textwrap.dedent(f"""\
            import os, sys
            ALLOWED = (os.path.realpath({self.data!r}), os.path.realpath({self.copy!r}), os.path.realpath({self.tmp!r} + "/home"))
            W = os.O_WRONLY | os.O_RDWR | os.O_CREAT | os.O_APPEND | os.O_TRUNC
            def hook(ev, args):
                if ev == "sqlite3.connect":
                    os._exit(97)
                if ev == "open" and {audit!r}:
                    path, mode, flags = args
                    wr = (isinstance(mode, str) and any(c in mode for c in "wax+")) or (isinstance(flags, int) and flags & W)
                    if wr and isinstance(path, str):
                        rp = os.path.realpath(path)
                        if not any(rp == a or rp.startswith(a + os.sep) for a in ALLOWED):
                            sys.stderr.write("WRITE-OUTSIDE\\n"); os._exit(97)
            sys.addaudithook(hook)
            sys.path.insert(0, {PKG!r})
            import vshadow_observer
            sys.exit(vshadow_observer.main(sys.argv[1:]))
            """)
        env = dict(os.environ, HOME=os.path.join(self.tmp, "home"), **(extra_env or {}))
        env.pop("NOX_VSHADOW_HOST", None)
        args = [sys.executable, "-I", "-B", "-c", wrapper, command, "--data-dir", self.data, "--copy-dir", self.copy,
                "--host", "fakehost", "--ssh", self.fake_ssh, "--launchctl", self.fake_lctl,
                "--host-root", self.host, "--now", now]
        if command == "install":
            args = args[:-2]
        p = subprocess.run(args, capture_output=True, text=True, env=env)
        self.outputs = getattr(self, "outputs", []) + [p.stdout, p.stderr]
        return p

    def written(self):
        out = []
        for base in (self.data, self.copy, os.path.join(self.tmp, "home")):
            for dp, _, fs in os.walk(base):
                out += [os.path.join(dp, f) for f in fs]
        return out

    def ssh_calls(self):
        return len(read(self.ssh_log).splitlines()) if os.path.exists(self.ssh_log) else 0


class RemoteReadOnly(unittest.TestCase):
    """The program sent to the host, run on the fixture tree under an audit hook."""

    def run_remote(self, root, *args):
        wrapper = textwrap.dedent("""\
            import os, sys
            W = os.O_WRONLY | os.O_RDWR | os.O_CREAT | os.O_APPEND | os.O_TRUNC
            BAD = {"sqlite3.connect", "subprocess.Popen", "os.system", "os.remove", "os.rename", "os.mkdir",
                   "os.rmdir", "os.chmod", "os.chown", "os.utime", "os.truncate", "os.link", "os.symlink",
                   "shutil.copyfile", "shutil.move", "shutil.rmtree", "socket.connect", "os.exec", "os.posix_spawn",
                   "os.fork", "urllib.Request"}
            def hook(ev, a):
                if ev in BAD:
                    sys.stderr.write("BAD " + ev + "\\n"); os._exit(98)
                if ev == "open":
                    mode, flags = a[1], a[2]
                    if (isinstance(mode, str) and any(c in mode for c in "wax+")) or (isinstance(flags, int) and flags & W):
                        sys.stderr.write("WRITE\\n"); os._exit(98)
            src = sys.stdin.read()
            sys.argv = ["-"] + sys.argv[1:]
            sys.addaudithook(hook)
            exec(compile(src, "<remote>", "exec"), {"__name__": "__main__"})
            """)
        mode, rest = args[0], list(args[1:])
        return subprocess.run([sys.executable, "-I", "-B", "-c", wrapper, mode, root, *rest],
                              input=vo.REMOTE, capture_output=True, text=True)

    def test_brief_and_runs_open_nothing_for_writing(self):
        with tempfile.TemporaryDirectory() as tmp:
            fx = Fixture(tmp)
            b = self.run_remote(fx.host, "brief")
            self.assertEqual(b.returncode, 0, b.stderr)
            rows = [json.loads(l) for l in b.stdout.splitlines()]
            self.assertEqual({r["agent"] for r in rows}, set(vo.AGENTS))
            self.assertEqual([r["present"] for r in rows if r["agent"] == "lex"], [False])
            self.assertEqual({r["items"] for r in rows if r["present"]}, {2})
            r = self.run_remote(fx.host, "runs", str(int(ts("2026-12-14T00:00:00Z"))), str(int(ts("2026-12-15T00:00:00Z"))))
            self.assertEqual(r.returncode, 0, r.stderr)
            rows = [json.loads(l) for l in r.stdout.splitlines()]
            for out in (b.stdout, r.stdout, b.stderr, r.stderr):
                self.assertNotIn(SENTINEL, out)
            allowed = {"agent", "ts", "cls", "in", "cw", "cr", "out", "records", "copies"}
            for row in rows[:-1]:
                self.assertEqual(set(row), allowed)
            self.assertEqual(set(rows[-1]), {"summary", "files", "unparsable", "requests", "hook", "appends"})

    def test_classify(self):
        ns = {}
        src = vo.REMOTE.split("if MODE ==")[0].replace("MODE, ROOT = sys.argv[1], sys.argv[2]", "MODE, ROOT = 'x', '/'")
        exec(compile(src, "<remote>", "exec"), ns)
        c = ns["classify"]
        self.assertEqual(c("[cron:abc job] go"), "scheduled")
        self.assertEqual(c("[MESSAGE FROM NON-USER SOURCE - NOT USER INPUT]\nread HEARTBEAT.md"), "heartbeat")
        self.assertEqual(c("[MESSAGE FROM NON-USER SOURCE - NOT USER INPUT]\nexec finished"), "other")
        self.assertEqual(c("  [Sun 2026-12-14 08:30 GMT-3] oi"), "human")
        self.assertEqual(c("plain"), "other")
        self.assertEqual(c("[System] HEARTBEAT"), "other")


class ObserverEndToEnd(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.fx = Fixture(self._tmp.name)

    def tearDown(self):
        self._tmp.cleanup()

    def tick(self, now, **kw):
        p = self.fx.run(now, **kw)
        self.assertNotEqual(p.returncode, 97, "wrote outside the data and copy directories, or opened SQLite")
        return p

    def runs(self, day):
        return vo.load_jsonl(os.path.join(self.fx.data, "vshadow", "runs", day + ".jsonl"))

    def scan_sentinel(self):
        for f in self.fx.written():
            with open(f, "rb") as fh:
                self.assertNotIn(SENTINEL.encode(), fh.read(), f)
            self.assertNotIn(SENTINEL, f)
        for out in self.fx.outputs:
            self.assertNotIn(SENTINEL, out)

    def test_full_cycle(self):
        fx = self.fx
        p = self.tick("2026-12-14T10:00:00Z")
        self.assertEqual(p.returncode, 0, p.stdout + p.stderr)
        self.assertEqual(p.stdout.strip(), "vshadow brief: pass, 7 agents observed")
        sched = json.loads(read(os.path.join(fx.data, "vshadow", "schedule.json")))
        self.assertEqual(sched, {"start": "2026-12-14T10:00:00Z", "end": "2026-12-28T10:00:00Z", "window_days": 14})
        # content changes at 10:07; then only the generation time and the ages change at 10:22
        fx.set_brief("2026-12-14T10:07:00.000Z", [(1, 3), (3, 1)], "2026-12-14T10:07:00Z")
        self.tick("2026-12-14T10:15:00Z")
        fx.set_brief("2026-12-14T10:22:00.000Z", [(1, 4), (3, 2)], "2026-12-14T10:22:00Z")
        self.tick("2026-12-14T10:30:00Z")
        obs = vo.load_jsonl(os.path.join(fx.data, "vshadow", "brief", "2026-12-14.jsonl"))
        nox = [o for o in obs if o["agent"] == "nox"]
        self.assertEqual([(o["changed_whole"], o["changed_content"]) for o in nox],
                         [(None, None), (True, True), (True, False)])
        self.assertTrue(all(vo.validate("observation", o) for o in obs))
        self.assertEqual([o["present"] for o in obs if o["agent"] == "lex"], [False, False, False])
        self.assertEqual(self.runs("2026-12-14"), [])  # not due before 00:30 of the next day
        p = self.tick("2026-12-15T00:31:00Z")
        self.assertIn("vshadow runs 2026-12-14: pass, 5 runs", p.stdout)
        runs = self.runs("2026-12-14")
        self.assertTrue(all(vo.validate("run", r) for r in runs))
        nox = [r for r in runs if r["agent"] == "nox"]
        self.assertEqual([r["run_class"] for r in nox], ["scheduled", "heartbeat", "other", "human"])
        r1, r2, r4, r3 = nox
        self.assertEqual((r1["presence"], r1["brief_items"], r1["records"], r1["copies"]), ("inferred", 2, 2, 2))
        self.assertEqual((r1["output_tokens"], r1["cache_creation_tokens"]), (40, 2000))
        self.assertEqual((r1["changed_whole"], r1["changed_content"]), (None, None))
        self.assertEqual((r2["presence"], r2["changed_whole"], r2["changed_content"]), ("inferred", True, True))
        self.assertEqual(r2["brief_tokens_approx"], (r2["brief_chars"] + 2) // 4)
        self.assertEqual((r4["changed_whole"], r4["changed_content"]), (False, False))
        self.assertEqual((r3["presence"], r3["brief_chars"], r3["changed_whole"]), ("unknown", None, None))
        main = [r for r in runs if r["agent"] == "main"]
        self.assertEqual([(r["run_class"], r["presence"]) for r in main], [("unclassified", "inferred")])
        self.assertEqual(len(runs), 5)  # nox r1 r2 r4 r3 + main m1; sidechain, subagents, -tmp and the next day out
        summary = json.loads(read(os.path.join(fx.data, "vshadow", "runs", "2026-12-14.summary.json")))
        vo.validate("summary", summary)
        self.assertEqual((summary["requests"], summary["duplicate_keys"], summary["multi_record"]), (len(runs), 4, 1))
        self.assertEqual((summary["unparsable_lines"], summary["hook_enabled"], summary["platform_appends"]), (2, True, True))
        self.assertIsNone(summary["expected_runs"])
        for rel in ("runs/2026-12-14.jsonl", "runs/2026-12-14.summary.json", "brief/2026-12-14.jsonl"):
            a, b = os.path.join(fx.data, "vshadow", rel), os.path.join(fx.copy, "vshadow", rel)
            self.assertEqual(vo.sha256_file(a), vo.sha256_file(b))
        for f in fx.written():
            if f.startswith((fx.data + os.sep, fx.copy + os.sep)):
                self.assertEqual(os.stat(f).st_mode & 0o777, 0o600, f)
            self.assertFalse(f.endswith(".tmp"), f)
        for dp, _, _ in os.walk(os.path.join(fx.data, "vshadow")):
            self.assertEqual(os.stat(dp).st_mode & 0o777, 0o700, dp)
        # the window ends: one tick after end + 30 min collects every remaining day, closes and unloads
        p = self.tick("2026-12-29T00:31:00Z")
        self.assertIn("window closed after 15 days", p.stdout)
        self.assertTrue(os.path.exists(os.path.join(fx.data, "vshadow", "closed.json")))
        self.assertIn("bootout", read(fx.lctl_log))
        self.assertFalse(os.path.exists(os.path.join(fx.data, "vshadow", "brief", "2026-12-29.jsonl")))
        calls = fx.ssh_calls()
        p = self.tick("2026-12-29T00:46:00Z")
        self.assertEqual(p.stdout.strip(), "vshadow: closed")
        self.assertEqual(fx.ssh_calls(), calls, "a closed observer must not reach the host")
        receipts = []
        for dp, _, fs in os.walk(os.path.join(fx.data, "vshadow", "receipts")):
            for f in fs:
                receipts += vo.load_jsonl(os.path.join(dp, f))
        self.assertTrue(all(vo.validate("receipt", r) for r in receipts))
        self.assertEqual(sum(1 for r in receipts if r["kind"] == "runs" and r["result"] == "pass"), 15)
        self.scan_sentinel()

    def test_platform_not_appending_makes_presence_unknown(self):
        d = os.path.join(self._tmp.name, "nohook")
        os.makedirs(d)
        self.fx = Fixture(d, hook=False)
        self.tick("2026-12-14T10:00:00Z")
        self.tick("2026-12-15T00:31:00Z")
        runs = self.runs("2026-12-14")
        self.assertTrue(runs)
        self.assertEqual({r["presence"] for r in runs}, {"unknown"})
        self.scan_sentinel()

    def test_failed_ssh_writes_a_fail_receipt_and_no_observation(self):
        p = self.tick("2026-12-14T10:00:00Z", extra_env={"FAKE_SSH_FAIL": "1"})
        self.assertEqual(p.returncode, 1)
        self.assertEqual(p.stdout.strip(), "vshadow brief: fail (ssh)")
        self.assertFalse(os.path.exists(os.path.join(self.fx.data, "vshadow", "brief", "2026-12-14.jsonl")))
        rec = vo.load_jsonl(os.path.join(self.fx.data, "vshadow", "receipts", "2026-12-14.jsonl"))
        self.assertEqual([(r["kind"], r["result"], r["stage"]) for r in rec], [("brief", "fail", "ssh")])

    def test_key_with_open_mode_is_refused(self):
        os.makedirs(self.fx.data, mode=0o700)
        k = os.path.join(self.fx.data, vo.KEY_FILE)
        with open(k, "wb") as fh:
            fh.write(os.urandom(32))
        os.chmod(k, 0o644)
        p = self.tick("2026-12-14T10:00:00Z")
        self.assertEqual(p.returncode, 3)
        self.assertEqual(self.fx.ssh_calls(), 0)

    def test_install_writes_plist_outside_the_repo_and_loads_it(self):
        p = self.fx.run("", command="install", audit=False)
        self.assertEqual(p.returncode, 0, p.stdout + p.stderr)
        plist = os.path.join(self.fx.tmp, "home", "Library", "LaunchAgents", vo.LABEL + ".plist")
        with open(plist, "rb") as fh:
            pl = plistlib.load(fh)
        self.assertEqual(pl["StartInterval"], 900)
        self.assertEqual(pl["Umask"], 0o077)
        self.assertEqual(pl["EnvironmentVariables"]["PATH"], "/usr/bin:/bin:/usr/sbin:/sbin")
        self.assertEqual(pl["ProgramArguments"][:4], ["/usr/bin/python3", "-I", "-B", os.path.join(self.fx.data, "vshadow", "bin", "vshadow_observer.py")])
        self.assertEqual(vo.sha256_file(pl["ProgramArguments"][3]), vo.sha256_file(SCRIPT))
        self.assertIn("bootstrap", read(self.fx.lctl_log))


class StaticRules(unittest.TestCase):
    def test_no_homebrew_timeout_and_no_sqlite(self):
        src = read(SCRIPT)
        self.assertNotIn("import sqlite3", src)
        self.assertNotIn('"timeout"', src)
        self.assertNotIn("/opt/homebrew", src)
        self.assertIsNone(re.search(r"\b\d{1,3}(?:\.\d{1,3}){3}\b", src), "no address in the code")

    def test_every_string_field_has_an_enum_or_a_pattern(self):
        rec = {"day": "2026-12-14", "agent": "nox", "run_class": "heartbeat", "presence": "inferred",
               "brief_chars": 1, "brief_bytes": 1, "brief_items": 1, "brief_tokens_approx": 1,
               "changed_whole": True, "changed_content": False, "input_tokens": 1, "cache_creation_tokens": 1,
               "cache_read_tokens": 1, "output_tokens": 1, "records": 1, "copies": 1}
        vo.validate("run", rec)
        for k in ("day", "agent", "run_class", "presence"):
            with self.assertRaises(vo.SchemaError) as cm:
                vo.validate("run", dict(rec, **{k: SENTINEL}))
            self.assertNotIn(SENTINEL, str(cm.exception))
        with self.assertRaises(vo.SchemaError):
            vo.validate("run", dict(rec, query=SENTINEL))
        with self.assertRaises(vo.SchemaError):
            vo.validate("observation", {"t": "2026-12-14T10:00:00Z"})


if __name__ == "__main__":
    unittest.main()
