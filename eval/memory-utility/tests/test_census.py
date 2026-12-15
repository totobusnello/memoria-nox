"""Tests for the F0-b census tools (PROTOCOL.md v2.2 §5, §8; Amendment 1). Standard library only.

Every fixture carries the sentinel in prompts, queries, nox-mem results, tool errors, commands, file paths,
working directories and database chunks. Every file the tools write (data directory and second copy), the
exporter output and the report are scanned: a tool that writes text from a source fails here. The viewer
runs end to end inside a pseudo-terminal from a copy of the package whose rules move the window into the
past (so horizons are closed) and whose PROTOCOL.md registers the test seed.

    python3 -m unittest discover -s eval/memory-utility/tests -v
"""
from __future__ import annotations

import glob
import hashlib
import io
import json
import math
import os
import random
import re
import shutil
import sqlite3
import stat
import subprocess
import sys
import tempfile
import unittest
from datetime import datetime, timedelta, timezone

HERE = os.path.dirname(os.path.abspath(__file__))
PKG = os.path.dirname(HERE)
sys.path.insert(0, PKG)
sys.path.insert(0, HERE)
import census  # noqa: E402
import census_export as ce  # noqa: E402
from test_stage0_tools import (CLEAN_ENV, SENTINEL, T2_BLOCK, T2_DIGEST, Transcript, modes_private,  # noqa: E402
                               run_in_pty, scan_tree, sid)

EXPORT = os.path.join(PKG, "census_export.py")
NOXRESULT = "NOXRESULT-9c41"        # text only a nox-mem result carries: must never show before the reveal
NOXQUERY = "NOXQUERY-77ab"
DECISION = "DECISIONFILE-41c7"     # the index decision's file: shown only at the reveal
TEST_SEED = bytes(range(32))
TEST_WINDOW = ("2026-11-20T00:00:00Z", "2026-12-05T00:00:00Z")
START = datetime(2026, 11, 22, 12, 0, 0, tzinfo=timezone.utc)
REAL_SEED_SHA = "1f366329b77be652ca53c6a8c0a713e15f1f6100ab2521a2ca5bac87844137ab"


def read_json(path):
    with open(path) as fh:
        return json.load(fh)


def sha_of(path: str) -> str:
    with open(path, "rb") as fh:
        return hashlib.sha256(fh.read()).hexdigest()


def text_of_file(path: str) -> str:
    with open(path) as fh:
        return fh.read()


# ── fixtures ─────────────────────────────────────────────────────────────────────────────

_EVENT_CLOCK = [datetime(2026, 12, 14, 0, 0, 0, tzinfo=timezone.utc)]


def shim_line(session: str, arm: str, event: str, limit, t: str | None = None) -> dict:
    """One arm-log line as the shim's `ArmLog.write` builds it: keys in this order, compact JSON."""
    if t is None:
        _EVENT_CLOCK[0] += timedelta(seconds=1)
        t = _EVENT_CLOCK[0].strftime("%Y-%m-%dT%H:%M:%SZ")
    return {"t": t, "session": session, "arm": arm, "event": event, "limit": limit}


def event_name(t: str, pid: int = 4242, seq: int = 0) -> str:
    return f"{t.replace('-', '').replace(':', '')}-{pid}-{seq:06d}.json"


def write_event(d: str, line: dict, name: str | None = None) -> str:
    """A file as the shim writes it: JSON.stringify (compact, insertion order) plus a newline, 0600."""
    p = os.path.join(d, name or event_name(line["t"]))
    with open(p, "w", encoding="ascii") as fh:
        fh.write(json.dumps(line, separators=(",", ":")) + "\n")
    os.chmod(p, 0o600)
    return p


def shim_log(parent: str, events: list) -> str:
    """The shim's log directory (0700) with one 0600 file per (session, arm, event, limit)."""
    d = os.path.join(parent, "shim-arm")
    os.makedirs(d, exist_ok=True)
    os.chmod(d, 0o700)
    for seq, ev in enumerate(events):
        line = shim_line(*ev)
        write_event(d, line, event_name(line["t"], seq=seq))
    return d


def deploy_receipt(data_dir: str, live_at: str) -> None:
    with open(os.path.join(data_dir, "limit-arm-deploy.json"), "w") as fh:
        json.dump({"live_at": live_at, "pr": 221, "switch": "fixture"}, fh)
    os.chmod(os.path.join(data_dir, "limit-arm-deploy.json"), 0o600)


def census_session(n: int, root: str, *, search: bool, index: bool = True, worker: bool = False,
                   cwd: str | None = None, command_first: bool = False) -> str:
    """The index decision is an Edit (Amendment 2: edit or agent only); `command_first` puts a mutating
    command before it, which only the broad decision (an F0-a sensitivity reading) would take."""
    t = Transcript(sid(n), START + timedelta(minutes=10 * n), cwd=cwd or f"/Users/x/{SENTINEL}/repo")
    t.delta(0, T2_BLOCK)
    if worker:
        t.prompt(0.1, f"<teammate-message>{SENTINEL}</teammate-message>", agentName="w", promptSource="sdk")
    else:
        t.prompt(0.1, f"\x1b]0;{SENTINEL}\x07typed {SENTINEL} \x1b[31mred\x1b[0m", promptSource="typed")
    t.rec(0.2, "assistant", message={"id": f"m-a{n}", "role": "assistant",
                                     "content": [{"type": "text", "text": f"planning {SENTINEL}"}]})
    t.use(1, f"r{n}", "Read", {"file_path": f"/Users/x/{SENTINEL}.md"})
    t.rec(1.1, "user", message={"role": "user", "content": [
        {"type": "tool_result", "tool_use_id": f"r{n}", "content": f"file body {SENTINEL}"}]})
    t.use(1.5, f"g{n}", "Grep", {"pattern": SENTINEL})
    t.rec(1.6, "user", message={"role": "user", "content": [
        {"type": "tool_result", "tool_use_id": f"g{n}", "is_error": True, "content": f"grep error {SENTINEL}"}]})
    if search:
        t.use(2, f"s{n}", "mcp__nox-mem__nox_mem_search", {"query": f"{NOXQUERY} {SENTINEL}"})
        t.rec(2.1, "user", message={"role": "user", "content": [
            {"type": "tool_result", "tool_use_id": f"s{n}",
             "content": f"#1 [{NOXRESULT}] remembered {SENTINEL}\n#2 [x] y"}]})
        t.rec(2.2, "assistant", message={"id": f"m-b{n}", "role": "assistant",
                                         "content": [{"type": "text", "text": f"after search {NOXRESULT}"}]})
    if command_first:
        t.use(2.8, f"c{n}", "Bash", {"command": f"git commit -m {SENTINEL}"})
    if index:
        t.use(3, f"b{n}", "Edit", {"file_path": f"/Users/x/{DECISION}-{SENTINEL}.py", "old_string": SENTINEL,
                                  "new_string": SENTINEL})
    t.use(5, f"e{n}", "Read", {"file_path": f"/Users/x/{SENTINEL}.py"})
    t.write(root)
    return sid(n)


def make_package(dst: str, seed_sha: str) -> str:
    """A copy of the package: same code; the window moved into the past; PROTOCOL.md registers the test seed."""
    pkg = os.path.join(dst, "pkg")
    os.makedirs(pkg)
    for f in glob.glob(os.path.join(PKG, "*.py")) + glob.glob(os.path.join(PKG, "*.json")):
        shutil.copy(f, pkg)
    rules = read_json(os.path.join(pkg, "f0_rules.json"))
    rules["periods"]["window"] = list(TEST_WINDOW)
    with open(os.path.join(pkg, "f0_rules.json"), "w") as fh:
        json.dump(rules, fh)
    sha = lambda f: hashlib.sha256(open(os.path.join(pkg, f), "rb").read()).hexdigest()  # noqa: E731
    with open(os.path.join(pkg, "PROTOCOL.md"), "w") as fh:  # the seed, and the copy's files as the release
        fh.write(f"test stub; census seed sha256 `{seed_sha}`\n\n**F4-v4**, test copy\n\n| file | sha256 |\n"
                 f"|---|---|\n" + "".join(f"| `{f}` | `{sha(f)}` |\n" for f in
                                           ("f0_extract.py", "f0_record.schema.json", "f0_rules.json")) + "\n")
    return pkg


def make_data(dst: str, seed: bytes = TEST_SEED, stage0_pass: bool = True, pkg: str | None = None) -> str:
    """`pkg`: the package copy whose extractor, rules and schema the item-6 pass was labelled with
    (`stage0_checks.py status` counts an item-6 pass only from a re-check of round 2 or later with 20
    labels, >= 19 agreements and the files of the release registered last; Amendment 2)."""
    data = os.path.join(dst, "data")
    os.makedirs(os.path.join(data, "stage0"), mode=0o700)
    os.chmod(data, 0o700)

    def put(rel, body: bytes):
        p = os.path.join(data, rel)
        with open(p, "wb") as fh:
            fh.write(body)
        os.chmod(p, 0o600)
    put("census-seed.bin", seed)
    put("expected-t2.sha256", (T2_DIGEST + "\n").encode())
    put("pilot-ids.txt", (sid(9) + "\n").encode())
    if stage0_pass:
        ok = json.dumps({"result": "pass", "run_utc": "2026-12-14T12:00:00Z"}).encode()
        for name in ("pilot-strata-1.json", "receipt-item3-1.json", "trace-preflight-1.json",
                     "receipt-item5-1.json", "receipt-item7-1.json"):
            put(os.path.join("stage0", name), ok)
        sha = lambda f: hashlib.sha256(open(os.path.join(pkg or PKG, f), "rb").read()).hexdigest()  # noqa: E731
        put(os.path.join("stage0", "pilot-index-1.json"), json.dumps(
            {"result": "pass", "run_utc": "2026-12-14T12:00:00Z", "draw": "recheck", "round": 2, "labelled": 20,
             "agree": 20, "release": "F4-v4", "extractor_sha256": sha("f0_extract.py"),
             "rules_sha256": sha("f0_rules.json"), "schema_sha256": sha("f0_record.schema.json")}).encode())
        put(os.path.join("stage0", "receipt-item2-1.json"), json.dumps(
            {"case_status": {"reconnected": "pass", "resumed": "pass", "worker": "pass"}}).encode())
    return data


def make_copy_db(dirpath: str, at: datetime) -> str:
    os.makedirs(dirpath, exist_ok=True)
    path = os.path.join(dirpath, f"daily-main-main-{at.strftime('%Y%m%d%H%M%S')}-123-abc.db")
    con = sqlite3.connect(path)
    con.execute("CREATE TABLE chunks (id INTEGER PRIMARY KEY, source_file TEXT, chunk_text TEXT)")
    con.execute("INSERT INTO chunks (source_file, chunk_text) VALUES (?, ?)",
                (f"/m/{SENTINEL}.md", f"the fact {SENTINEL} was decided"))
    con.commit()
    con.close()
    return path


def screens(out: bytes) -> list:
    """The pseudo-terminal output split at every clear (screen and scrollback)."""
    return out.split(census.CLEAR.encode())


# ── unit: sampling, seed, protocol registration ──────────────────────────────────────────

class SampleTests(unittest.TestCase):
    def test_threshold_is_the_frozen_one(self):
        self.assertEqual(census.THRESHOLD, math.floor(0.85 * 2 ** 32))
        self.assertEqual(census.THRESHOLD, ce.THRESHOLD)
        plan = read_json(os.path.join(PKG, "f0-planning-2026-12-13.json"))
        self.assertEqual(plan["sampling"]["inclusion_threshold_uint32"], census.THRESHOLD)
        with open(os.path.join(PKG, "PROTOCOL.md"), encoding="utf-8") as fh:
            self.assertIn("3,650,722,201 = floor(0.85 × 2^32)", fh.read())

    def test_protocol_registers_the_census_seed_once(self):
        """Amendment 1: one sha256, in §5 and in §12, and the tool reads exactly that value."""
        self.assertEqual(census.registered_seed_sha(), REAL_SEED_SHA)
        with open(os.path.join(PKG, "PROTOCOL.md"), encoding="utf-8") as fh:
            text = fh.read()
        self.assertEqual(len(census.SEED_SHA_RE.findall(text)), 2)
        self.assertIn("**Amendment 1 (2026-12-13), operational: the census seed.**", text)

    def test_in_sample_is_hmac_of_the_session_id(self):
        s = sid(1)
        d = __import__("hmac").new(TEST_SEED, s.encode("ascii"), hashlib.sha256).digest()
        self.assertEqual(census.in_sample(TEST_SEED, s), int.from_bytes(d[:4], "big") < 3_650_722_201)
        rng = random.Random(7)
        ids = ["%08x-%04x-4%03x-8%03x-%012x" % (rng.getrandbits(32), rng.getrandbits(16), rng.getrandbits(12),
                                                 rng.getrandbits(12), rng.getrandbits(48)) for _ in range(4000)]
        rate = sum(census.in_sample(TEST_SEED, i) for i in ids) / len(ids)
        self.assertLess(abs(rate - 0.85), 4 * math.sqrt(0.85 * 0.15 / 4000))
        self.assertEqual([census.in_sample(TEST_SEED, i) for i in ids[:50]],
                         [census.in_sample(TEST_SEED, i) for i in ids[:50]])

    def test_read_seed_refusals(self):
        with tempfile.TemporaryDirectory() as d:
            reg = hashlib.sha256(TEST_SEED).hexdigest()
            with self.assertRaises(census.Refusal):
                census.read_seed(d, reg)                      # missing
            p = os.path.join(d, census.SEED_FILE)
            with open(p, "wb") as fh:
                fh.write(TEST_SEED)
            os.chmod(p, 0o644)
            with self.assertRaises(census.Refusal):
                census.read_seed(d, reg)                      # not 0600
            os.chmod(p, 0o600)
            self.assertEqual(census.read_seed(d, reg), TEST_SEED)
            with self.assertRaises(census.Refusal):
                census.read_seed(d, REAL_SEED_SHA)            # another seed than the registered one
            with open(p, "wb") as fh:
                fh.write(b"x" * 31)
            with self.assertRaises(census.Refusal):
                census.read_seed(d, reg)                      # malformed

    def test_arm_from_the_shim_log(self):
        with tempfile.TemporaryDirectory() as t:
            d = shim_log(t, [(sid(1), "L10", "spawn", None), (sid(1), "L10", "default_injected", 10),
                             (sid(2), "L5", "spawn", None), (sid(2), "L5", "default_l5", None),
                             (sid(2), "L5", "explicit_passthrough", 7), (sid(2), "L5", "explicit_passthrough", None),
                             (sid(3), "L5", "spawn", None), (sid(3), "L10", "spawn", None),
                             (sid(4), "none", "pre_live", None), (sid(5), "none", "refused_trace", None)])
            with open(os.path.join(d, ".20261214T000000Z-1-000099.tmp"), "w") as fh:  # an in-flight write: skipped
                fh.write("{")
            os.chmod(os.path.join(d, ".20261214T000000Z-1-000099.tmp"), 0o600)
            events = census.read_arm_log(d)
        self.assertEqual(len(events), 10)
        live = datetime(2026, 12, 13, 23, 59, 54, tzinfo=timezone.utc)
        after, before = live + timedelta(hours=1), live - timedelta(hours=1)
        self.assertEqual(census.arm_of(None, sid(1), after, live), "not_live")
        self.assertEqual([census.arm_of(events, sid(i), after, live) for i in (1, 2, 3, 4, 5, 6)],
                         ["L10", "L5", "contaminated", "pre_live", "refused_trace", "no_log"])
        self.assertEqual(census.arm_of(events, sid(6), before, live), "pre_live")   # older session, no reconnect
        self.assertEqual(census.arm_of(events, sid(6), live, live), "pre_live")     # the shim's `<=`
        self.assertEqual(census.arm_of(events, sid(1), before, live), "L10")        # its own events win
        self.assertTrue(set(census.ARM_EVENT_ARMS) and all(
            a in ce.ARM for a in ("not_live", "pre_live", "L5", "L10", "contaminated", "no_log", "refused_trace")))

    def test_arm_log_fails_closed(self):
        good = (sid(1), "L10", "default_injected", 10)
        g = lambda **kw: dict(shim_line(*good), **kw)  # noqa: E731
        bad_lines = {
            "extra key": (g(note=SENTINEL), "keys other than"),
            "missing key": ({k: v for k, v in g().items() if k != "limit"}, "keys other than"),
            "session_id instead of session": ({("session_id" if k == "session" else k): v for k, v in g().items()},
                                              "keys other than"),
            "bad session": (g(session=SENTINEL), "session outside"),
            "bad t": (g(t="2026-12-14T00:00:00.123Z"), "t outside"),
            "unknown event": (g(event=SENTINEL), "outside the shim's enums"),
            "arm against its event": (g(arm="L5"), "outside the shim's enums"),
            "none arm on spawn": (shim_line(sid(1), "none", "spawn", None), "outside the shim's enums"),
            "limit on spawn": (shim_line(sid(1), "L5", "spawn", 10), "limit outside"),
            "injected limit not 10": (shim_line(sid(1), "L10", "default_injected", 5), "limit outside"),
            "string limit": (shim_line(sid(1), "L10", "explicit_passthrough", "10"), "limit outside"),
            "boolean limit": (shim_line(sid(1), "L10", "explicit_passthrough", True), "limit outside"),
            "limit above the schema": (shim_line(sid(1), "L10", "explicit_passthrough", 1001), "limit outside"),
        }
        for why, (line, msg) in bad_lines.items():
            with tempfile.TemporaryDirectory() as t, self.subTest(why=why):
                d = shim_log(t, [good])
                stamp = line.get("t") if census.ARM_UTC_RE.match(str(line.get("t"))) else "2026-12-14T09:00:00Z"
                write_event(d, line, name=event_name(stamp, seq=1))
                with self.assertRaises(census.Refusal) as cm:
                    census.read_arm_log(d)
                self.assertIn(msg, str(cm.exception))
                self.assertNotIn(SENTINEL, str(cm.exception))
        raw_files = {
            "two lines": ((json.dumps(g()) + "\n") * 2, "exactly one line"),
            "no final newline": (json.dumps(g()), "exactly one line"),
            "not JSON": (SENTINEL + "\n", "not JSON"),
            "a list": ("[1]\n", "keys other than"),
            "not ASCII": (json.dumps(g())[:-1] + ', "x": "\u00e9"}\n', "not ASCII"),
            "too large": (json.dumps(g(pad="x" * 600)) + "\n", "not a 0600 event file"),
        }
        for why, (body, msg) in raw_files.items():
            with tempfile.TemporaryDirectory() as t, self.subTest(why=why):
                d = shim_log(t, [good])
                p = os.path.join(d, event_name("2026-12-14T09:00:00Z", seq=1))
                with open(p, "w", encoding="utf-8") as fh:
                    fh.write(body)
                os.chmod(p, 0o600)
                with self.assertRaises(census.Refusal) as cm:
                    census.read_arm_log(d)
                self.assertIn(msg, str(cm.exception))
                self.assertNotIn(SENTINEL, str(cm.exception))
        with tempfile.TemporaryDirectory() as t:
            d = shim_log(t, [good])
            with self.assertRaises(census.Refusal):
                census.read_arm_log(os.path.join(t, "absent"))                     # missing directory
            name = os.listdir(d)[0]
            os.rename(os.path.join(d, name), os.path.join(d, "20261214T000000Z-1-000000.json"))
            with self.assertRaises(census.Refusal):
                census.read_arm_log(d)                                             # t differs from the name
            os.rename(os.path.join(d, "20261214T000000Z-1-000000.json"), os.path.join(d, name))
            self.assertEqual(len(census.read_arm_log(d)), 1)
            os.chmod(os.path.join(d, name), 0o644)
            with self.assertRaises(census.Refusal):
                census.read_arm_log(d)                                             # not 0600
            os.chmod(os.path.join(d, name), 0o600)
            os.chmod(d, 0o755)
            with self.assertRaises(census.Refusal):
                census.read_arm_log(d)                                             # directory not 0700
            os.chmod(d, 0o700)
            with open(os.path.join(d, "notes.txt"), "w") as fh:
                fh.write("x")
            with self.assertRaises(census.Refusal):
                census.read_arm_log(d)                                             # a foreign file
            os.unlink(os.path.join(d, "notes.txt"))
            os.symlink(os.path.join(d, name), os.path.join(d, "20261214T000001Z-1-000002.json"))
            with self.assertRaises(census.Refusal):
                census.read_arm_log(d)                                             # a symlink, not a file
            os.unlink(os.path.join(d, "20261214T000001Z-1-000002.json"))
            link = os.path.join(t, "link")
            os.symlink(d, link)
            with self.assertRaises(census.Refusal):
                census.read_arm_log(link)                                          # a symlinked directory

    def test_live_at_from_the_deploy_receipt(self):
        with tempfile.TemporaryDirectory() as d:
            with self.assertRaises(census.Refusal):
                census.read_live_at(d)
            for bad in ({"live_at": "2026-12-13 23:59:54"}, {"live_at": None}, [], {"other": 1}):
                with open(os.path.join(d, census.ARM_DEPLOY), "w") as fh:
                    json.dump(bad, fh)
                with self.assertRaises(census.Refusal):
                    census.read_live_at(d)
            deploy_receipt(d, "2026-12-13T23:59:54Z")
            self.assertEqual(census.read_live_at(d), datetime(2026, 12, 13, 23, 59, 54, tzinfo=timezone.utc))


# ── unit: what the screens show ──────────────────────────────────────────────────────────

class ScreenTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        cls.root = os.path.join(cls.tmp.name, "projects")
        census_session(1, cls.root, search=True)
        census_session(2, cls.root, search=False)
        census_session(3, cls.root, search=True, command_first=True)
        rules = census.Rules(census.load_json(census.f0_extract.RULES_PATH))
        cls.rules = rules
        now = START + timedelta(days=3)
        cls.views = {}
        for n in (1, 2, 3):
            paths = glob.glob(os.path.join(cls.root, "*", sid(n) + ".jsonl"))
            cls.views[n] = census.view(sid(n), paths, rules, T2_DIGEST, [], now, TEST_SEED)

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def text_of(self, items):
        return "\n".join(census.render_items(items)) + "".join(census.item_full(i) for i in items)

    def test_screen1_only_owner_messages_before_the_decision(self):
        items = census.screen1_items(self.views[1])
        self.assertEqual([i["head"] for i in items], ["Você"])
        txt = self.text_of(items)
        self.assertNotIn(DECISION, txt)
        self.assertNotIn(NOXRESULT, txt)
        self.assertNotIn("planning", txt)

    def test_screen2_hides_searches_behind_one_fixed_block(self):
        real, decoy = (census.screen2_items(self.views[n]) for n in (1, 2))
        for items in (real, decoy):
            blocks = [i for i in items if i.get("block")]
            self.assertEqual(len(blocks), 1)
            self.assertEqual(blocks[0]["text"], census.BLOCK)
            txt = self.text_of(items)
            self.assertNotIn(NOXRESULT, txt)
            self.assertNotIn(NOXQUERY, txt)
            self.assertNotIn("nox_mem", txt)
            self.assertNotIn(DECISION, txt)                   # the decision itself waits for the reveal
            self.assertIn("grep error", txt)                  # earlier non-nox-mem results are shown
        # the real block sits where the first nox-mem call was (after Read and Grep)
        self.assertEqual([i["head"] for i in real], ["Você", "Agente", "Ação", "Ação", ""])
        # the decoy sits at the HMAC slot; agent text after it is part of the block in both cases
        slot = census.decoy_slot(TEST_SEED, sid(2), 4 + 1)
        self.assertTrue(decoy[slot].get("block"))
        self.assertFalse(any(i["head"] == "Agente" for i in decoy[slot + 1:]))
        self.assertEqual(len(census.BLOCK), len(census.BLOCK.strip()))

    def test_reveal_shows_the_decision_and_what_was_delivered(self):
        rec = {"index_kind": "edit", "exposure_at_index": "verified", "exposure_horizon": "verified",
               "timely_attempted": True, "timely_executed": True, "timely_delivered": True, "searches_attempted": 1}
        txt = self.text_of(census.screen3_items(self.views[1], rec))
        self.assertIn(DECISION, txt)
        self.assertIn(NOXRESULT, txt)
        self.assertIn("antes da decisão", txt)

    def test_a_command_is_not_the_index_decision(self):
        """Amendment 2: the census reads the PRIMARY index decision (edit or agent). A mutating command
        before it is an earlier action shown on screen 2, not the decision; the broad predicate would
        have taken it."""
        v = self.views[3]
        self.assertEqual(v["index"]["block"]["name"], "Edit")
        cmd = next(it["block"] for it in v["items"] if it["t"] == "call" and it["block"].get("name") == "Bash")
        self.assertIsNone(self.rules.index_kind("Bash", cmd["input"]))
        self.assertEqual(self.rules.index_kind_broad("Bash", cmd["input"]), "bash_mutating")
        self.assertIn("git commit", self.text_of(census.screen2_items(v)))
        self.assertNotIn(DECISION, self.text_of(census.screen2_items(v)))
        self.assertNotIn("git commit", self.text_of(census.screen1_items(v)))
        self.assertEqual(set(census.KIND_PT), {"edit", "agent"})


# ── unit: N2 evidence, read-only ─────────────────────────────────────────────────────────

class N2Tests(unittest.TestCase):
    def test_dated_copy_before_start_read_only(self):
        with tempfile.TemporaryDirectory() as d:
            old = make_copy_db(d, START - timedelta(days=2))
            newer = make_copy_db(d, START - timedelta(hours=9))
            make_copy_db(d, START + timedelta(hours=1))            # after the start: never used
            with open(os.path.join(d, "notes.db"), "w") as fh:    # not a daily-main name: ignored
                fh.write("x")
            at, path = census.copy_before(d, START)
            self.assertEqual(path, newer)
            self.assertIsNone(census.copy_before(d, START - timedelta(days=3)))
            self.assertIsNone(census.copy_before(None, START))
            before = sha_of(path)
            con = census.open_ro(path)
            self.assertEqual(len(census.lookup(con, [SENTINEL])), 1)
            self.assertEqual(census.lookup(con, ["%"]), [])          # LIKE wildcards are escaped
            with self.assertRaises(sqlite3.OperationalError):
                con.execute("DELETE FROM chunks")
            con.close()
            self.assertEqual(sha_of(path), before)
            self.assertFalse(glob.glob(path + "-*"))                 # no -wal / -shm created
            missing = os.path.join(d, "daily-main-main-20261101000000-1-a.db")
            with self.assertRaises(census.Refusal):
                census.open_ro(missing)
            self.assertFalse(os.path.exists(missing))                # never a new empty database
            self.assertTrue(os.path.exists(old))


# ── exporter ─────────────────────────────────────────────────────────────────────────────

def commit_line(n: int, **over) -> dict:
    c = {"kind": "commit", "batch_utc": "2026-12-20T15:00:00Z", "session_id": sid(n), "n1": "yes", "n3": "no",
         "n2b": "yes", "x": "no", "q": "partly", "n2": "not_verifiable", "index_kind": "edit",
         "timely_attempted": "true", "timely_executed": "true", "timely_delivered": "false", "any_search": "true",
         "exposure_at_index": "verified", "exposure_horizon": "verified", "arm": "not_live"}
    c.update(over)
    return c


NA = dict(n1="not_applicable_no_index", n3="not_asked", n2b="not_asked", x="not_asked", q="not_asked",
          n2="not_asked", index_kind="none", timely_attempted="na", timely_executed="na", timely_delivered="na",
          exposure_at_index="no_index_decision", exposure_horizon="unknown", any_search="false")


class ExporterTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.data = os.path.join(self.tmp.name, "data")
        self.copy = os.path.join(self.tmp.name, "copy")

    def tearDown(self):
        self.tmp.cleanup()

    def run_export(self, cmd, lines, extra=()):
        payload = "".join((x if isinstance(x, str) else json.dumps(x)) + "\n" for x in lines)
        return subprocess.run([sys.executable, "-I", EXPORT, cmd, "--data-dir", self.data, *extra],
                              input=payload, capture_output=True, text=True)

    def ok(self, cmd, lines, extra=()):
        p = self.run_export(cmd, lines, extra)
        self.assertEqual(p.returncode, 0, p.stderr)
        self.assertNotIn(SENTINEL, p.stdout + p.stderr)
        return p.stdout

    def batch(self, utc="2026-12-20T15:00:00Z", **snap):
        b = {"kind": "batch", "batch_utc": utc, "seed_sha256": "a" * 64}
        b.update({k: snap.get(k, 0) for k in ce.SNAPSHOT_KEYS})
        return b

    def state(self):
        return read_json(os.path.join(self.data, "census", "census-state.json"))

    def test_flow_counts_only_and_queue_deleted_at_close(self):
        self.ok("open", [self.batch(eligible_on_disk=5)] + [{"kind": "queue", "session_id": sid(i)} for i in range(1, 6)])
        self.ok("commit", [commit_line(1, **NA)])
        for i in (2, 3):
            self.ok("reveal", [{"kind": "reveal", "session_id": sid(i)}])
            self.ok("commit", [commit_line(i)])
        self.ok("reveal", [{"kind": "reveal", "session_id": sid(4)}])   # stopped after the reveal
        st = self.state()
        self.assertEqual(st["queue"], {sid(1): "done", sid(2): "done", sid(3): "done", sid(4): "revealed",
                                       sid(5): "pending"})
        b = st["batches"]["2026-W51"]
        self.assertEqual(b["coverage"]["labelled"], 2)
        self.assertEqual(b["coverage"]["not_applicable_no_index"], 1)
        self.assertEqual(sorted(b["cells"].values()), [1, 2])
        self.assertFalse(any(sid(i) in json.dumps(b) for i in range(1, 6)))  # no session table
        # next week: the stopped reveal is abandoned, the pending one is lost (pruned)
        self.ok("open", [self.batch("2026-12-27T15:00:00Z"), {"kind": "lost", "session_id": sid(5)}])
        cov = self.state()["batches"]["2026-W52"]["coverage"]
        self.assertEqual((cov["abandoned_after_reveal"], cov["lost"]), (1, 1))
        p = self.run_export("report", [])
        self.assertEqual(p.returncode, 3)                                   # no aggregate before close
        self.ok("backup", [], ["--copy-to", self.copy])
        self.ok("close", [])
        st = self.state()
        self.assertNotIn("queue", st)
        self.assertTrue(st["closed"])
        self.assertNotIn(sid(1)[:8], json.dumps(st))
        self.ok("backup", [], ["--copy-to", self.copy])
        self.assertNotIn(sid(1)[:8], text_of_file(os.path.join(self.copy, "census", "census-state.json")))
        modes_private(self, self.data)
        modes_private(self, self.copy)
        for cmd, lines in (("open", [self.batch()]), ("reveal", [{"kind": "reveal", "session_id": sid(6)}])):
            self.assertEqual(self.run_export(cmd, lines).returncode, 3)      # closed is closed
        out = self.ok("report", [])
        self.assertIn("| sampled | labelled |", out)
        self.assertNotRegex(out, r"[0-9a-f]{8}-[0-9a-f]{4}-")

    def test_refuses_text_extra_keys_and_impossible_combinations(self):
        self.ok("open", [self.batch()] + [{"kind": "queue", "session_id": sid(i)} for i in (1, 2)])
        self.ok("reveal", [{"kind": "reveal", "session_id": sid(1)}])
        before = self.state()
        bad = [commit_line(1, n1=SENTINEL), dict(commit_line(1), note=SENTINEL), commit_line(1, session_id=SENTINEL),
               commit_line(1, n1="no", n2="existed"), commit_line(1, timely_delivered="true", timely_executed="false"),
               commit_line(1, index_kind="none"), commit_line(1, q="not_asked"), commit_line(1, **dict(NA, n1="yes")),
               commit_line(2), commit_line(1, batch_utc="2027-01-30T00:00:00Z"), SENTINEL]
        for line in bad:
            p = self.run_export("commit", [line])
            self.assertEqual(p.returncode, 3, line)
            self.assertNotIn(SENTINEL, p.stdout + p.stderr)
        self.assertEqual(self.state(), before)
        self.ok("commit", [commit_line(1)])
        self.assertEqual(self.run_export("commit", [commit_line(1)]).returncode, 3)   # once only
        self.assertEqual(self.run_export("open", [self.batch(), {"kind": "queue", "session_id": sid(1)}]).returncode, 3)
        p = self.run_export("open", [dict(self.batch(), seed_sha256="b" * 64)])
        self.assertEqual(p.returncode, 3)                                         # another seed
        self.assertEqual(scan_tree(self.data), [])


# ── complementary suppression ────────────────────────────────────────────────────────────

def exposed(fam, st) -> list:
    printed = [f for f in fam.funcs if st[f] == "pub"]
    basis = ce._basis([fam.vec[f] for f in printed], None)
    out = [f for f in fam.funcs if fam.value[f] < ce.SMALL and ce._in_span(basis, fam.vec[f], None)]
    for m in fam.funcs:  # non-negativity: a printed margin leaving 0 over hidden cells
        if m[0] != "cell" and st[m] == "pub":
            cells = fam.cells_of(m)
            hidden = [c for c in cells if st[c] != "pub"]
            if hidden and fam.value[m] - sum(fam.value[c] for c in cells if st[c] == "pub") == 0:
                out.append(m)
    return out


class SuppressionTests(unittest.TestCase):
    def test_single_small_cell_gets_a_rectangle(self):
        counts = {("ALL", r, c): v for (r, c), v in zip([(r, c) for r in "abc" for c in "xyz"],
                                                       [1, 5, 7, 4, 6, 8, 9, 3, 10])}
        f = ce.Family("t", list("abc"), list("xyz"), ["ALL"], counts)
        st = ce.suppress([f])["t"]
        hidden = sorted(k[2:] for k, v in st.items() if k[0] == "cell" and v != "pub")
        self.assertEqual(hidden, [("a", "x"), ("a", "y"), ("b", "x"), ("b", "y")])
        self.assertEqual(exposed(f, st), [])
        table = ce.render(f, st, "ALL", {r: r for r in "abc"}, {c: c for c in "xyz"})
        self.assertIn("| a | <3 | — | 7 | 13 |", table)
        self.assertIn("| total | 14 | 14 | 25 | 53 |", table)

    def test_random_tables_with_batches_never_expose_a_small_number(self):
        rng = random.Random(3)
        for trial in range(6):
            weeks = ["2026-W51", "2026-W52", "2027-W01"][: 1 + trial % 3]
            rows, cols = ["yes", "no", "unsure"], ce.F1_COLS[: 3 + trial]
            cnt = {(w, r, c): rng.choice([0, 0, 1, 2, 3, 4, 7, 12]) for w in weeks for r in rows for c in cols}
            fam = ce.Family("f", rows, cols, weeks, cnt)
            st = ce.suppress([fam])["f"]
            self.assertEqual(exposed(fam, st), [], trial)

    def test_shared_margins_agree_across_tables(self):
        rows = ["yes", "no", "unsure"]
        shared = {("row", "ALL", r): ("n1", r) for r in rows}
        shared[("tot", "ALL")] = ("n1", "total")
        a = ce.Family("a", rows, ["p", "q"], ["ALL"], {("ALL", "yes", "p"): 5, ("ALL", "yes", "q"): 6,
                                                       ("ALL", "no", "p"): 2, ("ALL", "no", "q"): 9,
                                                       ("ALL", "unsure", "p"): 4, ("ALL", "unsure", "q"): 4},
                      dict(shared))
        b = ce.Family("b", rows, ["s"], ["ALL"], {("ALL", "yes", "s"): 11, ("ALL", "no", "s"): 11,
                                                  ("ALL", "unsure", "s"): 8}, dict(shared))
        res = ce.suppress([a, b])
        self.assertEqual(exposed(a, res["a"]), [])
        # every N1 margin that b prints or lets one derive counts as printed for a
        basis_b = ce._basis([b.vec[f] for f in b.funcs if res["b"][f] == "pub"], None)
        derivable = {g for f, g in shared.items() if ce._in_span(basis_b, b.vec[f], None)}
        self.assertTrue(derivable)
        printed_a = [f for f in a.funcs if res["a"][f] == "pub"] + [f for f, g in shared.items() if g in derivable]
        basis = ce._basis([a.vec[f] for f in printed_a], None)
        self.assertFalse(ce._in_span(basis, a.vec[("cell", "ALL", "no", "p")], None))

    def test_report_from_a_closed_state(self):
        s = ce.empty_state()
        s["seed_sha256"] = "a" * 64
        rng = random.Random(5)
        for wk in ("2026-W51", "2026-W52"):
            b = ce.batch_entry(s, wk)
            for _ in range(30):
                n1 = rng.choice(["yes", "no", "no", "unsure"])
                c = commit_line(0, n1=n1, n2="not_verifiable",
                                timely_delivered=rng.choice(["true", "false"]),
                                exposure_at_index=rng.choice(["verified", "absent", "unknown"]))
                if c["timely_delivered"] == "true":
                    c["timely_executed"] = c["timely_attempted"] = "true"
                key = ce.cell_key(c)
                b["cells"][key] = b["cells"].get(key, 0) + 1
                b["coverage"]["labelled"] += 1
                b["coverage"]["queued"] += 1
        del s["queue"]
        s["closed"] = True
        ce.validate_state(s)
        text = ce.report_text(s)
        self.assertIn("### batch 2026-W51", text)
        for fam, st in zip(ce.build_families(s), ce.suppress(ce.build_families(s)).values()):
            self.assertEqual(exposed(fam, st), [], fam.name)


# ── the viewer end to end ────────────────────────────────────────────────────────────────

class ViewerEndToEndTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        t = self.tmp.name
        self.root = os.path.join(t, "projects")
        self.sessions = {}
        for n in range(1, 7):
            self.sessions[n] = census_session(n, self.root, search=n % 2 == 1, index=n != 6)
        census_session(7, self.root, search=True, worker=True)                      # worker: not eligible
        census_session(8, self.root, search=True, cwd=f"/tmp/{SENTINEL}")           # excluded
        census_session(9, self.root, search=True)                                   # pilot: out
        self.pkg = make_package(t, hashlib.sha256(TEST_SEED).hexdigest())
        self.data = make_data(t, pkg=self.pkg)
        self.copy = os.path.join(t, "copy")
        self.settings = os.path.join(t, "settings.json")
        with open(self.settings, "w") as fh:
            fh.write("{}")
        self.mcp = os.path.join(t, "mcp", "*.jsonl")
        os.makedirs(os.path.dirname(self.mcp))
        self.sampled = [n for n in range(1, 7) if census.in_sample(TEST_SEED, sid(n))]
        self.with_index = [n for n in self.sampled if n != 6]

    def tearDown(self):
        self.tmp.cleanup()

    def argv(self, *extra):
        return [sys.executable, "-I", os.path.join(self.pkg, "census.py"), "batch", "--data-dir", self.data,
                "--copy-to", self.copy, "--projects-root", self.root, "--mcp-glob", self.mcp,
                "--settings", self.settings, *extra]

    def state(self):
        return read_json(os.path.join(self.data, "census", "census-state.json"))

    def test_fixture_samples_both_kinds(self):
        self.assertGreaterEqual(len([n for n in self.with_index if n % 2 == 1]), 1)
        self.assertGreaterEqual(len([n for n in self.with_index if n % 2 == 0]), 1)

    def test_refusals(self):
        p = subprocess.run(self.argv(), capture_output=True, text=True, env=CLEAN_ENV, input="")
        self.assertEqual(p.returncode, 3)
        for name in ("CLAUDECODE", "CLAUDE_CODE_SESSION_ID", "CI"):
            rc, out = run_in_pty(self.argv(), "", dict(CLEAN_ENV, **{name: "1"}), timeout=30)
            self.assertEqual(rc, 3)
            self.assertNotIn(SENTINEL.encode(), out)
        os.chmod(os.path.join(self.data, "census-seed.bin"), 0o600)
        with open(os.path.join(self.pkg, "PROTOCOL.md"), "w") as fh:
            fh.write(f"census seed sha256 `{REAL_SEED_SHA}`\n")                   # not the seed on disk
        rc, out = run_in_pty(self.argv(), "", CLEAN_ENV, timeout=30)
        self.assertEqual(rc, 3)
        self.assertIn(b"differs from the one registered", out)
        self.assertFalse(os.path.exists(os.path.join(self.data, "census")))

    def test_refuses_before_stage0_passes(self):
        shutil.rmtree(os.path.join(self.data, "stage0"))
        rc, out = run_in_pty(self.argv(), "", CLEAN_ENV, timeout=30)
        self.assertEqual(rc, 3)
        self.assertIn(b"stage 0 has not passed", out)
        self.assertFalse(os.path.exists(os.path.join(self.data, "census")))

    def test_batch_end_to_end(self):
        answers = "n\np\nv 1\n9\n" + "1\n1\n2\n2\n1\n" * len(self.with_index)
        rc, out = run_in_pty(self.argv(), answers, CLEAN_ENV)
        self.assertEqual(rc, 0, out[-600:])
        self.assertIn(b"\x1b[3J", out)
        self.assertIn(SENTINEL.encode(), out)                         # shown on screen...
        self.assertNotIn(b"\x1b]0;" + SENTINEL.encode(), out)         # ...without its control sequences
        chunks = screens(out)
        self.assertGreaterEqual(sum(b"tela 2 de 3" in c for c in chunks), 3 * len(self.with_index))
        self.assertEqual(sum(b"REVELA" in c for c in chunks), len(self.with_index))
        self.assertTrue(any(NOXRESULT.encode() in c for c in chunks if b"REVELA" in c))
        for chunk in chunks:                                          # searches hidden until the reveal
            if b"tela 1 de 3" in chunk or b"tela 2 de 3" in chunk:
                self.assertNotIn(NOXRESULT.encode(), chunk)
                self.assertNotIn(NOXQUERY.encode(), chunk)
                self.assertNotIn(b"nox_mem", chunk)
            if b"tela 2 de 3" in chunk:
                self.assertEqual(chunk.count(census.BLOCK.encode()), 1)
        self.assertEqual(scan_tree(self.data), [])                    # ...and never written
        self.assertEqual(scan_tree(self.copy), [])
        modes_private(self, self.data)
        modes_private(self, self.copy)
        st = self.state()
        self.assertEqual(set(st["queue"]), {sid(n) for n in self.sampled})
        self.assertTrue(all(v == "done" for v in st["queue"].values()))
        (wk, b), = st["batches"].items()
        self.assertEqual(b["coverage"]["labelled"], len(self.with_index))
        self.assertEqual(b["coverage"]["not_applicable_no_index"], int(6 in self.sampled))
        self.assertEqual(b["snapshot"]["pilot_excluded"], 1)
        self.assertEqual(b["snapshot"]["eligible_on_disk"], 6)
        keys = [ce.parse_cell_key(k) for k in b["cells"]]
        lab = [k for k in keys if k["n1"] == "yes"]
        self.assertTrue(all((k["n3"], k["n2b"], k["x"], k["q"], k["n2"]) == ("yes", "no", "no", "yes",
                                                                             "not_verifiable") for k in lab))
        self.assertEqual({k["timely_delivered"] for k in lab},
                         {"true", "false"} if len(lab) > 1 else {k["timely_delivered"] for k in lab})
        with open(os.path.join(self.copy, "census", "census-state.json"), "rb") as a, \
                open(os.path.join(self.data, "census", "census-state.json"), "rb") as b2:
            self.assertEqual(a.read(), b2.read())
        # a second run finds nothing new and shows no session
        rc, out = run_in_pty(self.argv(), "", CLEAN_ENV, timeout=60)
        self.assertEqual(rc, 0, out[-400:])
        self.assertNotIn(b"tela 1 de 3", out)

    def test_abort_before_and_after_the_reveal(self):
        first = self.with_index[0]
        rc, _ = run_in_pty(self.argv(), "1\n1\n\x04", CLEAN_ENV, timeout=60)  # stops inside screen 2
        self.assertEqual(rc, 4)
        st = self.state()
        self.assertEqual(sum(v == "pending" for v in st["queue"].values()) + sum(
            v == "done" for v in st["queue"].values()), len(self.sampled))
        self.assertNotIn("revealed", st["queue"].values())
        rc, _ = run_in_pty(self.argv(), "1\n1\n2\n2\n\x04", CLEAN_ENV, timeout=60)  # stops at Q, after the reveal
        self.assertEqual(rc, 4)
        self.assertIn("revealed", self.state()["queue"].values())
        rc, out = run_in_pty(self.argv(), "1\n1\n2\n2\n1\n" * len(self.with_index), CLEAN_ENV)
        self.assertEqual(rc, 0, out[-400:])
        cov = list(self.state()["batches"].values())[0]["coverage"]
        self.assertEqual(cov["abandoned_after_reveal"], 1)
        self.assertEqual(cov["labelled"], len(self.with_index) - 1)
        self.assertEqual(scan_tree(self.data), [])
        del first

    def test_refuses_without_the_arm_log_once_the_arm_is_deployed(self):
        deploy_receipt(self.data, "2026-11-22T12:35:00Z")
        rc, out = run_in_pty(self.argv(), "", CLEAN_ENV, timeout=30)
        self.assertEqual(rc, 3)
        self.assertIn(b"pass --arm-log", out)
        self.assertFalse(os.path.exists(os.path.join(self.data, "census")))
        bad = shim_log(self.tmp.name, [(sid(4), "L10", "spawn", None)])
        write_event(bad, dict(shim_line(sid(4), "L10", "spawn", None), session_id=sid(4)))  # an extra key
        rc, out = run_in_pty(self.argv("--arm-log", bad), "", CLEAN_ENV, timeout=30)
        self.assertEqual(rc, 3)
        self.assertIn(b"arm log: keys other than", out)
        self.assertFalse(os.path.exists(os.path.join(self.data, "census")))   # refused before any write

    def test_arm_flags_from_the_shim_log(self):
        # go-live between sessions 3 (12:30) and 4 (12:40): 1 and 3 are older (pre_live by start, no line),
        # 2 is older and reconnected (pre_live line), 4 L10, 5 L5, 6 a new session with no line (no_log)
        deploy_receipt(self.data, "2026-11-22T12:35:00Z")
        log = shim_log(self.tmp.name, [(sid(2), "none", "pre_live", None), (sid(4), "L10", "spawn", None),
                                       (sid(4), "L10", "default_injected", 10), (sid(5), "L5", "spawn", None),
                                       (sid(5), "L5", "default_l5", None)])
        rc, out = run_in_pty(self.argv("--arm-log", log), "1\n1\n2\n2\n1\n" * len(self.with_index), CLEAN_ENV)
        self.assertEqual(rc, 0, out[-600:])
        want = {1: "pre_live", 2: "pre_live", 3: "pre_live", 4: "L10", 5: "L5", 6: "no_log"}
        got = {}
        for b in self.state()["batches"].values():
            for k, n in b["cells"].items():
                arm = ce.parse_cell_key(k)["arm"]
                got[arm] = got.get(arm, 0) + n
        expected = {}
        for n in self.sampled:
            expected[want[n]] = expected.get(want[n], 0) + 1
        self.assertEqual(got, expected)
        self.assertEqual(scan_tree(self.data), [])

    def test_n2_lookup_in_a_dated_copy(self):
        copies = os.path.join(self.tmp.name, "copies")
        db = make_copy_db(copies, START - timedelta(hours=6))
        h = sha_of(db)
        per = f"1\n1\n2\n2\n1\n{SENTINEL}\n\n1\n"
        rc, out = run_in_pty(self.argv("--n2-copies", copies), per * len(self.with_index), CLEAN_ENV)
        self.assertEqual(rc, 0, out[-600:])
        self.assertIn(b"the fact " + SENTINEL.encode(), out)
        self.assertEqual(sha_of(db), h)
        self.assertEqual(sorted(os.listdir(copies)), [os.path.basename(db)])
        self.assertEqual(scan_tree(self.data), [])
        b = list(self.state()["batches"].values())[0]
        self.assertTrue(all(ce.parse_cell_key(k)["n2"] == "existed" for k in b["cells"]
                            if ce.parse_cell_key(k)["n1"] == "yes"))


if __name__ == "__main__":
    unittest.main()
