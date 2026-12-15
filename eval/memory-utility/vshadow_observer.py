#!/usr/bin/env python3
"""V-shadow observer (PROTOCOL §7, owner decision F6: read-only, 14 days, no change to delivery).

Standard library only, Python >= 3.9 (the Mac's /usr/bin/python3 under launchd). It runs ON THE MAC, every
15 minutes from launchd, and reads the production host over ssh. Nothing is installed or written there:
each call sends a short read-only Python program on the ssh stdin (`python3 -I -B -`: no bytecode is
written even as root), which opens files
with O_RDONLY only, never opens SQLite, never calls the nox-mem API, MCP or CLI (no access count,
salience or telemetry moves), and prints integers, booleans, enums and sha256 digests. The brief text,
transcripts and prompts are read in memory on the host and never cross the ssh link.

Two jobs in one `tick`:

  brief   every tick until the window ends: per agent, the brief file's presence, bytes, characters,
          items, mtime and two digests (whole file; content without the generation time and item ages),
          turned on the Mac into HMACs under a local key; change indicators against the previous
          observation. File: `vshadow/brief/<day>.jsonl`.
  runs    once per UTC day, from 00:30 of the next day: every API request of every VPS agent in the
          day (run key = agent, session id, request id, deduplicated on the host across the three
          transcript roots and never sent), with its run class, its usage tokens and, joined on the Mac
          with the observations, the presence class and the brief version in force at its start.
          Files: `vshadow/runs/<day>.jsonl` (one closed record per run: no key, no time, no text) and
          `vshadow/runs/<day>.summary.json` (counts).

Presence (§7). The transcripts do not record the system prompt (checked 2026-12-13: no transcript changed
in the previous 24 h holds the comment line every brief file starts with), so no run can be *verified*
present or absent. A run is **inferred** when the
platform appends on every run (the `bootstrap-extra-files` hook lists `brief/MEMORY.md`, and the
claude-cli backend has `systemPromptWhen: "always"` with `--append-system-prompt-file`; both re-read
each day) and an observation within 20 minutes of the run start shows the file non-empty with a
version written at or before the start; otherwise **unknown**. Approximate tokens = characters / 4,
rounded (F7 = no).

Window: 14 days from the first tick (`vshadow/schedule.json`, never overwritten). After the last day
is collected the observer writes `vshadow/closed.json`, stops collecting for good and unloads its own
launchd job. Every file is written whole under a 0600 temporary name, fsynced and renamed; completed
days are copied to the second location and verified by sha256 recomputed there (§8).

    vshadow_observer.py tick      --data-dir DIR --copy-dir DIR [--host H] [--ssh ssh]
    vshadow_observer.py install   --data-dir DIR --copy-dir DIR --host H
    vshadow_observer.py uninstall
stdout: counts only. Exit: 0 pass, 1 a stage failed (receipt written), 3 refused (nothing written).
The host comes from `--host` or `NOX_VSHADOW_HOST` and is never written by this program, except in the
launchd plist that `install` puts in ~/Library/LaunchAgents (outside every repository).
"""
from __future__ import annotations

import argparse
import hashlib
import hmac
import json
import os
import plistlib
import re
import shutil
import subprocess
import sys
from datetime import datetime, timedelta, timezone

AGENTS = ("main", "nox", "atlas", "boris", "cipher", "forge", "lex")
RUN_CLASSES = ("heartbeat", "scheduled", "human", "other", "unclassified")
PRESENCE = ("verified_present", "verified_absent", "inferred", "unknown")
WINDOW = timedelta(days=14)
PRESENCE_MARGIN_S = 20 * 60  # the brief is rewritten every 15 minutes
COLLECT_AFTER = timedelta(minutes=30)
SSH_TIMEOUT_S = 900
LABEL = "com.toto.memory-utility.vshadow"
KEY_FILE = "vshadow-key.bin"
SUB = "vshadow"
UTC_RE = re.compile(r"^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}Z$")
DAY_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")
HEX_RE = re.compile(r"^[0-9a-f]{64}$")


class Refusal(Exception):
    """A precondition failed; nothing was written."""


# ── the program sent to the host (read-only; prints integers, booleans, enums and digests) ───────────

REMOTE = r'''
import glob, hashlib, json, os, re, sys
from datetime import datetime
MODE, ROOT = sys.argv[1], sys.argv[2]
def P(p):
    return os.path.join(ROOT, p.lstrip("/"))
def rd(p):
    fd = os.open(p, os.O_RDONLY)
    try:
        parts = []
        while True:
            b = os.read(fd, 1 << 20)
            if not b:
                break
            parts.append(b)
        st = os.fstat(fd)
    finally:
        os.close(fd)
    return b"".join(parts), st
WS = "/root/.openclaw/workspace"
AGENTS = ("main", "nox", "atlas", "boris", "cipher", "forge", "lex")
def brief_path(a):
    return WS + "/brief/MEMORY.md" if a == "main" else WS + "/agents/" + a + "/brief/MEMORY.md"
ITEM = re.compile(r"^\[[^\]\n]*\|pain [0-9.]+\|\d+d\] .*\(chk \d+\)\s*$")
HEAD = re.compile(r"^# nox-mem brief ")
ISO = re.compile(r"\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}(?:\.\d+)?Z")
AGE = re.compile(r"\|\d+d\]")
def brief():
    for a in AGENTS:
        try:
            data, st = rd(P(brief_path(a)))
        except FileNotFoundError:
            print(json.dumps({"agent": a, "present": False}))
            continue
        text = data.decode("utf-8", "replace")
        lines = text.split("\n")
        items = sum(1 for l in lines if ITEM.match(l))
        norm = "\n".join(ISO.sub("", l) if HEAD.match(l) else (AGE.sub("|]", l) if ITEM.match(l) else l) for l in lines)
        print(json.dumps({"agent": a, "present": True, "bytes": len(data), "chars": len(text), "items": items,
                          "mtime": int(st.st_mtime), "sw": hashlib.sha256(data).hexdigest(),
                          "sc": hashlib.sha256(norm.encode("utf-8")).hexdigest()}))
ROOTS = ("/root/.claude-nuvini-team/projects", "/root/.claude/projects", "/var/lib/nox-mem/action-archive")
PREFIX = "-root--openclaw-workspace"
def agent_of(d):
    if d == PREFIX:
        return "main"
    if d.startswith(PREFIX + "-agents-"):
        a = d[len(PREFIX + "-agents-"):]
        return a if a in AGENTS else None
    return None
NONUSER = "[MESSAGE FROM NON-USER SOURCE - NOT USER INPUT]"
HUMAN = re.compile(r"^\[[A-Z][a-z]{2} \d{4}-\d{2}-\d{2} \d{2}:\d{2}")
def classify(t):
    s = t.lstrip()
    if s.startswith("[cron:"):
        return "scheduled"
    if s.startswith(NONUSER):
        return "heartbeat" if "HEARTBEAT" in s else "other"
    if HUMAN.match(s):
        return "human"
    return "other"
def epoch(ts):
    try:
        return int(datetime.fromisoformat(ts.replace("Z", "+00:00")).timestamp())
    except Exception:
        return None
def platform():
    hook = appends = False
    try:
        c = json.loads(rd(P("/root/.openclaw/openclaw.json"))[0])
        e = (((c.get("hooks") or {}).get("internal") or {}).get("entries") or {}).get("bootstrap-extra-files") or {}
        hook = bool(e.get("enabled")) and "brief/MEMORY.md" in (e.get("paths") or [])
    except Exception:
        pass
    try:
        for f in glob.glob(P("/usr/lib/node_modules/openclaw/dist/cli-backend-*.mjs")):
            s = rd(f)[0]
            if b'systemPromptWhen: "always"' in s and b'"--append-system-prompt-file"' in s:
                appends = True
    except Exception:
        pass
    return hook, appends
def runs(t0, t1):
    reqs, files, bad = {}, 0, 0
    for r in ROOTS:
        try:
            dirs = sorted(os.listdir(P(r)))
        except FileNotFoundError:
            continue
        for d in dirs:
            agent = agent_of(d)
            if agent is None:
                continue
            for f in sorted(glob.glob(os.path.join(P(r), d, "*.jsonl"))):
                try:
                    if os.stat(f).st_mtime < t0:
                        continue
                except OSError:
                    continue
                files += 1
                cls = "unclassified"
                fd = os.open(f, os.O_RDONLY)
                with os.fdopen(fd, "rb") as fh:
                    for raw in fh:
                        try:
                            o = json.loads(raw)
                        except Exception:
                            bad += 1
                            continue
                        if not isinstance(o, dict) or o.get("isSidechain"):
                            continue
                        typ = o.get("type")
                        if typ == "user":
                            c = (o.get("message") or {}).get("content")
                            if isinstance(c, list):
                                if any(isinstance(b, dict) and b.get("type") == "tool_result" for b in c):
                                    continue
                                c = "".join(b.get("text", "") for b in c if isinstance(b, dict) and b.get("type") == "text")
                            if isinstance(c, str):
                                cls = classify(c)
                            continue
                        if typ != "assistant":
                            continue
                        rid, sid, ts = o.get("requestId"), o.get("sessionId"), o.get("timestamp")
                        if not isinstance(rid, str) or not isinstance(sid, str) or not isinstance(ts, str):
                            continue
                        e = epoch(ts)
                        if e is None:
                            continue
                        k = (agent, sid, rid)
                        x = reqs.get(k)
                        if x is None:
                            x = reqs[k] = {"agent": agent, "ts": e, "cls": cls, "per_file": {}, "u": [0, 0, 0, 0]}
                        x["ts"] = min(x["ts"], e)
                        if x["cls"] == "unclassified":
                            x["cls"] = cls
                        x["per_file"][f] = x["per_file"].get(f, 0) + 1
                        u = (o.get("message") or {}).get("usage") or {}
                        for i, name in enumerate(("input_tokens", "cache_creation_input_tokens", "cache_read_input_tokens", "output_tokens")):
                            v = u.get(name)
                            if isinstance(v, int) and v > x["u"][i]:
                                x["u"][i] = v
    n = 0
    for x in sorted(reqs.values(), key=lambda v: (v["agent"], v["ts"])):
        if not (t0 <= x["ts"] < t1):
            continue
        n += 1
        print(json.dumps({"agent": x["agent"], "ts": x["ts"], "cls": x["cls"], "in": x["u"][0], "cw": x["u"][1],
                          "cr": x["u"][2], "out": x["u"][3], "records": max(x["per_file"].values()),
                          "copies": len(x["per_file"])}))
    hook, appends = platform()
    print(json.dumps({"summary": True, "files": files, "unparsable": bad, "requests": n, "hook": hook, "appends": appends}))
if MODE == "brief":
    brief()
elif MODE == "runs":
    runs(int(sys.argv[3]), int(sys.argv[4]))
'''


# ── private storage (same rules as f0_extract: full write, fsync, rename; verified second copy) ──────

def ensure_private_dir(path: str) -> None:
    os.makedirs(path, mode=0o700, exist_ok=True)
    os.chmod(path, 0o700)


def write_private(path: str, data: bytes) -> None:
    tmp = path + ".tmp"
    fd = os.open(tmp, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
    try:
        view, done = memoryview(data), 0
        while done < len(data):
            n = os.write(fd, view[done:])
            if n <= 0:
                raise OSError("short write")
            done += n
        os.fsync(fd)
        if os.fstat(fd).st_size != len(data):
            raise OSError("size mismatch")
    except BaseException:
        os.close(fd)
        try:
            os.unlink(tmp)
        except OSError:
            pass
        raise
    os.close(fd)
    os.chmod(tmp, 0o600)
    os.replace(tmp, path)


def sha256_file(path: str) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for b in iter(lambda: fh.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


def copy_verified(src: str, dst: str) -> str:
    """Second copy: 0600 temporary file in the destination, sha256 recomputed there before the rename.
    An existing identical copy is kept ('same'); a different one is refused."""
    want = sha256_file(src)
    if os.path.exists(dst):
        if sha256_file(dst) == want:
            return "same"
        raise Refusal("copy target differs")
    ensure_private_dir(os.path.dirname(dst))
    with open(src, "rb") as fh:
        data = fh.read()
    tmp = dst + ".tmp"
    fd = os.open(tmp, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
    try:
        os.write(fd, data)
        os.fsync(fd)
    finally:
        os.close(fd)
    if sha256_file(tmp) != want:
        os.unlink(tmp)
        raise Refusal("copy differs from the source")
    os.replace(tmp, dst)
    return "copied"


def dump_jsonl(records: list) -> bytes:
    return "".join(json.dumps(r, sort_keys=True, ensure_ascii=True) + "\n" for r in records).encode("ascii")


def load_jsonl(path: str) -> list:
    if not os.path.exists(path):
        return []
    with open(path, encoding="ascii") as fh:
        return [json.loads(l) for l in fh if l.strip()]


# ── closed schemas (§8): every string is an enum or a pattern ───────────────────────────────────────

def _int(v, nullable=False):
    return (v is None and nullable) or (isinstance(v, int) and not isinstance(v, bool) and v >= 0)


def _bool(v, nullable=False):
    return (v is None and nullable) or isinstance(v, bool)


def _str(v, rx, nullable=False):
    return (v is None and nullable) or (isinstance(v, str) and bool(rx.match(v)))


SCHEMAS = {
    "observation": {
        "t": lambda v: _str(v, UTC_RE), "agent": lambda v: v in AGENTS, "present": _bool,
        "bytes": lambda v: _int(v, True), "chars": lambda v: _int(v, True), "items": lambda v: _int(v, True),
        "tokens_approx": lambda v: _int(v, True), "mtime": lambda v: _str(v, UTC_RE, True),
        "hw": lambda v: _str(v, HEX_RE, True), "hc": lambda v: _str(v, HEX_RE, True),
        "changed_whole": lambda v: _bool(v, True), "changed_content": lambda v: _bool(v, True),
    },
    "run": {
        "day": lambda v: _str(v, DAY_RE), "agent": lambda v: v in AGENTS, "run_class": lambda v: v in RUN_CLASSES,
        "presence": lambda v: v in PRESENCE, "brief_chars": lambda v: _int(v, True),
        "brief_bytes": lambda v: _int(v, True), "brief_items": lambda v: _int(v, True),
        "brief_tokens_approx": lambda v: _int(v, True), "changed_whole": lambda v: _bool(v, True),
        "changed_content": lambda v: _bool(v, True), "input_tokens": _int, "cache_creation_tokens": _int,
        "cache_read_tokens": _int, "output_tokens": _int, "records": _int, "copies": _int,
    },
    "summary": dict(
        {"day": lambda v: _str(v, DAY_RE), "requests": _int, "duplicate_keys": _int, "multi_record": _int,
         "files_read": _int, "unparsable_lines": _int, "hook_enabled": _bool, "platform_appends": _bool,
         "observations": _int, "expected_runs": lambda v: v is None},
        **{f"class_{c}": _int for c in RUN_CLASSES}, **{f"presence_{p}": _int for p in PRESENCE},
        **{f"agent_{a}": _int for a in AGENTS}),
    "receipt": {
        "t": lambda v: _str(v, UTC_RE), "kind": lambda v: v in ("brief", "runs", "close"),
        "result": lambda v: v in ("pass", "fail"),
        "stage": lambda v: v in (None, "ssh", "parse", "schema", "write", "copy", "launchctl"),
        "day": lambda v: _str(v, DAY_RE, True), "count": _int,
    },
    "schedule": {"start": lambda v: _str(v, UTC_RE), "end": lambda v: _str(v, UTC_RE),
                 "window_days": lambda v: v == 14},
    "closed": {"t": lambda v: _str(v, UTC_RE), "days": _int},
}


class SchemaError(Exception):
    pass


def validate(kind: str, rec: dict) -> dict:
    schema = SCHEMAS[kind]
    if not isinstance(rec, dict) or set(rec) != set(schema):
        raise SchemaError(f"{kind}: keys")
    for k, ok in schema.items():
        if not ok(rec[k]):
            raise SchemaError(f"{kind}.{k}: rule")  # schema names only, never the value
    return rec


# ── time helpers ────────────────────────────────────────────────────────────────────────────────

def utc(ts: datetime) -> str:
    return ts.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def parse_utc(s: str) -> datetime:
    return datetime.strptime(s, "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=timezone.utc)


def day_of(ts: datetime) -> str:
    return ts.astimezone(timezone.utc).strftime("%Y-%m-%d")


def day_start(day: str) -> datetime:
    return datetime.strptime(day, "%Y-%m-%d").replace(tzinfo=timezone.utc)


def approx_tokens(chars):
    return None if chars is None else (chars + 2) // 4


# ── the observer ────────────────────────────────────────────────────────────────────────────────

class Observer:
    def __init__(self, data_dir: str, copy_dir: str, host: str, ssh: str, host_root: str, now: datetime,
                 launchctl: str):
        self.base = os.path.join(data_dir, SUB)
        self.copy = os.path.join(copy_dir, SUB)
        self.data_dir, self.host, self.ssh, self.host_root = data_dir, host, ssh, host_root
        self.now, self.launchctl = now, launchctl
        self.receipts = []

    # paths
    def p(self, *parts):
        return os.path.join(self.base, *parts)

    def key(self) -> bytes:
        path = os.path.join(self.data_dir, KEY_FILE)
        if not os.path.exists(path):
            write_private(path, os.urandom(32))
        st = os.stat(path)
        if st.st_mode & 0o077:
            raise Refusal("key must be 0600")
        with open(path, "rb") as fh:
            k = fh.read()
        if len(k) != 32:
            raise Refusal("key malformed")
        return k

    def schedule(self) -> dict:
        path = self.p("schedule.json")
        if os.path.exists(path):
            with open(path, encoding="ascii") as fh:
                return validate("schedule", json.load(fh))
        s = validate("schedule", {"start": utc(self.now), "end": utc(self.now + WINDOW), "window_days": 14})
        write_private(path, json.dumps(s, sort_keys=True).encode("ascii") + b"\n")
        return s

    def remote(self, *args) -> list:
        cmd = [self.ssh, "-o", "BatchMode=yes", "-o", "ConnectTimeout=20", "-o", "ServerAliveInterval=15",
               "-o", "ServerAliveCountMax=4", self.host,
               "nice -n 19 python3 -I -B - " + " ".join([*args[:1], self.host_root, *[str(a) for a in args[1:]]])]
        try:
            proc = subprocess.run(cmd, input=REMOTE, capture_output=True, text=True, timeout=SSH_TIMEOUT_S)
        except (OSError, subprocess.TimeoutExpired):
            raise StageError("ssh")
        if proc.returncode != 0:
            raise StageError("ssh")
        try:
            return [json.loads(l) for l in proc.stdout.splitlines() if l.strip()]
        except ValueError:
            raise StageError("parse")

    def receipt(self, kind, result, stage, day, count):
        self.receipts.append(validate("receipt", {"t": utc(self.now), "kind": kind, "result": result,
                                                  "stage": stage, "day": day, "count": count}))

    def flush_receipts(self):
        if not self.receipts:
            return
        path = self.p("receipts", day_of(self.now) + ".jsonl")
        ensure_private_dir(os.path.dirname(path))
        write_private(path, dump_jsonl(load_jsonl(path) + self.receipts))

    # brief observation
    def observe(self, key: bytes) -> int:
        rows = self.remote("brief")
        state_path = self.p("brief", "state.json")
        state = {}
        if os.path.exists(state_path):
            with open(state_path, encoding="ascii") as fh:
                state = json.load(fh)
        seen, out = set(), []
        for r in rows:
            a = r.get("agent") if isinstance(r, dict) else None
            if a not in AGENTS or a in seen:
                raise StageError("parse")
            seen.add(a)
            if r.get("present"):
                if not (HEX_RE.match(str(r.get("sw"))) and HEX_RE.match(str(r.get("sc")))):
                    raise StageError("parse")
                hw = hmac.new(key, r["sw"].encode("ascii"), hashlib.sha256).hexdigest()
                hc = hmac.new(key, r["sc"].encode("ascii"), hashlib.sha256).hexdigest()
                prev = state.get(a)
                rec = {"t": utc(self.now), "agent": a, "present": True, "bytes": r["bytes"], "chars": r["chars"],
                       "items": r["items"], "tokens_approx": approx_tokens(r["chars"]),
                       "mtime": utc(datetime.fromtimestamp(r["mtime"], timezone.utc)), "hw": hw, "hc": hc,
                       "changed_whole": None if prev is None else prev[0] != hw,
                       "changed_content": None if prev is None else prev[1] != hc}
                state[a] = [hw, hc]
            else:
                rec = {"t": utc(self.now), "agent": a, "present": False, "bytes": None, "chars": None,
                       "items": None, "tokens_approx": None, "mtime": None, "hw": None, "hc": None,
                       "changed_whole": None, "changed_content": None}
            try:
                out.append(validate("observation", rec))
            except SchemaError:
                raise StageError("schema")
        if seen != set(AGENTS):
            raise StageError("parse")
        path = self.p("brief", day_of(self.now) + ".jsonl")
        ensure_private_dir(os.path.dirname(path))
        write_private(path, dump_jsonl(load_jsonl(path) + out))
        write_private(state_path, json.dumps(state, sort_keys=True).encode("ascii") + b"\n")
        return len(out)

    # daily run collection
    def collect(self, day: str, sched: dict) -> int:
        start, end = parse_utc(sched["start"]), parse_utc(sched["end"])
        d0, d1 = day_start(day), day_start(day) + timedelta(days=1)
        lo, hi = max(d0, start), min(d1, end)
        rows = self.remote("runs", int((lo - timedelta(days=1)).timestamp()), int(hi.timestamp()))
        if not rows or not rows[-1].get("summary"):
            raise StageError("parse")
        summ, reqs = rows[-1], rows[:-1]
        obs = []
        for dd in (d0 - timedelta(days=1), d0, d1):
            obs += load_jsonl(self.p("brief", day_of(dd) + ".jsonl"))
        by_agent = {}
        for o in obs:
            if o["present"]:
                by_agent.setdefault(o["agent"], []).append(
                    (parse_utc(o["t"]).timestamp(), parse_utc(o["mtime"]).timestamp(), o))
        platform_ok = bool(summ.get("hook")) and bool(summ.get("appends"))
        prev_version = {}
        records = []
        for r in sorted(reqs, key=lambda x: (x["agent"], x["ts"])):
            if r.get("agent") not in AGENTS or r.get("cls") not in RUN_CLASSES:
                raise StageError("parse")
            ts = r["ts"]
            chosen = None
            if platform_ok:
                near = [(m, o) for (t, m, o) in by_agent.get(r["agent"], [])
                        if abs(t - ts) <= PRESENCE_MARGIN_S and m <= ts and (o["chars"] or 0) > 0]
                if near:
                    chosen = max(near, key=lambda x: x[0])[1]
            version = (chosen["hw"], chosen["hc"]) if chosen else None
            prev = prev_version.get(r["agent"], "none")
            prev_version[r["agent"]] = version
            if not (lo.timestamp() <= ts < hi.timestamp()):
                continue  # the day before: only the previous version for the change indicators
            changed_w = changed_c = None
            if version is not None and prev not in ("none", None):
                changed_w, changed_c = prev[0] != version[0], prev[1] != version[1]
            rec = {"day": day, "agent": r["agent"], "run_class": r["cls"],
                   "presence": "inferred" if chosen else "unknown",
                   "brief_chars": chosen["chars"] if chosen else None,
                   "brief_bytes": chosen["bytes"] if chosen else None,
                   "brief_items": chosen["items"] if chosen else None,
                   "brief_tokens_approx": chosen["tokens_approx"] if chosen else None,
                   "changed_whole": changed_w, "changed_content": changed_c,
                   "input_tokens": r["in"], "cache_creation_tokens": r["cw"], "cache_read_tokens": r["cr"],
                   "output_tokens": r["out"], "records": r["records"], "copies": r["copies"]}
            try:
                records.append(validate("run", rec))
            except SchemaError:
                raise StageError("schema")
        summary = {"day": day, "requests": len(records),
                   "duplicate_keys": sum(1 for x in records if x["copies"] > 1),
                   "multi_record": sum(1 for x in records if x["records"] > 1),
                   "files_read": int(summ.get("files", 0)), "unparsable_lines": int(summ.get("unparsable", 0)),
                   "hook_enabled": bool(summ.get("hook")), "platform_appends": bool(summ.get("appends")),
                   "observations": len(load_jsonl(self.p("brief", day + ".jsonl"))), "expected_runs": None}
        for c in RUN_CLASSES:
            summary[f"class_{c}"] = sum(1 for x in records if x["run_class"] == c)
        for p_ in PRESENCE:
            summary[f"presence_{p_}"] = sum(1 for x in records if x["presence"] == p_)
        for a in AGENTS:
            summary[f"agent_{a}"] = sum(1 for x in records if x["agent"] == a)
        try:
            validate("summary", summary)
        except SchemaError:
            raise StageError("schema")
        ensure_private_dir(self.p("runs"))
        write_private(self.p("runs", day + ".jsonl"), dump_jsonl(records))
        write_private(self.p("runs", day + ".summary.json"), json.dumps(summary, sort_keys=True).encode("ascii") + b"\n")
        try:
            for rel in (("runs", day + ".jsonl"), ("runs", day + ".summary.json"), ("brief", day + ".jsonl")):
                if os.path.exists(self.p(*rel)):
                    copy_verified(self.p(*rel), os.path.join(self.copy, *rel))
        except (Refusal, OSError):
            raise StageError("copy")
        return len(records)

    def due_days(self, sched: dict) -> list:
        return [d for d in self.window_days(sched)
                if self.now >= day_start(d) + timedelta(days=1) + COLLECT_AFTER
                and not os.path.exists(self.p("runs", d + ".summary.json"))]

    @staticmethod
    def window_days(sched: dict) -> list:
        start, end = parse_utc(sched["start"]), parse_utc(sched["end"])
        days, d = [], day_start(day_of(start))
        while d < end:
            days.append(day_of(d))
            d += timedelta(days=1)
        return days

    def all_collected(self, sched: dict) -> bool:
        return all(os.path.exists(self.p("runs", d + ".summary.json")) for d in self.window_days(sched))

    def close(self, sched: dict) -> int:
        n = len(self.window_days(sched))
        write_private(self.p("closed.json"), json.dumps(validate("closed", {"t": utc(self.now), "days": n}),
                                                        sort_keys=True).encode("ascii") + b"\n")
        return n

    def tick(self) -> int:
        ensure_private_dir(self.base)
        if os.path.exists(self.p("closed.json")):
            print("vshadow: closed")
            return 0
        key = self.key()
        sched = self.schedule()
        end = parse_utc(sched["end"])
        failed = False
        if self.now < end:
            try:
                n = self.observe(key)
                self.receipt("brief", "pass", None, day_of(self.now), n)
                print(f"vshadow brief: pass, {n} agents observed")
            except StageError as e:
                self.receipt("brief", "fail", e.stage, day_of(self.now), 0)
                print(f"vshadow brief: fail ({e.stage})")
                failed = True
        for day in self.due_days(sched):
            try:
                n = self.collect(day, sched)
                self.receipt("runs", "pass", None, day, n)
                print(f"vshadow runs {day}: pass, {n} runs")
            except StageError as e:
                self.receipt("runs", "fail", e.stage, day, 0)
                print(f"vshadow runs {day}: fail ({e.stage})")
                failed = True
                break
        if self.now >= end + COLLECT_AFTER and self.all_collected(sched):
            n = self.close(sched)
            self.receipt("close", "pass", None, None, n)
            print(f"vshadow: window closed after {n} days")
            self.flush_receipts()
            unload(self.launchctl)
            return 0
        self.flush_receipts()
        return 1 if failed else 0


class StageError(Exception):
    def __init__(self, stage):
        super().__init__(stage)
        self.stage = stage


# ── launchd ─────────────────────────────────────────────────────────────────────────────────────

def plist_path() -> str:
    return os.path.join(os.path.expanduser("~"), "Library", "LaunchAgents", LABEL + ".plist")


def unload(launchctl: str) -> None:
    """Best effort: the window is closed whatever this returns; a later tick only prints 'closed'."""
    try:
        subprocess.run([launchctl, "bootout", f"gui/{os.getuid()}/{LABEL}"], capture_output=True, timeout=30)
    except (OSError, subprocess.TimeoutExpired):
        pass


def install(args) -> int:
    """Freeze this file's bytes beside the data, write the plist outside every repository, load it."""
    ensure_private_dir(os.path.join(args.data_dir, SUB))
    bindir = os.path.join(args.data_dir, SUB, "bin")
    ensure_private_dir(bindir)
    target = os.path.join(bindir, "vshadow_observer.py")
    with open(os.path.abspath(__file__), "rb") as fh:
        write_private(target, fh.read())
    out = os.path.join(args.data_dir, SUB, "launchd")
    ensure_private_dir(out)
    plist = {
        "Label": LABEL,
        "ProgramArguments": ["/usr/bin/python3", "-I", "-B", target, "tick", "--data-dir", args.data_dir,
                             "--copy-dir", args.copy_dir],
        "EnvironmentVariables": {"NOX_VSHADOW_HOST": args.host, "PATH": "/usr/bin:/bin:/usr/sbin:/sbin"},
        "StartInterval": 900, "RunAtLoad": True, "ProcessType": "Background", "LowPriorityIO": True,
        "Umask": 0o077,  # launchd creates the stdout/stderr logs; 0600 like every other file
        "StandardOutPath": os.path.join(out, "stdout.log"), "StandardErrorPath": os.path.join(out, "stderr.log"),
    }
    path = plist_path()
    os.makedirs(os.path.dirname(path), exist_ok=True)
    write_private(path, plistlib.dumps(plist))
    os.chmod(path, 0o644)
    subprocess.run([args.launchctl, "bootout", f"gui/{os.getuid()}/{LABEL}"], capture_output=True)
    r = subprocess.run([args.launchctl, "bootstrap", f"gui/{os.getuid()}", path], capture_output=True)
    print(f"vshadow install: script sha256 {sha256_file(target)}; launchctl bootstrap exit {r.returncode}")
    return 0 if r.returncode == 0 else 1


def uninstall(args) -> int:
    unload(args.launchctl)
    if os.path.exists(plist_path()):
        os.unlink(plist_path())
    print("vshadow uninstall: job unloaded, plist removed, data kept")
    return 0


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="V-shadow observer (PROTOCOL §7).")
    ap.add_argument("command", choices=["tick", "install", "uninstall"])
    ap.add_argument("--data-dir", default=os.path.expanduser("~/memory-utility-data"))
    ap.add_argument("--copy-dir", default=os.path.expanduser("~/Backups/memory-utility-data-copy"))
    ap.add_argument("--host", default=os.environ.get("NOX_VSHADOW_HOST", ""))
    ap.add_argument("--ssh", default="ssh")
    ap.add_argument("--launchctl", default="/bin/launchctl")
    ap.add_argument("--host-root", default="/", help=argparse.SUPPRESS)  # tests only: fixture tree
    ap.add_argument("--now", default="", help=argparse.SUPPRESS)  # tests only
    args = ap.parse_args(argv)
    try:
        if args.command == "uninstall":
            return uninstall(args)
        if not args.host or not re.match(r"^[A-Za-z0-9._@-]+$", args.host):
            raise Refusal("host missing or malformed")
        if not re.match(r"^/[A-Za-z0-9._/-]*$", args.host_root):
            raise Refusal("host root malformed")
        if args.command == "install":
            return install(args)
        now = parse_utc(args.now) if args.now else datetime.now(timezone.utc).replace(microsecond=0)
        return Observer(args.data_dir, args.copy_dir, args.host, args.ssh, args.host_root, now,
                        args.launchctl).tick()
    except Refusal as e:
        print(f"vshadow: refused ({e})")
        return 3
    except Exception as e:  # never a value: the class only
        print(f"vshadow: error {type(e).__name__}")
        return 1


if __name__ == "__main__":
    sys.exit(main())
