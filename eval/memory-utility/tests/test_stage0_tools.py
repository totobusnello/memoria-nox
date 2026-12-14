"""Tests for the stage-0 tools (FEASIBILITY §4; PROTOCOL §3, §5 "Where", §8). Standard library only.

Every fixture carries the sentinel in prompts, commands, file paths, working directories, instruction
blocks, MCP log lines and host names. Every file a tool writes, its stdout and its stderr are scanned:
a tool that writes text from a source fails here. The viewer runs end to end inside a pseudo-terminal.

    python3 -m unittest discover -s eval/memory-utility/tests -v
"""
from __future__ import annotations

import hashlib
import io
import json
import os
import select
import stat
import subprocess
import sys
import tempfile
import time
import unittest
from datetime import datetime, timedelta, timezone

HERE = os.path.dirname(os.path.abspath(__file__))
PKG = os.path.dirname(HERE)
sys.path.insert(0, PKG)
import f0_extract  # noqa: E402
import stage0_checks  # noqa: E402
import stage0_pilot  # noqa: E402
import stage0_pilot_export  # noqa: E402
import trace_preflight  # noqa: E402

PILOT = os.path.join(PKG, "stage0_pilot.py")
EXPORT = os.path.join(PKG, "stage0_pilot_export.py")
PREFLIGHT = os.path.join(PKG, "trace_preflight.py")
CHECKS = os.path.join(PKG, "stage0_checks.py")

SENTINEL = "SENTINEL-5d1e88b0"
T2_BLOCK = "## nox-mem\n" + (SENTINEL + " ") * 97 + "y" * (1750 - 18 * 97)
assert len(T2_BLOCK) == 1761
T2_DIGEST = hashlib.sha256(T2_BLOCK.encode()).hexdigest()
COMP = datetime(2026, 11, 20, 12, 0, 0, tzinfo=timezone.utc)   # comparator period
PRECOMP = datetime(2026, 11, 16, 12, 0, 0, tzinfo=timezone.utc)  # before the comparator: feeds no reading
PRELOSS = datetime(2026, 11, 10, 12, 0, 0, tzinfo=timezone.utc)  # digest source window
WINDOW = datetime(2026, 12, 13, 15, 0, 0, tzinfo=timezone.utc)   # window
RULES = f0_extract.Rules(f0_extract.load_json(f0_extract.RULES_PATH))
CLEAN_ENV = {k: v for k, v in os.environ.items()
             if k not in ("CLAUDECODE", "CLAUDE_CODE_SESSION_ID", "CI", "CLAUDE_CODE_ENTRYPOINT")}


def iso(dt: datetime) -> str:
    return dt.strftime("%Y-%m-%dT%H:%M:%S.") + f"{dt.microsecond // 1000:03d}Z"


def sid(n: int) -> str:
    return f"{n:08x}-0000-4000-8000-000000000000"


class Transcript:
    def __init__(self, session: str, start: datetime, cwd: str = f"/Users/x/{SENTINEL}/repo"):
        self.session, self.start, self.cwd, self.lines, self.n = session, start, cwd, [], 0

    def rec(self, minute: float, kind: str, **extra) -> dict:
        self.n += 1
        r = {"type": kind, "sessionId": self.session, "uuid": f"{self.session}-{self.n}",
             "timestamp": iso(self.start + timedelta(minutes=minute)), "cwd": self.cwd,
             "entrypoint": "cli", "version": "2.9.1", "isSidechain": False}
        r.update(extra)
        self.lines.append(r)
        return r

    def prompt(self, m, text=f"please {SENTINEL}", **kw):
        return self.rec(m, "user", message={"role": "user", "content": text}, **kw)

    def use(self, m, tool_id, name, tool_input):
        return self.rec(m, "assistant", message={"id": f"msg-{tool_id}", "role": "assistant", "content": [
            {"type": "tool_use", "id": tool_id, "name": name, "input": tool_input}]})

    def delta(self, m, block):
        return self.rec(m, "attachment", attachment={"type": "mcp_instructions_delta", "addedNames": ["nox-mem"],
                                                     "addedBlocks": [block], "removedNames": []})

    def write(self, root: str) -> str:
        d = os.path.join(root, "-Users-x-repo")
        os.makedirs(d, exist_ok=True)
        path = os.path.join(d, self.session + ".jsonl")
        with open(path, "w") as fh:
            for r in self.lines:
                fh.write(json.dumps(r) + "\n")
        return path


def owner_session(n: int, root: str, start: datetime = COMP, mutate_at: int | None = 3) -> str:
    """Shown actions: 1 a Read; 2 a Bash command, a git commit (which only the broad decision would take)
    or, when `mutate_at` is None, a listing; 3 the Edit, the primary index decision (Amendment 2)."""
    t = Transcript(sid(n), start + timedelta(minutes=n))
    t.prompt(0, f"\x1b]0;{SENTINEL}\x07typed {SENTINEL} \x1b[31mred\x1b[0m", promptSource="typed")
    t.use(1, f"r{n}", "Read", {"file_path": f"/Users/x/{SENTINEL}.md"})
    t.use(2, f"s{n}", "mcp__nox-mem__nox_mem_search", {"query": SENTINEL})
    if mutate_at is not None:
        t.use(mutate_at, f"b{n}", "Bash", {"command": f"git commit -m {SENTINEL}"})
    else:
        t.use(3, f"b{n}", "Bash", {"command": f"ls -la /Users/x/{SENTINEL}"})
    t.use(5, f"e{n}", "Edit", {"file_path": f"/Users/x/{SENTINEL}.py", "old_string": SENTINEL, "new_string": "x"})
    t.write(root)
    return sid(n)


def worker_session(n: int, root: str) -> str:
    t = Transcript(sid(n), COMP + timedelta(minutes=n))
    t.prompt(0, f"<teammate-message>{SENTINEL}</teammate-message>", agentName="w", promptSource="sdk")
    t.use(1, f"b{n}", "Bash", {"command": f"rm /tmp/{SENTINEL}"})
    t.write(root)
    return sid(n)


def read_json(path: str):
    with open(path) as fh:
        return json.load(fh)


def read_text(path: str) -> str:
    with open(path) as fh:
        return fh.read()


def scan_tree(root: str) -> list:
    hits = []
    for d, _dirs, files in os.walk(root):
        for f in files:
            with open(os.path.join(d, f), "rb") as fh:
                if SENTINEL.encode() in fh.read():
                    hits.append(os.path.join(d, f))
    return hits


def modes_private(test, root: str) -> None:
    for d, dirs, files in os.walk(root):
        test.assertEqual(stat.S_IMODE(os.stat(d).st_mode), 0o700, d)
        for f in files:
            test.assertEqual(stat.S_IMODE(os.stat(os.path.join(d, f)).st_mode), 0o600, f)


def run_in_pty(argv: list, answers: str, env: dict, timeout: float = 120) -> tuple:
    """Run argv with stdin/stdout/stderr on a pseudo-terminal; type `answers`; return (rc, screen bytes)."""
    import pty
    master, slave = pty.openpty()
    proc = subprocess.Popen(argv, stdin=slave, stdout=slave, stderr=slave, env=env, close_fds=True)
    os.close(slave)
    out, sent, deadline = b"", False, time.time() + timeout
    while time.time() < deadline:
        r, _, _ = select.select([master], [], [], 0.2)
        if r:
            try:
                chunk = os.read(master, 65536)
            except OSError:
                break
            if not chunk:
                break
            out += chunk
            if not sent and b"Resposta" in out:
                os.write(master, answers.encode())
                sent = True
        elif proc.poll() is not None:
            break
    proc.wait(timeout=10)
    os.close(master)
    return proc.returncode, out


# ── exporter ─────────────────────────────────────────────────────────────────────────────

class ExporterTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.data = os.path.join(self.tmp.name, "data")

    def tearDown(self):
        self.tmp.cleanup()

    def run_export(self, cmd, lines):
        payload = "".join((x if isinstance(x, str) else json.dumps(x)) + "\n" for x in lines)
        return subprocess.run([sys.executable, "-I", EXPORT, cmd, "--data-dir", self.data],
                              input=payload, capture_output=True, text=True)

    def strata_payload(self, agree=20, label_value=None):
        header = {"kind": "header", "check": "strata", "run_utc": "2026-12-14T12:00:00Z", "pool_total": 50,
                  "pool_owner": 30, "pool_rest": 20, "drawn": 20}
        labels = []
        for i in range(20):
            c = "owner" if i < 10 else "worker"
            lab = c if i < agree else ("unsure" if c == "owner" else "owner")
            labels.append({"kind": "label", "classifier": c, "label": label_value or lab})
        return [header] + labels + [{"kind": "end", "labelled": 20}]

    def test_pilot_ids_union_sorted_private(self):
        p = self.run_export("pilot-ids", [{"session_id": sid(3)}, {"session_id": sid(1)}])
        self.assertEqual(p.returncode, 0, p.stderr)
        p = self.run_export("pilot-ids", [{"session_id": sid(2)}, {"session_id": sid(1)}])
        self.assertEqual(p.returncode, 0, p.stderr)
        with open(os.path.join(self.data, "pilot-ids.txt")) as fh:
            self.assertEqual(fh.read().split(), [sid(1), sid(2), sid(3)])
        modes_private(self, self.data)

    def test_round_ids_written_once_and_never_changed(self):
        ids = [{"session_id": sid(i)} for i in range(20)]
        p = subprocess.run([sys.executable, "-I", EXPORT, "pilot-ids", "--data-dir", self.data, "--round", "1"],
                           input="".join(json.dumps(x) + "\n" for x in ids), capture_output=True, text=True)
        self.assertEqual(p.returncode, 0, p.stderr)
        rpath = os.path.join(self.data, "stage0", "recheck-01-ids.txt")
        self.assertEqual(read_text(rpath).split(), sorted(sid(i) for i in range(20)))
        again = subprocess.run([sys.executable, "-I", EXPORT, "pilot-ids", "--data-dir", self.data, "--round", "1"],
                               input="".join(json.dumps(x) + "\n" for x in reversed(ids)), capture_output=True,
                               text=True)
        self.assertEqual(again.returncode, 0, again.stderr)
        other = ids[:19] + [{"session_id": sid(99)}]
        p = subprocess.run([sys.executable, "-I", EXPORT, "pilot-ids", "--data-dir", self.data, "--round", "1"],
                           input="".join(json.dumps(x) + "\n" for x in other), capture_output=True, text=True)
        self.assertEqual(p.returncode, 3)
        self.assertNotIn(sid(99), read_text(os.path.join(self.data, "pilot-ids.txt")))
        short = subprocess.run([sys.executable, "-I", EXPORT, "pilot-ids", "--data-dir", self.data, "--round", "2"],
                               input=json.dumps(ids[0]) + "\n", capture_output=True, text=True)
        self.assertEqual(short.returncode, 3)
        modes_private(self, self.data)

    def test_pilot_ids_refuse_text(self):
        p = self.run_export("pilot-ids", [{"session_id": SENTINEL}])
        self.assertEqual(p.returncode, 3)
        self.assertNotIn(SENTINEL, p.stdout + p.stderr)
        self.assertFalse(os.path.exists(self.data))

    def test_counts_pass_and_fail(self):
        for agree, want in ((20, "pass"), (19, "pass"), (18, "fail")):
            p = self.run_export("counts", self.strata_payload(agree))
            self.assertEqual(p.returncode, 0, p.stderr)
            files = sorted(os.listdir(os.path.join(self.data, "stage0")))
            with open(os.path.join(self.data, "stage0", files[-1])) as fh:
                out = json.load(fh)
            self.assertEqual((out["agree"], out["result"]), (agree, want))
            os.remove(os.path.join(self.data, "stage0", files[-1]))
        modes_private(self, self.data)

    def test_counts_refuse_text_extra_key_incomplete(self):
        bad_label = self.strata_payload(label_value=SENTINEL)
        extra = self.strata_payload()
        extra[3]["note"] = SENTINEL
        short = self.strata_payload()
        del short[5]
        short[-1]["labelled"] = 19
        raw = self.strata_payload()
        raw[2] = SENTINEL
        for payload in (bad_label, extra, short, raw):
            p = self.run_export("counts", payload)
            self.assertEqual(p.returncode, 3)
            self.assertNotIn(SENTINEL, p.stdout + p.stderr)
        self.assertFalse(os.path.exists(os.path.join(self.data, "stage0")))

    @staticmethod
    def index_header(**kw):
        h = {"kind": "header", "check": "index", "run_utc": "2026-12-14T12:00:00Z", "pool_total": 50,
             "pool_owner": 40, "pool_rest": 10, "drawn": 20, "draw": "recheck", "round": 1, "release": "F4-v3",
             "extractor_sha256": "a" * 64, "rules_sha256": "b" * 64, "schema_sha256": "c" * 64,
             "pool_no_reading_owner": 3, "pool_comparator_owner": 40, "drawn_from_no_reading": 3,
             "drawn_from_comparator": 17, "comparator_owner_remaining": 3}
        h.update(kw)
        return h

    @staticmethod
    def index_label(relation, **kw):
        lab = {"kind": "label", "classifier_kind": "bash_mutating", "relation": relation,
               "owner_pick": "bash:git_pull", "owner_pick_kind": "bash_mutating", "owner_pick_rule": "bash_rule_00",
               "classifier_pick": "mcp:ctx_execute", "classifier_rule": "mcp_token"}
        lab.update(kw)
        return lab

    def test_index_counts(self):
        rels = ["same"] * 15 + ["both_none"] * 3 + ["owner_earlier", "unsure"]
        labels = [self.index_label(r) for r in rels]
        labels[-1].update(owner_pick="unsure", owner_pick_kind="unsure", owner_pick_rule="unsure")
        labels[0].update(owner_pick="tool:Edit", owner_pick_kind="edit", owner_pick_rule="tool")
        p = self.run_export("counts", [self.index_header()] + labels + [{"kind": "end", "labelled": 20}])
        self.assertEqual(p.returncode, 0, p.stderr)
        self.assertIn("comparator owner sessions left for the reading: 3", p.stdout)
        f = os.listdir(os.path.join(self.data, "stage0"))[0]
        with open(os.path.join(self.data, "stage0", f)) as fh:
            out = json.load(fh)
        self.assertEqual((out["item"], out["agree"], out["unsure"], out["result"]), (6, 18, 1, "fail"))
        self.assertEqual((out["schema"], out["draw"], out["round"], out["release"]),
                         ("stage0-pilot-counts.v3", "recheck", 1, "F4-v3"))
        # counts privacy: no pick margin or joint cell below 3 is written; relations and kinds stay exact
        self.assertEqual(out["owner_pick"], {"bash:git_pull": 18, "tool:Edit": "<3", "unsure": "<3"})
        self.assertEqual(out["classifier_pick"], {"mcp:ctx_execute": 20})
        self.assertEqual(out["owner_pick_kind"]["bash_mutating"], 18)
        self.assertEqual(out["relations"]["owner_earlier"], 1)
        self.assertTrue(all(v >= 3 for v in out["pairs"].values()))
        self.assertEqual(sum(out["pairs"].values()) + out["pairs_suppressed_sessions"], 20)
        self.assertNotIn("owner_earlier | bash:git_pull | bash_mutating | bash_rule_00 | mcp:ctx_execute | mcp_token",
                         out["pairs"])
        self.assertEqual((out["drawn_from"], out["comparator_owner_remaining"]),
                         ({"no_reading": 3, "comparator": 17}, 3))
        modes_private(self, self.data)

    def test_index_counts_v4_keep_mcp_other(self):
        labels = [self.index_label("same", classifier_kind="edit", owner_pick="tool:Edit", owner_pick_kind="edit",
                                   owner_pick_rule="tool", classifier_pick="tool:Edit", classifier_rule="tool")
                  for _ in range(20)]
        labels[0].update(relation="owner_earlier", owner_pick="mcp:other", owner_pick_kind="not_counted",
                         owner_pick_rule="none")
        p = self.run_export("counts", [self.index_header(release="F4-v4", round=2)] + labels
                            + [{"kind": "end", "labelled": 20}])
        self.assertEqual(p.returncode, 0, p.stderr)
        self.assertIn("result: pass", p.stdout)

    def test_index_counts_refuse_text_in_categories_and_bad_header(self):
        end = [{"kind": "end", "labelled": 20}]
        good = [self.index_label("same") for _ in range(20)]
        cases = []
        for field in ("owner_pick", "classifier_pick"):
            for value in (SENTINEL, f"bash:{SENTINEL}", f"mcp:{SENTINEL}", "tool:Sentinel", "mcp:a b", "bash:git_x"):
                bad = [dict(x) for x in good]
                bad[4][field] = value
                cases.append([self.index_header()] + bad + end)
        for field in ("owner_pick_rule", "classifier_rule"):
            bad = [dict(x) for x in good]
            bad[2][field] = f"bash_rule_{SENTINEL}"
            cases.append([self.index_header()] + bad + end)
        cases.append([self.index_header(rules_sha256=SENTINEL)] + good + end)
        cases.append([self.index_header(release=SENTINEL)] + good + end)
        cases.append([self.index_header(drawn_from_comparator=16)] + good + end)
        cases.append([self.index_header(draw=SENTINEL)] + good + end)
        old_header = {k: v for k, v in self.index_header().items() if k not in ("draw", "round")}
        cases.append([old_header] + good + end)
        old_labels = [{"kind": "label", "classifier_kind": "edit", "relation": "same"} for _ in range(20)]
        cases.append([self.index_header()] + old_labels + end)
        # F4-v4 (Codex 4): a well-formed MCP short name is refused; only `mcp:other` is kept
        v4 = [self.index_label("same", classifier_kind="edit", owner_pick="tool:Edit", owner_pick_kind="edit",
                               owner_pick_rule="tool", classifier_pick="tool:Edit", classifier_rule="tool")
              for _ in range(20)]
        for field in ("owner_pick", "classifier_pick"):
            bad = [dict(x) for x in v4]
            bad[3][field] = "mcp:canary_name_7f3a"
            cases.append([self.index_header(release="F4-v4", round=2)] + bad + end)
        for payload in cases:
            p = self.run_export("counts", payload)
            self.assertEqual(p.returncode, 3, p.stderr)
            self.assertNotIn(SENTINEL, p.stdout + p.stderr)
        self.assertFalse(os.path.exists(os.path.join(self.data, "stage0")))


# ── viewer ───────────────────────────────────────────────────────────────────────────────

class ViewerUnitTests(unittest.TestCase):
    def test_refuses_claude_code_ci_and_non_tty(self):
        tty = type("T", (), {"isatty": lambda self: True})()
        for name in ("CLAUDECODE", "CLAUDE_CODE_SESSION_ID", "CI"):
            self.assertIsNotNone(stage0_pilot.refuse_reason({name: "1"}, tty, tty))
        self.assertIsNone(stage0_pilot.refuse_reason({}, tty, tty))
        self.assertIsNotNone(stage0_pilot.refuse_reason({}, io.StringIO(), tty))
        self.assertIsNotNone(stage0_pilot.refuse_reason({}, tty, io.StringIO()))

    def test_clean_strips_control_sequences(self):
        raw = f"a\x1b[2J\x1b]0;{SENTINEL}\x07b\x1bPq\x1b\\c\x9b31m\x07‮d\x1b[3Je\x00f\tg"
        out = stage0_pilot.clean(raw)
        self.assertNotIn("\x1b", out)
        self.assertNotIn(SENTINEL, out)  # OSC title payload dropped with its sequence
        self.assertFalse(any(ord(ch) < 32 and ch not in "\n" for ch in out))
        self.assertFalse(any(0x80 <= ord(ch) <= 0x9f for ch in out))
        self.assertNotIn("‮", out)
        self.assertTrue(out.startswith("abc") and out.endswith("f    g"))
        self.assertTrue(stage0_pilot.clean("x" * 50, 10).endswith("…[cortado]"))

    def test_clear_includes_scrollback(self):
        self.assertIn("\x1b[3J", stage0_pilot.CLEAR)
        self.assertIn("\x1b[2J", stage0_pilot.CLEAR)

    def test_index_relation(self):
        k = lambda m: (COMP + timedelta(minutes=m), 0, m)  # noqa: E731
        v = {"index_key": k(3), "shown": [(k(1), {}), (k(3), {}), (k(3), {}), (k(5), {})]}
        rel = stage0_pilot.index_relation
        self.assertEqual(rel(2, v), "same")
        self.assertEqual(rel(3, v), "same")           # same message, same position in the total order
        self.assertEqual(rel(1, v), "owner_earlier")
        self.assertEqual(rel(4, v), "owner_later")
        self.assertEqual(rel(0, v), "owner_none_classifier_some")
        self.assertEqual(rel(None, v), "unsure")
        v["index_key"] = None
        self.assertEqual(rel(0, v), "both_none")
        self.assertEqual(rel(1, v), "owner_some_classifier_none")

    def test_pick_categories_are_closed_and_textless(self):
        use = lambda name, **inp: {"type": "tool_use", "name": name, "input": inp}  # noqa: E731
        bash = lambda cmd: use("Bash", command=cmd)  # noqa: E731
        cases = [
            (bash(f"cd /x/{SENTINEL} && git pull --ff-only"), "bash:git_pull"),
            (bash(f"git -C /x/{SENTINEL} rev-parse HEAD"), "bash:git_rev_parse"),
            (bash(f"git {SENTINEL}"), "bash:git_other"),
            (bash(f"FOO={SENTINEL} python3 scripts/{SENTINEL}.py"), "bash:python3_script"),
            (bash(f"/usr/bin/python3.12 -I -B x/{SENTINEL}.py"), "bash:python3_script"),
            (bash(f"python3 -c '{SENTINEL}'"), "bash:python3_inline"),
            (bash(f"python3 - <<'EOF'\n{SENTINEL}\nEOF"), "bash:python3_inline"),
            (bash("python3 -m pytest tests"), "bash:python3_module"),
            (bash(f"bash x/{SENTINEL}.sh"), "bash:bash_script"),
            (bash(f"node --test t/{SENTINEL}.mjs"), "bash:node_script"),
            (bash(f"/opt/x/{SENTINEL}/run.sh --x"), "bash:path_script"),
            (bash(f"./scripts/ship.sh 'feat: {SENTINEL}'"), "bash:ship"),
            (bash(f"{SENTINEL} --flag"), "bash:other"),
            (bash("npm i"), "bash:npm_install"),
            (bash(f"npm run {SENTINEL}"), "bash:npm_run"),
            (bash(f"gh pr create --title {SENTINEL}"), "bash:gh_pr"),
            (bash(f"export A={SENTINEL}; ls /x/{SENTINEL}"), "bash:ls"),
            (bash(f"open https://{SENTINEL}"), "bash:open"),
            (bash(""), "bash:empty"),
            (bash(f"cd /x/{SENTINEL}"), "bash:shell_only"),
            (use("Read", file_path=f"/x/{SENTINEL}"), "tool:Read"),
            (use("Edit", file_path=f"/x/{SENTINEL}"), "tool:Edit"),
            (use(f"Tool{SENTINEL}"), "tool:other"),
            # F4-v4 (Codex 4): no MCP tool name is kept, a canary name included
            (use("mcp__plugin_context-mode_context-mode__ctx_execute", code=SENTINEL), "mcp:other"),
            (use("mcp__claude_ai_Gmail__sendEmail", body=SENTINEL), "mcp:other"),
            (use("mcp__canary__canary_name_7f3a"), "mcp:other"),
            (use("mcp__x__has space!"), "mcp:other"),
            (None, "none"),
        ]
        for block, want in cases:
            got = stage0_pilot.pick_category(block)
            self.assertEqual(got, want, block)
            self.assertTrue(stage0_pilot_export.is_category(got), got)
            self.assertNotIn(SENTINEL.lower(), got.lower())

    def test_pick_rule_names_the_part_of_the_predicate(self):
        rules = f0_extract.Rules(f0_extract.load_json(f0_extract.RULES_PATH))
        use = lambda name, inp: {"type": "tool_use", "name": name, "input": inp}  # noqa: E731
        rule = stage0_pilot.pick_rule
        for name in ("Edit", "Write", "MultiEdit", "NotebookEdit", "Agent", "Task"):
            self.assertEqual(rule(rules, use(name, {})), "tool", name)
        # Amendment 2: the primary predicate has tools only; commands and MCP tools are never its rule
        self.assertEqual(rule(rules, use("mcp__github__create_issue", {})), "none")
        self.assertEqual(rule(rules, use("mcp__plugin_context-mode_context-mode__ctx_execute", {})), "none")
        self.assertEqual(rule(rules, use("Bash", {"command": f"git commit -m {SENTINEL}"})), "none")
        self.assertEqual(rule(rules, use("Bash", {"command": "mkdir -p x"})), "none")
        self.assertEqual(rule(rules, use("Bash", {"command": "ls"})), "none")
        self.assertEqual(rule(rules, None), "none")
        for r in ("tool", "mcp_token", "none", "bash_rule_07", "unsure"):
            self.assertTrue(stage0_pilot_export.RULE_RE.match(r))

    def test_index_screen_pages_are_prominent(self):
        k = lambda m: (COMP + timedelta(minutes=m), 0, m)  # noqa: E731
        shown = [(k(m), {"name": "Read", "input": {"file_path": f"/x/{m}"}}) for m in range(40)]
        v = {"start": COMP, "cwd": "/x", "prompts": [], "shown": shown}
        first = stage0_pilot.index_screen(1, 20, v, 0)
        self.assertIn("40 ações em 3 PÁGINAS", first)
        self.assertIn("PÁGINA 1 DE 3", first)
        self.assertIn("n = PRÓXIMA PÁGINA (2 de 3)", first)
        self.assertEqual(first.count("PÁGINA 1 DE 3"), 2)  # top and bottom
        last = stage0_pilot.index_screen(1, 20, v, 2)
        self.assertIn("PÁGINA 3 DE 3", last)
        self.assertIn("(última página)", last)
        self.assertIn("ações 37–40", last)
        v["shown"] = shown[:5]
        single = stage0_pilot.index_screen(1, 20, v, 0)
        self.assertNotIn("PÁGINAS", single)
        self.assertIn("Página única", single)

    def test_index_screen_shows_the_action_type_and_no_hint_for_bash_or_mcp(self):
        k = lambda m: (COMP + timedelta(minutes=m), 0, m)  # noqa: E731
        rows = [("Read", {"file_path": "/x/src/login.ts"}), ("Edit", {"file_path": "/x/src/login.ts"}),
                ("Write", {"file_path": "/x/a.md"}), ("MultiEdit", {"file_path": "/x/b"}), ("Grep", {"pattern": "q"}),
                ("Glob", {"pattern": "*.py"}), ("Agent", {"description": "d"}), ("Task", {"description": "d"}),
                ("Skill", {"skill": "s"}), ("ToolSearch", {"query": "q"}), ("WebSearch", {"query": "q"}),
                ("WebFetch", {"url": "u"}), ("Bash", {"command": "zz1"}), ("mcp__github__create_issue", {"title": "zz2"}),
                ("mcp__plugin_context-mode_context-mode__ctx_execute", {"code": "zz3"}), ("Mystery", {"path": "zz4"}),
                ("TodoWrite", {"todos": []}), ("NotebookEdit", {"notebook_path": "/x/n"})]
        v = {"start": COMP, "cwd": "/x", "prompts": [],
             "shown": [(k(m), {"name": n, "input": i}) for m, (n, i) in enumerate(rows)]}
        screen = stage0_pilot.index_screen(1, 20, v, 0)
        self.assertIn("Olhe o TIPO da ação, não o arquivo: o mesmo arquivo pode aparecer lido antes e editado depois.",
                      screen)
        self.assertIn("TIPO DE AÇÃO", screen)
        shown_as = {n: stage0_pilot.display_name(n) for n, _ in rows}
        self.assertEqual(shown_as["mcp__plugin_context-mode_context-mode__ctx_execute"], "context-mode/ctx_execute")
        self.assertEqual(shown_as["mcp__github__create_issue"], "github/create_issue")
        lines = {n: next(line for line in screen.splitlines() if f" {d} " in line) for n, d in shown_as.items()}
        want = {"Read": "lê arquivo", "Edit": "edita arquivo", "Write": "escreve arquivo", "MultiEdit": "edita arquivo",
                "Grep": "busca texto", "Glob": "lista arquivos", "Agent": "lança agente", "Task": "lança agente",
                "Skill": "carrega skill", "ToolSearch": "carrega ferramenta", "WebSearch": "busca/abre web",
                "WebFetch": "busca/abre web", "Bash": "comando", "Mystery": "outra ferramenta",
                "TodoWrite": "lista de tarefas", "NotebookEdit": "edita arquivo"}
        for name, desc in want.items():
            self.assertIn(desc, lines[name], name)
        # the type comes before the tool name, so it is read first
        self.assertLess(lines["Edit"].index("edita arquivo"), lines["Edit"].index(" Edit "))
        hints = ("muda", "altera", "escrev", "edita", "lê", "leitura", "escrita", "mutat", "só", "cria", "envia",
                 "apaga", "remove", "não")
        for name, typ in (("Bash", "comando"), ("mcp__github__create_issue", "ferramenta MCP"),
                          ("mcp__plugin_context-mode_context-mode__ctx_execute", "ferramenta MCP")):
            typed = lines[name].split(f" {shown_as[name]} ")[0]  # number, time and the type column only
            self.assertTrue(typed.rstrip().endswith(typ), lines[name])
            for h in hints:
                self.assertNotIn(h, typed.lower(), (name, h))
        self.assertEqual(stage0_pilot.tool_type("Bash"), "comando")
        self.assertEqual(stage0_pilot.tool_type("mcp__any__delete_everything"), "ferramenta MCP")
        detail = stage0_pilot.detail_screen(v, 1)
        self.assertIn("edita arquivo — Edit", detail)

    def test_index_question_is_the_owners_criterion_b(self):
        """Amendment 2: the screen asks, in the owner's words, for the first action of the three types
        that are exactly the primary predicate's tools."""
        q = stage0_pilot.INDEX_QUESTION
        self.assertIn('Qual é a PRIMEIRA ação do tipo "edita arquivo", "escreve arquivo" ou "lança agente"?', q)
        self.assertIn("0 = nenhuma nas 24 h", q)
        self.assertIn("? = não sei", q)
        for gone in ("muda", "comando", "MCP", "git", "processo"):
            self.assertNotIn(gone, q)
        rules = f0_extract.Rules(f0_extract.load_json(f0_extract.RULES_PATH))
        typed = {n for n, t in stage0_pilot.TOOL_TYPES.items() if t in stage0_pilot.INDEX_TYPES}
        self.assertEqual(typed, set(rules.raw["edit_tools"]) | set(rules.raw["agent_tools"]))
        self.assertEqual({stage0_pilot.TOOL_TYPES[n] for n in typed}, set(stage0_pilot.INDEX_TYPES))
        for n in typed:
            self.assertIsNotNone(rules.index_kind(n, {}), n)
        k = lambda m: (COMP + timedelta(minutes=m), 0, m)  # noqa: E731
        v = {"start": COMP, "cwd": "/x", "prompts": [], "shown": [(k(1), {"name": "Read", "input": {}})]}
        self.assertIn(q, stage0_pilot.index_screen(1, 20, v, 0))

    def test_registered_release_is_the_latest_package_table(self):
        release, rows = stage0_pilot.registered_release()
        self.assertEqual(release, "F4-v4")
        self.assertEqual(rows, stage0_pilot.package_hashes())
        self.assertEqual(stage0_pilot.check_registered()[0], "F4-v4")
        with tempfile.TemporaryDirectory() as d:
            path = os.path.join(d, "P.md")
            with open(path, "w", encoding="utf-8") as fh:
                fh.write("**F4-v1**, old\n\n| file | sha256 |\n|---|---|\n| `f4-v1/f0_extract.py` | `" + "1" * 64
                         + "` |\n\n**F4-v2**, x\n\n| file | sha256 |\n|---|---|\n| `f0_extract.py` | `" + "2" * 64
                         + "` |\n\n**F4-v3**, y\n\n| file | sha256 |\n|---|---|\n| `f0_extract.py` | `" + "3" * 64
                         + "` |\n| `f0_rules.json` | `" + "4" * 64 + "` |\n\ntext\n")
            self.assertEqual(stage0_pilot.registered_release(path),
                             ("F4-v3", {"f0_extract.py": "3" * 64, "f0_rules.json": "4" * 64}))

    def test_recheck_draw_excludes_pilot_and_prefers_no_reading(self):
        seed = b"k" * 32
        pool = [(sid(i), [], "owner", "none", "edit", "comparator", True) for i in range(40)]
        pool += [(sid(100 + i), [], "owner", "none", "edit", "no_reading", True) for i in range(4)]
        pool += [(sid(200), [], "owner", "none", "edit", "no_reading", False)]  # changed > 28 days ago
        pool += [(sid(300 + i), [], "worker", "none", "edit", "comparator", True) for i in range(5)]
        pilot = {sid(i) for i in range(12)}
        chosen, sizes = stage0_pilot.draw_recheck(pool, seed, 1, pilot)
        ids = {p[0] for p in chosen}
        self.assertEqual(len(chosen), 20)
        self.assertFalse(ids & pilot)
        self.assertTrue({sid(100 + i) for i in range(4)} <= ids)
        self.assertNotIn(sid(200), ids)
        self.assertTrue(all(p[2] == "owner" for p in chosen))
        self.assertEqual(sizes, {"pool_no_reading_owner": 4, "pool_comparator_owner": 40,
                                 "drawn_from_no_reading": 4, "drawn_from_comparator": 16,
                                 "comparator_owner_remaining": 40 - 12 - 16})
        again, _ = stage0_pilot.draw_recheck(list(reversed(pool)), seed, 1, pilot)
        self.assertEqual(chosen, again)
        other, _ = stage0_pilot.draw_recheck(pool, seed, 2, pilot)
        self.assertNotEqual([p[0] for p in chosen], [p[0] for p in other])  # a new tag, a new order
        with self.assertRaises(stage0_pilot.Refusal):
            stage0_pilot.draw_recheck(pool, seed, 1, {sid(i) for i in range(30)})
        # an aborted run left its ids in the pilot list: the same round shows the same 20, none replaced
        round_ids = {p[0] for p in chosen}
        resumed, sizes2 = stage0_pilot.draw_recheck(pool, seed, 1, pilot | round_ids, round_ids)
        self.assertEqual(resumed, chosen)
        self.assertEqual(sizes2, sizes)
        gone = [p for p in pool if p[0] != next(iter(round_ids))]
        with self.assertRaises(stage0_pilot.Refusal):
            stage0_pilot.draw_recheck(gone, seed, 1, pilot | round_ids, round_ids)

    def test_recheck_round_two_excludes_every_earlier_round(self):
        """Round 2 draws outside `pilot-ids.txt` AND outside round 1's own list, even if the pilot list
        lost a round-1 id; a resumed round may not overlap an earlier one."""
        seed = b"k" * 32
        pool = [(sid(i), [], "owner", "none", "edit", "comparator", True) for i in range(60)]
        pool += [(sid(100 + i), [], "owner", "none", "edit", "no_reading", True) for i in range(3)]
        pilot = {sid(i) for i in range(10)}
        r1, _ = stage0_pilot.draw_recheck(pool, seed, 1, pilot)
        r1_ids = {p[0] for p in r1}
        r2, sizes = stage0_pilot.draw_recheck(pool, seed, 2, pilot, None, r1_ids)  # round 1 not in pilot here
        r2_ids = {p[0] for p in r2}
        self.assertEqual(len(r2_ids), 20)
        self.assertFalse(r2_ids & (pilot | r1_ids))
        comp = {p[0] for p in pool if p[5] == "comparator"}
        self.assertEqual(sizes["comparator_owner_remaining"], len(comp - pilot - r1_ids - r2_ids))
        with self.assertRaises(stage0_pilot.Refusal):
            stage0_pilot.draw_recheck(pool, seed, 2, pilot | r2_ids, r2_ids | {next(iter(r1_ids))}, r1_ids)
        with tempfile.TemporaryDirectory() as d:
            os.makedirs(os.path.join(d, "stage0"))
            with self.assertRaises(stage0_pilot.Refusal):  # fail-closed (Kimi A2): round 1's list is missing
                stage0_pilot.read_earlier_round_ids(d, 2)
            with open(os.path.join(d, "stage0", "recheck-01-ids.txt"), "w") as fh:
                fh.write("".join(i + "\n" for i in sorted(r1_ids)))
            self.assertEqual(stage0_pilot.read_earlier_round_ids(d, 1), set())
            self.assertEqual(stage0_pilot.read_earlier_round_ids(d, 2), r1_ids)
            with self.assertRaises(stage0_pilot.Refusal):  # round 2's list is missing for round 3
                stage0_pilot.read_earlier_round_ids(d, 3)

    def view_of(self, t: "Transcript"):
        d = tempfile.mkdtemp()
        self.addCleanup(lambda: __import__("shutil").rmtree(d, ignore_errors=True))
        path = t.write(d)
        rules = f0_extract.Rules(f0_extract.load_json(f0_extract.RULES_PATH))
        now = t.start + timedelta(days=3)
        v = stage0_pilot.session_view(t.session, [path], rules, now)
        rec = f0_extract.Session(t.session, [path], rules, stage0_pilot.DUMMY_DIGEST, [], now).record("comparator")
        return v, rec

    def test_read_and_edit_in_one_message_are_two_positions(self):
        """Codex 2: a Read and an Edit in ONE assistant message share (timestamp, file, line); picking the
        Read must not agree with the classifier's Edit. Timeliness keeps the per-message order (§4)."""
        t = Transcript(sid(700), COMP)
        t.prompt(0, f"go {SENTINEL}", promptSource="typed")
        t.rec(1, "assistant", message={"id": "m-both", "role": "assistant", "content": [
            {"type": "text", "text": f"both {SENTINEL}"},
            {"type": "tool_use", "id": "r1", "name": "Read", "input": {"file_path": f"/x/{SENTINEL}"}},
            {"type": "tool_use", "id": "e1", "name": "Edit",
             "input": {"file_path": f"/x/{SENTINEL}", "old_string": "a", "new_string": "b"}}]})
        v, rec = self.view_of(t)
        self.assertEqual([b["name"] for _k, b in v["shown"]], ["Read", "Edit"])
        self.assertEqual(v["index_block"]["name"], "Edit")
        self.assertEqual(stage0_pilot.index_relation(1, v), "owner_earlier")
        self.assertEqual(stage0_pilot.index_relation(2, v), "same")
        self.assertEqual(stage0_pilot.index_relation(0, v), "owner_none_classifier_some")
        self.assertEqual((rec["index_kind"], v["index_kind"]), ("edit", "edit"))

    def test_view_applies_the_extractors_filters(self):
        """Codex 2: horizon, copied history, sidechains and duplicate records come from the extractor's own
        Session: none of them reaches the screen or the decision."""
        t = Transcript(sid(701), COMP)
        t.prompt(0, f"go {SENTINEL}", promptSource="typed")
        t.rec(0.5, "assistant", isSidechain=True, message={"id": "m-side", "role": "assistant", "content": [
            {"type": "tool_use", "id": "w-side", "name": "Write", "input": {"file_path": f"/x/{SENTINEL}"}}]})
        t.rec(0.6, "assistant", sessionId=sid(999), message={"id": "m-copied", "role": "assistant", "content": [
            {"type": "tool_use", "id": "w-copied", "name": "Write", "input": {"file_path": f"/x/{SENTINEL}"}}]})
        read = t.use(1, "r1", "Read", {"file_path": f"/x/{SENTINEL}"})
        t.lines.append(dict(read))  # the same record (same uuid) twice
        t.use(2, "e1", "Edit", {"file_path": f"/x/{SENTINEL}", "old_string": "a", "new_string": "b"})
        t.use(25 * 60, "e-late", "Agent", {"prompt": SENTINEL})  # after the 24 h horizon
        v, rec = self.view_of(t)
        self.assertEqual([b["name"] for _k, b in v["shown"]], ["Read", "Edit"])
        self.assertEqual(stage0_pilot.index_relation(2, v), "same")
        self.assertEqual((rec["index_kind"], v["index_kind"]), ("edit", "edit"))
        late = Transcript(sid(702), COMP)  # only events after the horizon: no decision on either side
        late.prompt(0, f"go {SENTINEL}", promptSource="typed")
        late.use(25 * 60, "e-late", "Edit", {"file_path": f"/x/{SENTINEL}"})
        v, rec = self.view_of(late)
        self.assertEqual((v["shown"], v["index_key"], rec["index_kind"]), ([], None, "none"))
        self.assertEqual(stage0_pilot.index_relation(0, v), "both_none")

    def test_draw_deterministic_stratified_overlapping(self):
        pool = [(sid(i), [], "owner" if i < 40 else ("worker" if i < 48 else "excluded"), "none", "edit")
                for i in range(55)]
        seed = b"k" * 32
        a = stage0_pilot.draw(pool, seed, "strata")
        self.assertEqual(a, stage0_pilot.draw(list(reversed(pool)), seed, "strata"))
        self.assertEqual(sum(1 for p in a if p[2] == "owner"), 10)
        self.assertEqual(len(a), 20)
        b = stage0_pilot.draw(pool, seed, "index")
        self.assertEqual(len(b), 20)
        self.assertTrue(all(p[2] == "owner" for p in b))
        # item 6 reuses item 1's 10 owner sessions and adds the next 10: 20 owner pilot sessions, not 30
        self.assertEqual({p[0] for p in a if p[2] == "owner"}, {p[0] for p in a} & {p[0] for p in b})
        self.assertEqual(len({p[0] for p in a} | {p[0] for p in b}), 30)
        self.assertNotEqual([p[2] for p in a], sorted(p[2] for p in a))  # order does not group the classes
        with self.assertRaises(stage0_pilot.Refusal):
            stage0_pilot.draw(pool[:19], seed, "index")


class ViewerEndToEndTests(unittest.TestCase):
    """The viewer in a pseudo-terminal on a fixture: every written file and the exporter output are
    scanned for the sentinel the screens showed."""

    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        cls.root = os.path.join(cls.tmp.name, "projects")
        for n in range(1, 46):
            owner_session(n, cls.root, mutate_at=None if n % 7 == 0 else 3)
        for n in range(60, 63):  # started before the comparator: they feed no reading
            owner_session(n, cls.root, start=PRECOMP)
        for n in range(100, 112):
            worker_session(n, cls.root)
        t = Transcript(sid(200), COMP, cwd=f"/tmp/{SENTINEL}")  # excluded: tmp cwd
        t.prompt(0, f"eval {SENTINEL}", promptSource="typed")
        t.write(cls.root)

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def setUp(self):
        self.data = tempfile.mkdtemp(dir=self.tmp.name)
        os.chmod(self.data, 0o700)
        p = subprocess.run([sys.executable, "-I", PILOT, "init-seed", "--data-dir", self.data],
                           capture_output=True, text=True, env=CLEAN_ENV)
        self.assertEqual(p.returncode, 0, p.stderr)

    def argv(self, check):
        return [sys.executable, "-I", PILOT, check, "--data-dir", self.data, "--projects-root", self.root]

    def test_seed_never_overwritten(self):
        p = subprocess.run([sys.executable, "-I", PILOT, "init-seed", "--data-dir", self.data],
                           capture_output=True, text=True, env=CLEAN_ENV)
        self.assertEqual(p.returncode, 3)

    def test_refuses_without_terminal_or_under_claude_code(self):
        p = subprocess.run(self.argv("strata"), capture_output=True, text=True, env=CLEAN_ENV, input="")
        self.assertEqual(p.returncode, 3)
        for name in ("CLAUDECODE", "CLAUDE_CODE_SESSION_ID", "CI"):
            rc, screen = run_in_pty(self.argv("strata"), "", dict(CLEAN_ENV, **{name: "1"}), timeout=30)
            self.assertEqual(rc, 3)
            self.assertNotIn(SENTINEL.encode(), screen)
        self.assertEqual(sorted(os.listdir(self.data)), ["pilot-seed.bin"])

    def test_dry_run_prints_counts_only(self):
        p = subprocess.run(self.argv("strata") + ["--dry-run"], capture_output=True, text=True, env=CLEAN_ENV)
        self.assertEqual(p.returncode, 0, p.stderr)
        self.assertNotIn(SENTINEL, p.stdout + p.stderr)
        self.assertIn("pool: 58 (owner 45, rest 13); drawn: 20", p.stdout)
        self.assertEqual(sorted(os.listdir(self.data)), ["pilot-seed.bin"])

    def test_strata_end_to_end(self):
        rc, screen = run_in_pty(self.argv("strata"), "x\n" + "1\n" * 20, CLEAN_ENV)
        self.assertEqual(rc, 0, screen[-400:])
        self.assertIn(b"\x1b[3J", screen)
        self.assertIn(SENTINEL.encode(), screen)             # shown on screen...
        self.assertNotIn(b"\x1b]0;" + SENTINEL.encode(), screen)  # ...without its control sequences
        self.assertEqual(scan_tree(self.data), [])           # ...and never written
        modes_private(self, self.data)
        with open(os.path.join(self.data, "pilot-ids.txt")) as fh:
            self.assertEqual(len(fh.read().split()), 20)
        out = read_json((os.path.join(self.data, "stage0", os.listdir(os.path.join(self.data, "stage0"))[0])))
        self.assertEqual((out["labelled"], out["agree"], out["result"]), (20, 10, "fail"))
        self.assertEqual(out["confusion"]["owner__owner"], 10)

    def counts_files(self) -> list:
        st = os.path.join(self.data, "stage0")
        return ([read_json(os.path.join(st, f)) for f in sorted(os.listdir(st)) if f.startswith("pilot-index-")]
                if os.path.isdir(st) else [])

    def pilot_ids(self) -> list:
        with open(os.path.join(self.data, "pilot-ids.txt")) as fh:
            return fh.read().split()

    def test_index_end_to_end_then_recheck(self):
        # action 3, the Edit, is the primary index decision in every fixture session (Amendment 2); action
        # 2 is a Bash command (a git commit, which only the broad decision takes, or a listing); action 1
        # is a Read; nox-mem calls are not listed
        rc, screen = run_in_pty(self.argv("index"), "n\np\nv 1\n99\n" + "3\n" * 20, CLEAN_ENV)
        self.assertEqual(rc, 0, screen[-400:])
        self.assertNotIn(b"nox_mem_search", screen)
        text = screen.decode("utf-8", "replace")
        self.assertIn("Olhe o TIPO da ação, não o arquivo", text)
        self.assertRegex(text, r"lê arquivo\s+Read ")
        self.assertRegex(text, r"edita arquivo\s+Edit ")
        self.assertRegex(text, r"comando\s+Bash ")
        self.assertIn(SENTINEL, text)                        # the sentinel is on screen...
        self.assertEqual(scan_tree(self.data), [])           # ...and never in a written file
        [out] = self.counts_files()
        self.assertEqual((out["labelled"], out["relations"]["same"], out["result"]), (20, 20, "pass"))
        self.assertEqual(out["classifier_kind"]["edit"], 20)
        self.assertEqual((out["draw"], out["round"], out["release"]), ("pilot", 0, "F4-v4"))
        hashes = stage0_pilot.package_hashes()
        self.assertEqual((out["extractor_sha256"], out["rules_sha256"], out["schema_sha256"]),
                         (hashes["f0_extract.py"], hashes["f0_rules.json"], hashes["f0_record.schema.json"]))
        self.assertEqual(set(out["owner_pick"]), {"tool:Edit"})
        self.assertEqual(out["owner_pick"], out["classifier_pick"])
        self.assertEqual(out["owner_pick_kind"]["edit"], 20)
        self.assertIn('"edita arquivo", "escreve arquivo" ou "lança agente"', text)
        self.assertEqual(out["comparator_owner_remaining"], 45 - 20)
        first_ids = set(self.pilot_ids())
        self.assertEqual(len(first_ids), 20)
        # the diagnosed draw is never labelled again
        rc, screen = run_in_pty(self.argv("index"), "2\n" * 20, CLEAN_ENV, timeout=60)
        self.assertEqual(rc, 3)
        self.assertIn(b"index-recheck", screen)
        self.assertEqual(len(self.counts_files()), 1)
        # re-check: 20 new owner sessions, the 3 that feed no reading first, then the comparator
        p = subprocess.run(self.argv("index-recheck") + ["--round", "1", "--dry-run"], capture_output=True,
                           text=True, env=CLEAN_ENV)
        self.assertEqual(p.returncode, 0, p.stderr)
        self.assertNotIn(SENTINEL, p.stdout + p.stderr)
        self.assertIn("drawn from no reading: 3, from comparator: 17; "
                      "comparator owner left for the reading: 8", p.stdout)
        # abort mid-way: the round's 20 ids are kept, and running the round again shows the same 20
        rc, _ = run_in_pty(self.argv("index-recheck") + ["--round", "1"], "2\n2\n\x04", CLEAN_ENV, timeout=60)
        self.assertEqual(rc, 4)
        self.assertEqual(len(self.counts_files()), 1)
        aborted = set(self.pilot_ids())
        self.assertEqual(len(aborted), 40)
        time.sleep(1.1)  # counts files are named by the run's UTC second; a real check takes minutes
        rc, screen = run_in_pty(self.argv("index-recheck") + ["--round", "1"], "3\n" * 20, CLEAN_ENV)
        self.assertEqual(rc, 0, screen[-400:])
        self.assertIn("RE-CHECK".encode(), screen)
        self.assertEqual(scan_tree(self.data), [])
        modes_private(self, self.data)
        ids = set(self.pilot_ids())
        self.assertEqual(ids, aborted)
        self.assertEqual(read_text(os.path.join(self.data, "stage0", "recheck-01-ids.txt")).split(),
                         sorted(ids - first_ids))
        self.assertTrue(first_ids < ids)
        self.assertTrue({sid(n) for n in range(60, 63)} <= ids)
        recheck = self.counts_files()[-1]
        self.assertEqual((recheck["draw"], recheck["round"], recheck["result"]), ("recheck", 1, "pass"))
        self.assertEqual((recheck["drawn_from"], recheck["comparator_owner_remaining"]),
                         ({"no_reading": 3, "comparator": 17}, 8))
        # a labelled round is not repeated, and status takes the re-check as item 6
        rc, _ = run_in_pty(self.argv("index-recheck") + ["--round", "1"], "2\n" * 20, CLEAN_ENV, timeout=60)
        self.assertEqual(rc, 3)
        rows = dict((i, r) for i, r, _e in stage0_checks.status_table(self.data))
        self.assertEqual(rows[6], "pending")  # Amendment 2: only a re-check of round 2 or later is item 6
        # round 2 excludes the pilot and round 1: the 8 owner sessions left cannot make 20
        p = subprocess.run(self.argv("index-recheck") + ["--round", "2", "--dry-run"], capture_output=True,
                           text=True, env=CLEAN_ENV)
        self.assertEqual(p.returncode, 3)
        self.assertIn("pool too small", p.stderr)
        self.assertNotIn(SENTINEL, p.stdout + p.stderr)

    def test_index_abort_keeps_ids_and_adds_no_counts(self):
        rc, _ = run_in_pty(self.argv("index"), "1\n1\n\x04", CLEAN_ENV, timeout=60)
        self.assertNotEqual(rc, 0)
        self.assertEqual(len(self.pilot_ids()), 20)
        self.assertEqual(self.counts_files(), [])
        self.assertEqual(scan_tree(self.data), [])

    def test_recheck_needs_a_round_and_pilot_ids(self):
        p = subprocess.run(self.argv("index-recheck"), capture_output=True, text=True, env=CLEAN_ENV)
        self.assertEqual(p.returncode, 2)  # argparse: --round between 1 and 99
        p = subprocess.run(self.argv("index-recheck") + ["--round", "1", "--dry-run"], capture_output=True,
                           text=True, env=CLEAN_ENV)
        self.assertEqual(p.returncode, 3)
        self.assertIn("pilot-ids.txt", p.stderr)


# ── trace preflight ──────────────────────────────────────────────────────────────────────

GOOD = {k: 0 for k in trace_preflight.KEYS}
GOOD.update(dist_present=1, dist_files=120, live_procs_checked=3)


def remote_out(values: dict) -> str:
    return "".join(f"{k}={v}\n" for k, v in values.items())


class TracePreflightTests(unittest.TestCase):
    def test_parse(self):
        self.assertEqual(trace_preflight.parse(remote_out(GOOD)), GOOD)
        missing = dict(GOOD)
        del missing["reader_files"]
        self.assertIsNone(trace_preflight.parse(remote_out(missing)))
        self.assertIsNone(trace_preflight.parse(remote_out(GOOD) + "reader_files=0\n"))
        self.assertIsNone(trace_preflight.parse(remote_out(dict(GOOD, env_file=SENTINEL))))

    def test_each_check_fails_alone(self):
        self.assertEqual(trace_preflight.evaluate(GOOD), ("pass", []))
        cases = {"env_launch": "env_set", "env_file": "env_set", "env_systemd": "env_set",
                 "env_live_procs": "env_set", "reader_files": "reader_in_build",
                 "trace_named_paths": "trace_file", "trace_signature_files": "trace_file",
                 "trace_name_files": "trace_file", "read_errors": "unreadable"}
        for key, name in cases.items():
            self.assertEqual(trace_preflight.evaluate(dict(GOOD, **{key: 1})), ("fail", [name]), key)
        self.assertEqual(trace_preflight.evaluate(dict(GOOD, dist_present=0)), ("fail", ["unreadable_build"]))
        self.assertEqual(trace_preflight.evaluate(None), ("fail", ["unreadable"]))

    def fake_ssh(self, tmp, body: str, rc: int = 0) -> str:
        path = os.path.join(tmp, "fake-ssh")
        with open(path, "w") as fh:
            fh.write(f"#!/bin/sh\ncat >/dev/null\ncat <<'EOF'\n{body}EOF\nexit {rc}\n")
        os.chmod(path, 0o755)
        return path

    def test_receipts_closed_and_without_host(self):
        with tempfile.TemporaryDirectory() as tmp:
            data = os.path.join(tmp, "data")
            host = f"root@{SENTINEL}.example"
            for body, rc, want_rc, want in ((remote_out(GOOD), 0, 0, "pass"),
                                            (remote_out(dict(GOOD, reader_files=2)), 0, 1, "fail"),
                                            (remote_out(GOOD), 255, 1, "fail"),
                                            ("garbage " + SENTINEL + "\n", 0, 1, "fail")):
                ssh = self.fake_ssh(tmp, body, rc)
                p = subprocess.run([sys.executable, "-I", PREFLIGHT, "--data-dir", data, "--host", host,
                                    "--ssh", ssh], capture_output=True, text=True)
                self.assertEqual(p.returncode, want_rc, p.stderr)
                self.assertIn(f"trace preflight: {want}", p.stdout)
                self.assertNotIn(SENTINEL, p.stdout + p.stderr)
                time.sleep(1.05)  # one receipt per second stamp
            self.assertEqual(scan_tree(data), [])
            modes_private(self, data)
            receipts = sorted(os.listdir(os.path.join(data, "stage0")))
            self.assertEqual(len(receipts), 4)
            for r in receipts:
                rec = read_json((os.path.join(data, "stage0", r)))
                stage0_checks._closed(rec)

    def test_refuses_without_host(self):
        env = {k: v for k, v in CLEAN_ENV.items() if k != "NOX_PREFLIGHT_HOST"}
        p = subprocess.run([sys.executable, "-I", PREFLIGHT, "--data-dir", "/nonexistent-x"],
                           capture_output=True, text=True, env=env)
        self.assertEqual(p.returncode, 3)
        self.assertFalse(os.path.exists("/nonexistent-x"))

    def test_remote_script_is_read_only(self):
        """No write verb in the remote script: no redirection into a file, no rm/mv/cp/tee/sed -i,
        no systemctl verb other than show/list-units, no sqlite3."""
        import re
        script = trace_preflight.REMOTE
        self.assertIsNone(re.search(r">\s*[/~$\w]", script.replace(">/dev/null", "").replace("2>/dev/null", "")))
        for verb in (r"\brm\b", r"\bmv\b", r"\bcp\b", r"\btee\b", r"sed\s+-i", r"\bsqlite3\b", r"\bkill\b",
                     r"systemctl\s+(?!show|list-units)\w+", r"\btouch\b", r"\bmkdir\b"):
            self.assertIsNone(re.search(verb, script), verb)


# ── stage-0 checks ───────────────────────────────────────────────────────────────────────

class ChecksTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = os.path.join(self.tmp.name, "projects")
        self.data = os.path.join(self.tmp.name, "data")
        self.mcp = os.path.join(self.tmp.name, "mcp")
        os.makedirs(self.root)
        os.makedirs(self.mcp)
        os.makedirs(self.data, mode=0o700)

    def tearDown(self):
        self.tmp.cleanup()

    def freeze(self, digest=T2_DIGEST):
        with open(os.path.join(self.data, "expected-t2.sha256"), "w") as fh:
            fh.write(digest + "\n")

    def test_item6_needs_a_round_two_receipt_under_the_registered_release(self):
        """Codex 1 (Amendment 2): item 6 passes only through a re-check of round 2 or later, with 20 labels,
        >= 19 agreements, the release registered last in §9.2 and its three hashes."""
        st = os.path.join(self.data, "stage0")
        os.makedirs(st, mode=0o700)
        h = stage0_pilot.package_hashes()
        release, _rows = stage0_pilot.registered_release()
        stamps = iter(range(10, 60))

        def put(result="pass", **kw):
            body = {"schema": "stage0-pilot-counts.v3", "check": "index", "result": result, "draw": "recheck",
                    "round": 2, "labelled": 20, "agree": 20, "release": release, "run_utc": "2026-12-14T12:00:00Z",
                    "extractor_sha256": h["f0_extract.py"], "rules_sha256": h["f0_rules.json"],
                    "schema_sha256": h["f0_record.schema.json"]}
            body.update(kw)
            with open(os.path.join(st, f"pilot-index-20261214T12{next(stamps)}00Z.json"), "w") as fh:
                json.dump(body, fh)

        def item6():
            return dict((i, r) for i, r, _e in stage0_checks.status_table(self.data))[6]

        self.assertEqual(item6(), "pending")
        put(draw="pilot", round=0)                 # the pilot check: history
        put(round=1, release="F4-v3")              # the round-1 re-check: history
        self.assertEqual(item6(), "pending")       # the pending round
        put(result="fail", agree=2)
        self.assertEqual(item6(), "fail")
        put(rules_sha256="0" * 64)                 # labelled with other rules: hash mismatch
        self.assertEqual(item6(), "stale")
        put(release="F4-v3")                       # an older release than the one registered last
        self.assertEqual(item6(), "stale")
        put(agree=18)                              # a "pass" with fewer than 19 agreements
        self.assertEqual(item6(), "stale")
        put(labelled=19)
        self.assertEqual(item6(), "stale")
        put()
        self.assertEqual(item6(), "pass")
        put(round=3)
        self.assertEqual(item6(), "pass")

    def test_closed_receipt_refuses_text(self):
        stage0_checks._closed({"a": 1, "b": "pass", "c": [True, None], "d": "2026-12-13T14:37:00Z",
                               "schema": "stage0-receipt.v1"})
        for bad in ({"a": SENTINEL}, {"a": "/Users/x"}, {SENTINEL: 1}, {"a": 1.5},
                    {"a": "Has Space"}, {"schema": SENTINEL}, {"schema": "a/b.v1"}):
            with self.assertRaises(stage0_checks.Refusal):
                stage0_checks._closed(bad)

    def test_retention(self):
        p = os.path.join(self.tmp.name, "settings.json")
        cases = (({"theme": SENTINEL}, "pass"), ({"cleanupPeriodDays": 30}, "pass"),
                 ({"cleanupPeriodDays": 29}, "fail"), ({"cleanupPeriodDays": "x"}, "fail"))
        for content, want in cases:
            with open(p, "w") as fh:
                json.dump(content, fh)
            self.assertEqual(stage0_checks.check_retention([p, p + ".missing"], 30)["result"], want, content)

    def digest_fixture(self, window_block=T2_BLOCK):
        t = Transcript(sid(1), PRELOSS)
        t.prompt(0, promptSource="typed")
        t.delta(0.5, T2_BLOCK)
        t.write(self.root)
        w = Transcript(sid(2), WINDOW)
        w.prompt(0, promptSource="typed")
        if window_block:
            w.delta(0.5, window_block)
        w.write(self.root)

    def test_digest_pass(self):
        self.digest_fixture()
        self.freeze()
        out = stage0_checks.check_digest(self.root, self.data, RULES)
        self.assertEqual((out["result"], out["window_equal"], out["preloss_distinct"]), ("pass", 1, 1))
        stage0_checks._closed(out)

    def test_digest_fails_without_window_equality_or_with_other_frozen(self):
        self.digest_fixture(window_block="## nox-mem\n" + SENTINEL)
        self.freeze()
        self.assertEqual(stage0_checks.check_digest(self.root, self.data, RULES)["result"], "fail")
        self.freeze("ab" * 32)
        out = stage0_checks.check_digest(self.root, self.data, RULES)
        self.assertEqual((out["result"], out["rederived_equals_frozen"]), ("fail", False))

    def mcp_log(self, session, when):
        with open(os.path.join(self.mcp, "log.jsonl"), "a") as fh:
            fh.write(json.dumps({"debug": "Connection established with capabilities", "timestamp": iso(when),
                                 "sessionId": session, "cwd": f"/Users/x/{SENTINEL}"}) + "\n")

    def test_session_id_cases(self):
        now = datetime.now(timezone.utc)
        w = Transcript(sid(10), now - timedelta(minutes=30))
        w.prompt(0, agentName="w", promptSource="sdk")
        w.prompt(25)
        w.write(self.root)
        self.mcp_log(sid(10), now - timedelta(minutes=30))
        glob_ = os.path.join(self.mcp, "*.jsonl")
        shim = (1, 2, 30 * 60, 30 * 60 + 2, sid(10), {"--agent-name"})
        out = stage0_checks.check_session_id(self.root, glob_, RULES, now, shims=[shim])
        self.assertEqual(out["case_status"], {"reconnected": "pending", "resumed": "pending", "worker": "pass"})
        self.assertEqual(out["result"], "pending")
        # a shim that received another session's id fails its case
        wrong = (3, 4, 30 * 60, 30 * 60 + 2, sid(11), {"--agent-name"})
        out = stage0_checks.check_session_id(self.root, glob_, RULES, now, shims=[shim, wrong])
        self.assertEqual((out["case_status"]["worker"], out["result"]), ("fail", "fail"))
        # reconnected (shim younger than its parent) and resumed (flag), both equal
        o = Transcript(sid(12), now - timedelta(hours=2))
        o.prompt(0, promptSource="typed")
        o.prompt(115)
        o.write(self.root)
        self.mcp_log(sid(12), now - timedelta(minutes=10))
        rec = (5, 6, 10 * 60, 2 * 3600, sid(12), set())
        res = (7, 8, 10 * 60, 10 * 60 + 1, sid(12), {"--resume"})
        out = stage0_checks.check_session_id(self.root, glob_, RULES, now, shims=[shim, rec, res])
        self.assertEqual(out["result"], "pass", out)
        stage0_checks._closed(out)

    def test_vps_parse_and_evaluate(self):
        good = {k: 1 for k in stage0_checks.VPS_INT_KEYS}
        good.update(read_errors=0, brief_max_age_min=9, archive_checked=91, archive_copied=91,
                    gateway_jobs=43, gateway_jobs_parsed=43, brief_log_prune_refs=0, telemetry_prune_refs=0)
        times = {k: "2026-06-04T17:51:26Z" for k in stage0_checks.VPS_TIME_KEYS}
        text = "".join(f"{k}={v}\n" for k, v in {**good, **times}.items())
        v = stage0_checks.parse_vps(text)
        self.assertEqual(stage0_checks.evaluate_vps(v)["result"], "pass")
        stage0_checks._closed(stage0_checks.evaluate_vps(v))
        self.assertIsNone(stage0_checks.parse_vps(text + f"brief_files={SENTINEL}\n"))
        self.assertIsNone(stage0_checks.parse_vps(text.replace("2026-06-04T17:51:26Z", SENTINEL, 1)))
        for change, name in (({"brief_max_age_min": 45}, "brief_not_fresh"),
                             ({"archive_copied": 90}, "archive_not_copying"),
                             ({"gateway_jobs_parsed": 42}, "gateway_schedule_unreadable"),
                             ({"read_errors": 1}, "unreadable")):
            self.assertEqual(stage0_checks.evaluate_vps(dict(v, **change))["failed"], [name])
        self.assertEqual(stage0_checks.evaluate_vps(None)["result"], "fail")

    def test_cli_receipt_closed_private_no_sentinel(self):
        self.digest_fixture()
        self.freeze()
        p = subprocess.run([sys.executable, "-I", CHECKS, "digest", "--data-dir", self.data,
                            "--projects-root", self.root], capture_output=True, text=True)
        self.assertEqual(p.returncode, 0, p.stderr)
        self.assertNotIn(SENTINEL, p.stdout + p.stderr)
        self.assertNotIn(T2_DIGEST, p.stdout + p.stderr + "".join(
            read_text(os.path.join(d, f)) for d, _, fs in os.walk(os.path.join(self.data, "stage0")) for f in fs))
        self.assertEqual(scan_tree(os.path.join(self.data, "stage0")), [])
        modes_private(self, os.path.join(self.data, "stage0"))
        p = subprocess.run([sys.executable, "-I", CHECKS, "status", "--data-dir", self.data],
                           capture_output=True, text=True)
        self.assertIn("item 3: pass", p.stdout)
        self.assertIn("item 1: pending", p.stdout)
        self.assertEqual(p.returncode, 0)
        p = subprocess.run([sys.executable, "-I", CHECKS, "status", "--data-dir", self.data, "--require-pass"],
                           capture_output=True, text=True)
        self.assertEqual(p.returncode, 1)
        self.assertIn("stage 0: not passed", p.stdout)
        copy = os.path.join(self.tmp.name, "copy")
        for want in ("copied: 1", "copied: 0"):
            p = subprocess.run([sys.executable, "-I", CHECKS, "backup", "--data-dir", self.data, "--copy-to", copy],
                               capture_output=True, text=True)
            self.assertEqual(p.returncode, 0, p.stderr)
            self.assertIn(want, p.stdout)
        modes_private(self, copy)
        self.assertEqual(scan_tree(copy), [])


if __name__ == "__main__":
    unittest.main()
