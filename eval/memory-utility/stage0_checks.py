#!/usr/bin/env python3
"""Stage-0 automated checks (FEASIBILITY §4 items 2, 3, 5 and 7; PROTOCOL §3 "Stage 0 is fail-closed").

Read-only everywhere. Each check writes one dated receipt in a closed format (integers, booleans,
enums, UTC times; never text, never a host name, never a digest value) under DATA_DIR/stage0/, 0600.
stdout carries the check's result and counts only.

    stage0_checks.py retention  --data-dir DIR          item 5: cleanupPeriodDays absent or >= 30
    stage0_checks.py digest     --data-dir DIR          item 3: frozen digest re-derived; equal in a window session
    stage0_checks.py session-id --data-dir DIR          item 2: live shims' CLAUDE_CODE_SESSION_ID vs transcripts
    stage0_checks.py vps        --data-dir DIR --host H item 7: production host, read-only (host never written)
    stage0_checks.py status     --data-dir DIR [--require-pass]   latest result of items 1-7; with
                                                        --require-pass, exit 1 unless all seven pass;
                                                        item 6 reads only re-checks of round 2 or later
                                                        (Amendment 2): `pending` without one, `stale`
                                                        when its pass lacks 20 labels and >= 19 agreements
                                                        or was labelled with other files than the release
                                                        registered in PROTOCOL.md §9.2

`extraction_gate` is what `f0_extract.py extract` calls before opening any source (PROTOCOL §3, §8):
every item must pass and a trace-preflight pass receipt must exist from the same UTC day.
    stage0_checks.py backup     --data-dir DIR --copy-to DIR2       second copy of the stage-0 files
                                                        (PROTOCOL §8), sha256 recomputed at the destination

Item 4 is `trace_preflight.py`; items 1 and 6 are the owner's (`stage0_pilot.py`).
"""
from __future__ import annotations

import argparse
import glob
import json
import os
import re
import subprocess
import sys
from datetime import datetime, timedelta, timezone

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)
import f0_extract  # noqa: E402
from f0_extract import (Rules, Session, block_digest, ensure_private_dir, first_own_timestamp,  # noqa: E402
                        iter_lines, load_json, mtime_utc, parse_ts, read_expected, top_level_files,
                        write_private)

UUID_RE = re.compile(r"[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}")
DUMMY_DIGEST = "0" * 64
SHIM_MARK = "nox-mem-mcp-shim.mjs"
RESPAWN_GAP_S = 20
RESUME_FLAGS = ("--resume", "-r", "--continue", "-c", "--fork-session")


class Refusal(Exception):
    """A precondition failed; the message is a fixed phrase, never source data."""


def utc(dt: datetime) -> str:
    return dt.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def write_receipt(data_dir: str, item: int, body: dict, now: datetime) -> str:
    stage = os.path.join(data_dir, "stage0")
    ensure_private_dir(data_dir)
    ensure_private_dir(stage)
    rec = {"schema": "stage0-receipt.v1", "item": item, "run_utc": utc(now)}
    rec.update(body)
    _closed(rec)
    path = os.path.join(stage, f"receipt-item{item}-{now.strftime('%Y%m%dT%H%M%SZ')}.json")
    write_private(path, (json.dumps(rec, indent=2, sort_keys=True) + "\n").encode("ascii"))
    return path


_SCHEMA_NAME = re.compile(r"^[a-z0-9]+(?:-[a-z0-9]+)*\.v[0-9]+$")
_SAFE_STR = re.compile(r"^(?:[a-z0-9_]{1,40}|[0-9]{4}-[0-9]{2}-[0-9]{2}(?:T[0-9]{2}:[0-9]{2}:[0-9]{2}Z)?)$")


def _closed(value, path: str = "receipt") -> None:
    """A receipt may hold only integers, booleans, null, snake_case enums and UTC seconds."""
    if isinstance(value, dict):
        for k, v in value.items():
            if not isinstance(k, str) or not re.match(r"^[a-z0-9_]{1,40}$", k):
                raise Refusal(f"{path}: key")
            _closed(v, f"{path}.{k}")
    elif isinstance(value, list):
        for i, v in enumerate(value):
            _closed(v, f"{path}[{i}]")
    elif isinstance(value, str):
        if path.endswith(".schema"):
            if not _SCHEMA_NAME.match(value):
                raise Refusal(f"{path}: string")
        elif not _SAFE_STR.match(value):
            raise Refusal(f"{path}: string")
    elif not (value is None or isinstance(value, (bool, int))):
        raise Refusal(f"{path}: type")


# ── item 5 ───────────────────────────────────────────────────────────────────────────────

def settings_paths() -> list:
    home = os.path.expanduser("~")
    return [os.path.join(home, ".claude", "settings.json"),
            os.path.join(home, ".claude", "settings.local.json"),
            "/Library/Application Support/ClaudeCode/managed-settings.json"]


def check_retention(paths: list, minimum: int) -> dict:
    files = present = 0
    values = []
    unreadable = 0
    for p in paths:
        if not os.path.exists(p):
            continue
        files += 1
        try:
            v = load_json(p).get("cleanupPeriodDays")
        except Exception:
            unreadable += 1
            continue
        if v is not None:
            present += 1
            values.append(v if isinstance(v, int) and not isinstance(v, bool) else -1)
    ok = unreadable == 0 and all(v >= minimum for v in values)
    return {"result": "pass" if ok else "fail", "settings_files": files, "key_present": present,
            "unreadable": unreadable, "min_value": min(values) if values else None, "minimum": minimum}


# ── item 3 ───────────────────────────────────────────────────────────────────────────────

def preloss_digests(projects_root: str, rules: Rules) -> tuple:
    """cmd_freeze's scan, in memory (f0_extract.cmd_freeze, PROTOCOL §2.5)."""
    lo, hi = (parse_ts(x) for x in rules.raw["digest_source_window"])
    digests, lengths, blocks = set(), set(), 0
    for stem, paths in top_level_files(projects_root).items():
        for path in paths:
            mt = mtime_utc(path)
            if mt is None or mt < lo:
                continue
            start = first_own_timestamp(path, stem)
            if start is None or not (lo <= start < hi):
                continue
            for rec in iter_lines(path):
                if rec is None or rec.get("type") != "attachment" or rec.get("isSidechain"):
                    continue
                att = rec.get("attachment")
                if (isinstance(att, dict) and att.get("type") == "mcp_instructions_delta"
                        and rules.raw["nox_server_name"] in (att.get("addedNames") or [])):
                    d, n = block_digest(att, rules.raw["block_prefix"])
                    if d is not None:
                        digests.add(d)
                        lengths.add(n)
                        blocks += 1
    return digests, lengths, blocks


def window_digest_counts(projects_root: str, rules: Rules, expected: str) -> dict:
    lo = rules.periods["window"][0]
    c = {"sessions": 0, "with_nox_block": 0, "equal": 0, "other": 0}
    for stem, paths in top_level_files(projects_root).items():
        if not any((mtime_utc(p) or lo - timedelta(days=1)) >= lo for p in paths):
            continue
        sess = Session(stem, paths, rules, DUMMY_DIGEST, [], datetime.now(timezone.utc))
        if sess.start is None or sess.start < lo:
            continue
        c["sessions"] += 1
        seen = set()
        for _ts, _fi, _li, rec in sess.events:
            if rec.get("type") != "attachment" or rec.get("isSidechain"):
                continue
            att = rec.get("attachment")
            if (isinstance(att, dict) and att.get("type") == "mcp_instructions_delta"
                    and rules.raw["nox_server_name"] in (att.get("addedNames") or [])):
                d, _n = block_digest(att, rules.raw["block_prefix"])
                if d is not None:
                    seen.add(d == expected)
        if seen:
            c["with_nox_block"] += 1
            c["equal"] += 1 if True in seen else 0
            c["other"] += 1 if False in seen else 0
    return c


def check_digest(projects_root: str, data_dir: str, rules: Rules) -> dict:
    expected = read_expected(data_dir)
    digests, lengths, blocks = preloss_digests(projects_root, rules)
    one = len(digests) == 1 and lengths == {rules.raw["expected_block_chars"]}
    same = one and next(iter(digests)) == expected
    win = window_digest_counts(projects_root, rules, expected)
    ok = one and same and win["equal"] >= 1
    return {"result": "pass" if ok else "fail", "preloss_blocks": blocks, "preloss_distinct": len(digests),
            "preloss_length_ok": lengths == {rules.raw["expected_block_chars"]},
            "rederived_equals_frozen": same, "window_sessions": win["sessions"],
            "window_with_nox_block": win["with_nox_block"], "window_equal": win["equal"],
            "window_other": win["other"]}


# ── item 2 ───────────────────────────────────────────────────────────────────────────────

def etime_seconds(text: str) -> int | None:
    m = re.match(r"^\s*(?:(\d+)-)?(?:(\d+):)?(\d+):(\d+)\s*$", text or "")
    if not m:
        return None
    d, h, mi, s = (int(x) if x else 0 for x in m.groups())
    return ((d * 24 + h) * 60 + mi) * 60 + s


def ps(args: list) -> str:
    env = dict(os.environ, LC_ALL="C", LANG="C")
    return subprocess.run(["ps"] + args, capture_output=True, text=True, env=env, timeout=30).stdout


def live_shims() -> list:
    """[(pid, ppid, shim age s, parent age s, env session id or None, parent flags set)]."""
    out = []
    for line in ps(["-axo", "pid=,ppid=,etime=,command="]).splitlines():
        parts = line.split(None, 3)
        if len(parts) < 4 or SHIM_MARK not in parts[3] or "node" not in parts[3].split(SHIM_MARK)[0]:
            continue
        pid, ppid = int(parts[0]), int(parts[1])
        age = etime_seconds(parts[2])
        penv = ps(["-E", "-ww", "-o", "command=", "-p", str(pid)])
        m = re.search(r"\bCLAUDE_CODE_SESSION_ID=(" + UUID_RE.pattern + r")\b", penv)
        sid = m.group(1) if m else None
        del penv
        pline = ps(["-o", "etime=,command=", "-p", str(ppid)]).strip().split(None, 1)
        page = etime_seconds(pline[0]) if pline else None
        flags = {t for t in (pline[1].split() if len(pline) > 1 else []) if t.startswith("-")}
        out.append((pid, ppid, age, page, sid, flags))
    return out


def mcp_connection_times(mcp_glob: str, sid: str, prefixes: list) -> list:
    times = []
    for path in glob.glob(mcp_glob):
        for rec in iter_lines(path):
            if rec is None or rec.get("sessionId") != sid:
                continue
            d = rec.get("debug")
            ts = parse_ts(rec.get("timestamp"))
            if ts is not None and isinstance(d, str) and any(d.startswith(p) for p in prefixes):
                times.append(ts)
    return sorted(times)


def assess_shim(shim: tuple, projects_root: str, mcp_glob: str, rules: Rules, now: datetime) -> dict:
    pid, ppid, age, page, sid, flags = shim
    spawned = now - timedelta(seconds=age or 0)
    res = {"env_has_session_id": sid is not None, "transcript": False, "own_after_spawn": False,
           "client_log_at_spawn": False, "stratum": "unknown", "copied_history": False}
    if sid is not None:
        paths = glob.glob(os.path.join(projects_root, "*", sid + ".jsonl"))
        res["transcript"] = bool(paths)
        if paths:
            other = 0
            for p in paths:
                for rec in iter_lines(p):
                    if rec is not None and rec.get("sessionId") not in (None, sid):
                        other += 1
            res["copied_history"] = other > 0
            sess = Session(sid, paths, rules, DUMMY_DIGEST, [], now)
            res["own_after_spawn"] = any(e[0] >= spawned - timedelta(seconds=5) for e in sess.events)
            if sess.start is not None:
                res["stratum"] = sess.record("window")["stratum"]
        conns = mcp_connection_times(mcp_glob, sid, rules.raw["mcp_connection_prefixes"])
        res["client_log_at_spawn"] = any(spawned - timedelta(seconds=60) <= t <= spawned + timedelta(seconds=180)
                                         for t in conns)
    res["equal"] = (res["env_has_session_id"] and res["transcript"] and res["own_after_spawn"]
                    and res["client_log_at_spawn"])
    res["worker"] = res["stratum"] == "worker" or "--agent-name" in flags
    res["resumed"] = bool(flags & set(RESUME_FLAGS)) or res["copied_history"]
    res["reconnected"] = age is not None and page is not None and page - age > RESPAWN_GAP_S
    return res


def check_session_id(projects_root: str, mcp_glob: str, rules: Rules, now: datetime,
                     shims: list | None = None) -> dict:
    shims = live_shims() if shims is None else shims
    cases = {c: {"live": 0, "equal": 0} for c in ("reconnected", "resumed", "worker", "plain")}
    for shim in shims:
        r = assess_shim(shim, projects_root, mcp_glob, rules, now)
        kinds = [c for c in ("reconnected", "resumed", "worker") if r[c]] or ["plain"]
        for c in kinds:
            cases[c]["live"] += 1
            cases[c]["equal"] += 1 if r["equal"] else 0
    status = {}
    for c in ("reconnected", "resumed", "worker"):
        live, eq = cases[c]["live"], cases[c]["equal"]
        status[c] = "pending" if live == 0 else ("pass" if eq == live else "fail")
    vals = set(status.values())
    result = "fail" if "fail" in vals else ("pending" if "pending" in vals else "pass")
    return {"result": result, "live_shims": len(shims), "cases": cases, "case_status": status}


# ── item 7 ───────────────────────────────────────────────────────────────────────────────

VPS_INT_KEYS = ("brief_cron_lines", "brief_files", "brief_max_age_min", "roots",
                "agent_transcripts_48h", "snapshot_transcripts_48h", "snapshot_names_memory_md",
                "archive_checked", "archive_copied", "brief_log_rows", "brief_log_prune_refs",
                "gateway_jobs", "gateway_jobs_enabled", "gateway_jobs_parsed", "telemetry_rows",
                "telemetry_prune_refs", "system_prompt_when_keys", "read_errors")
VPS_TIME_KEYS = ("archive_last_run_utc", "brief_log_oldest_utc", "telemetry_oldest_utc")

VPS_REMOTE = r'''
import glob, json, os, re, sqlite3, subprocess, time
from datetime import datetime, timedelta, timezone
now = time.time(); out = {}; err = 0
def emit(k, v): out[k] = v
def ro(path):
    if not os.path.isfile(path): raise FileNotFoundError("missing")
    c = sqlite3.connect("file:%s?mode=ro" % path, uri=True); c.execute("PRAGMA query_only=ON"); return c
def iso(s):
    s = (s or "").strip().replace(" ", "T")
    try:
        d = datetime.fromisoformat(s.replace("Z", "+00:00"))
    except ValueError:
        return "none"
    d = d if d.tzinfo else d.replace(tzinfo=timezone.utc)
    return d.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
cron = subprocess.run(["crontab", "-l"], capture_output=True, text=True).stdout.splitlines()
cron = [l for l in cron if l.strip() and not l.lstrip().startswith("#")]
emit("brief_cron_lines", sum(1 for l in cron if "nox-mem-brief-refresh.sh" in l))
briefs = glob.glob("/root/.openclaw/workspace/agents/*/brief/MEMORY.md")
emit("brief_files", len(briefs))
emit("brief_max_age_min", int(max((now - os.path.getmtime(p)) / 60 for p in briefs)) if briefs else 0)
roots = glob.glob("/root/.claude*/projects")
emit("roots", len(roots))
n48 = snap = mem = 0
for f in glob.glob("/root/.claude*/projects/-root--openclaw-workspace-agents-*/*.jsonl"):
    if now - os.path.getmtime(f) > 48 * 3600: continue
    n48 += 1; has = named = False
    for line in open(f, errors="replace"):
        if '"prompt_snapshot"' not in line: continue
        try: r = json.loads(line)
        except ValueError: continue
        a = r.get("attachment") if isinstance(r, dict) else None
        if isinstance(a, dict) and a.get("type") == "prompt_snapshot" and a.get("systemPrompt"):
            has = True; s = a["systemPrompt"]; s = s if isinstance(s, str) else json.dumps(s)
            named = named or ("MEMORY.md" in s)
    snap += has; mem += named
emit("agent_transcripts_48h", n48); emit("snapshot_transcripts_48h", snap); emit("snapshot_names_memory_md", mem)
line = next((l for l in cron if "nox-archive-transcripts.sh" in l), None)
last = None
if line:
    mi, hr = line.split()[:2]
    if re.match(r"^[0-9,]+$", mi) and re.match(r"^[0-9,]+$", hr):
        t = datetime.now(timezone.utc).replace(second=0, microsecond=0)
        for _ in range(48 * 60):
            if t.minute in {int(x) for x in mi.split(",")} and t.hour in {int(x) for x in hr.split(",")}:
                last = t; break
            t -= timedelta(minutes=1)
emit("archive_last_run_utc", last.strftime("%Y-%m-%dT%H:%M:%SZ") if last else "none")
names = {}
for p in glob.glob("/var/lib/nox-mem/action-archive/**/*.jsonl", recursive=True):
    names.setdefault(os.path.basename(p), []).append(os.path.getmtime(p))
chk = cop = 0
if last:
    L = last.timestamp()
    for p in glob.glob("/root/.claude*/projects/*/*.jsonl"):
        m = os.path.getmtime(p)
        if L - 24 * 3600 <= m < L - 600:
            chk += 1; a = names.get(os.path.basename(p))
            cop += 1 if a and max(a) >= m - 1 else 0
emit("archive_checked", chk); emit("archive_copied", cop)
envdb = None
try:
    for l in open("/root/.openclaw/.env", errors="replace"):
        m = re.match(r"^\s*(?:export\s+)?NOX_DB_PATH=([^\s#]+)", l)
        if m: envdb = m.group(1).strip("'\"")
except OSError:
    err += 1
db = envdb or "/root/.openclaw/workspace/tools/nox-mem/nox-mem.db"
try:
    c = ro(db)
    r = c.execute("SELECT COUNT(*), MIN(served_at) FROM brief_log").fetchone()
    emit("brief_log_rows", r[0]); emit("brief_log_oldest_utc", iso(r[1]))
    r = c.execute("SELECT COUNT(*), MIN(ts) FROM search_telemetry").fetchone()
    emit("telemetry_rows", r[0]); emit("telemetry_oldest_utc", iso(r[1]))
    c.close()
except Exception:
    err += 1
scripts = set()
for l in cron:
    for m in re.findall(r"(/[^\s;'\"]+\.(?:sh|py|js|mjs))", l):
        if os.path.isfile(m): scripts.add(m)
for d in ("/root/.openclaw/workspace/tools/nox-mem/dist",):
    for p in glob.glob(d + "/**/*.js", recursive=True):
        if "__tests__" not in p and ".test." not in p: scripts.add(p)
def refs(table):
    pat = re.compile(r"(?:DELETE\s+FROM|TRUNCATE)\s+[\"'`]?%s\b" % table, re.I)
    n = 0
    for p in scripts:
        try:
            if pat.search(open(p, errors="replace").read()): n += 1
        except OSError:
            pass
    return n
emit("brief_log_prune_refs", refs("brief_log")); emit("telemetry_prune_refs", refs("search_telemetry"))
try:
    c = ro("/root/.openclaw/state/openclaw.sqlite")
    jobs = c.execute("SELECT enabled, job_json FROM cron_jobs").fetchall(); c.close()
    parsed = 0
    for en, j in jobs:
        try:
            s = json.loads(j).get("schedule"); parsed += 1 if isinstance(s, dict) and s.get("kind") else 0
        except Exception:
            pass
    emit("gateway_jobs", len(jobs)); emit("gateway_jobs_enabled", sum(1 for e, _ in jobs if e)); emit("gateway_jobs_parsed", parsed)
except Exception:
    err += 1
try:
    emit("system_prompt_when_keys", open("/root/.openclaw/openclaw.json", errors="replace").read().count('"systemPromptWhen"'))
except OSError:
    err += 1
emit("read_errors", err)
for k, v in sorted(out.items()): print("%s=%s" % (k, v))
'''


def parse_vps(stdout: str) -> dict | None:
    out: dict = {}
    for line in stdout.splitlines():
        key, _, value = line.strip().partition("=")
        if key in VPS_INT_KEYS:
            if not value.isdigit():
                return None
            out[key] = int(value)
        elif key in VPS_TIME_KEYS:
            if not (value == "none" or re.match(r"^[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2}Z$", value)):
                return None
            out[key] = None if value == "none" else value
    for k in VPS_INT_KEYS + VPS_TIME_KEYS:
        out.setdefault(k, None)
    return out


def evaluate_vps(v: dict | None) -> dict:
    if v is None:
        return {"result": "fail", "failed": ["unreadable"], "values": None}
    failed = []
    if not v["brief_cron_lines"] or not v["brief_files"] or v["brief_max_age_min"] is None \
            or v["brief_max_age_min"] > 30:
        failed.append("brief_not_fresh")
    if not v["archive_checked"] or v["archive_copied"] != v["archive_checked"]:
        failed.append("archive_not_copying")
    if not v["gateway_jobs"] or v["gateway_jobs_parsed"] != v["gateway_jobs"]:
        failed.append("gateway_schedule_unreadable")
    if v["brief_log_rows"] is None or v["telemetry_rows"] is None or v["read_errors"]:
        failed.append("unreadable")
    return {"result": "fail" if failed else "pass", "failed": failed, "values": v}


def check_vps(host: str, ssh: str = "ssh") -> dict:
    cmd = [ssh, "-o", "BatchMode=yes", "-o", "ConnectTimeout=20", host, "nice -n 19 python3 -I -"]
    try:
        proc = subprocess.run(cmd, input=VPS_REMOTE, capture_output=True, text=True, timeout=900)
        values = parse_vps(proc.stdout) if proc.returncode == 0 else None
    except (OSError, subprocess.TimeoutExpired):
        values = None
    return evaluate_vps(values)


# ── status ───────────────────────────────────────────────────────────────────────────────

def latest(paths: list) -> dict | None:
    best = None
    for p in sorted(paths):
        try:
            with open(p, encoding="ascii") as fh:
                best = json.load(fh)
        except Exception:
            continue
    return best


ITEM6_FIRST_ROUND = 2  # Amendment 2 (PROTOCOL §12): only a re-check of round 2 or later can pass item 6
ITEM6_LABELS, ITEM6_AGREE = 20, 19


def _load_all(paths: list) -> list:
    out = []
    for p in sorted(paths):
        try:
            with open(p, encoding="ascii") as fh:
                out.append(json.load(fh))
        except Exception:
            continue
    return out


def item6_status(st: str) -> tuple:
    """(result, run_utc) of item 6 under Amendment 2: the earlier draws (the pilot check under F4-v2 and the
    round-1 re-check under F4-v3) are history; only the latest re-check of round 2 or later counts."""
    recs = [r for r in _load_all(glob.glob(os.path.join(st, "pilot-index-*.json")))
            if isinstance(r, dict) and r.get("draw") == "recheck" and isinstance(r.get("round"), int)
            and not isinstance(r.get("round"), bool) and r["round"] >= ITEM6_FIRST_ROUND]
    if not recs:
        return "pending", ""
    rec = recs[-1]
    res = rec.get("result", "fail")
    if res == "pass" and not index_pass_is_current(rec):
        res = "stale"
    return (res if res in ("pass", "fail", "stale") else "fail"), rec.get("run_utc", "")


def status_table(data_dir: str) -> list:
    st = os.path.join(data_dir, "stage0")
    rows = []
    for item, pattern in ((1, "pilot-strata-*.json"), (2, None), (3, "receipt-item3-*.json"),
                          (4, "trace-preflight-*.json"), (5, "receipt-item5-*.json"), (6, "pilot-index-*.json"),
                          (7, "receipt-item7-*.json")):
        if item == 2:
            seen: dict = {}
            for p in sorted(glob.glob(os.path.join(st, "receipt-item2-*.json"))):
                try:
                    with open(p, encoding="ascii") as fh:  # closed: no ResourceWarning naming a path on stderr
                        cs = json.load(fh).get("case_status", {})
                except Exception:
                    continue
                for c, s in cs.items():
                    if s == "fail" or (s == "pass" and seen.get(c) != "fail"):
                        seen[c] = s
                    else:
                        seen.setdefault(c, s)
            cases = [seen.get(c, "pending") for c in ("reconnected", "resumed", "worker")]
            res = "fail" if "fail" in cases else ("pending" if "pending" in cases else "pass")
            rows.append((2, res, " ".join(f"{c}={s}" for c, s in zip(("reconnected", "resumed", "worker"), cases))))
            continue
        if item == 6:
            res, when = item6_status(st)
            rows.append((6, res, when))
            continue
        rec = latest(glob.glob(os.path.join(st, pattern)))
        res = rec.get("result", "fail") if rec else "pending"
        rows.append((item, res, rec.get("run_utc", "") if rec else ""))
    return rows


def index_pass_is_current(rec: dict) -> bool:
    """An item-6 pass counts only with 20 labels and >= 19 agreements, labelled under the release that
    PROTOCOL.md §9.2 registers last, whose three hashes are also the package files' (Amendment 2, §12)."""
    import stage0_pilot  # the §9.2 table reader; imported here to keep this module's import light
    try:
        release, rows = stage0_pilot.registered_release()
    except stage0_pilot.Refusal:
        return False
    ints = all(isinstance(rec.get(k), int) and not isinstance(rec.get(k), bool) for k in ("labelled", "agree"))
    have = {"f0_extract.py": f0_extract.sha256_file(os.path.abspath(f0_extract.__file__)),
            "f0_record.schema.json": f0_extract.sha256_file(f0_extract.SCHEMA_PATH),
            "f0_rules.json": f0_extract.sha256_file(f0_extract.RULES_PATH)}
    got = {"f0_extract.py": rec.get("extractor_sha256"), "f0_record.schema.json": rec.get("schema_sha256"),
           "f0_rules.json": rec.get("rules_sha256")}
    return (ints and rec["labelled"] == ITEM6_LABELS and rec["agree"] >= ITEM6_AGREE
            and rec.get("release") == release and rows == have and got == have)


def extraction_gate(data_dir: str, now: datetime) -> str | None:
    """PROTOCOL §3 (stage 0 is fail-closed) and §8 (trace preflight): the reason an extraction must not
    run, or None. Every stage-0 item must pass, and the latest trace-preflight receipt of this UTC day
    must be a pass."""
    if any(res != "pass" for _i, res, _e in status_table(data_dir)):
        return "stage 0 has not passed (stage0_checks.py status): no real data is read"
    today = now.astimezone(timezone.utc).date()
    todays = []
    for rec in _load_all(glob.glob(os.path.join(data_dir, "stage0", "trace-preflight-*.json"))):
        when = parse_ts(rec.get("run_utc")) if isinstance(rec, dict) else None
        if when is not None and when.date() == today and when <= now:
            todays.append((when, rec.get("result")))
    if not todays or max(todays)[1] != "pass":
        return "no trace-preflight pass receipt from this UTC day (PROTOCOL §8)"
    return None


# ── second copy ──────────────────────────────────────────────────────────────────────────

def backup(data_dir: str, copy_to: str) -> int:
    """Copy stage0/*.json, the re-check round ids, pilot-ids.txt and pilot-seed.bin; a changed file
    (pilot-ids.txt grows) is replaced only after its new copy's sha256, recomputed at the destination,
    equals the source's (PROTOCOL §8)."""
    srcs = sorted(glob.glob(os.path.join(data_dir, "stage0", "*.json"))
                  + glob.glob(os.path.join(data_dir, "stage0", "recheck-*-ids.txt")))
    srcs += [p for p in (os.path.join(data_dir, "pilot-ids.txt"), os.path.join(data_dir, "pilot-seed.bin"))
             if os.path.exists(p)]
    ensure_private_dir(copy_to)
    ensure_private_dir(os.path.join(copy_to, "stage0"))
    n = 0
    for src in srcs:
        rel = os.path.relpath(src, data_dir)
        dst = os.path.join(copy_to, rel)
        want = f0_extract.sha256_file(src)
        if os.path.exists(dst) and f0_extract.sha256_file(dst) == want:
            continue
        with open(src, "rb") as fh:
            data = fh.read()
        tmp = dst + ".tmp"
        f0_extract._write_temp(tmp, data)
        if f0_extract.sha256_file(tmp) != want:
            os.unlink(tmp)
            raise Refusal("copy differs from the source")
        os.replace(tmp, dst)
        n += 1
    return n


# ── main ─────────────────────────────────────────────────────────────────────────────────

def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("command", choices=["retention", "digest", "session-id", "vps", "status", "backup"])
    ap.add_argument("--require-pass", action="store_true")
    ap.add_argument("--copy-to")
    ap.add_argument("--data-dir", required=True)
    ap.add_argument("--projects-root", default=os.path.expanduser("~/.claude/projects"))
    ap.add_argument("--mcp-glob", default=os.path.expanduser(
        "~/Library/Caches/claude-cli-nodejs/*/mcp-logs-nox-mem/*.jsonl"))
    ap.add_argument("--host", default=os.environ.get("NOX_PREFLIGHT_HOST"))
    ap.add_argument("--ssh", default="ssh")
    args = ap.parse_args(argv)
    now = datetime.now(timezone.utc)
    try:
        rules = Rules(load_json(f0_extract.RULES_PATH))
        if args.command == "status":
            rows = status_table(args.data_dir)
            for item, res, extra in rows:
                print(f"item {item}: {res} {extra}".rstrip())
            ok = all(res == "pass" for _i, res, _e in rows)
            print("stage 0: " + ("pass" if ok else "not passed"))
            return 0 if (ok or not args.require_pass) else 1
        if args.command == "backup":
            if not args.copy_to:
                raise Refusal("no --copy-to")
            n = backup(args.data_dir, args.copy_to)
            print(f"copied: {n}; copy: verified")
            return 0
        if args.command == "retention":
            item, body = 5, check_retention(settings_paths(), rules.raw["min_retention_days"])
        elif args.command == "digest":
            item, body = 3, check_digest(args.projects_root, args.data_dir, rules)
        elif args.command == "session-id":
            item, body = 2, check_session_id(args.projects_root, args.mcp_glob, rules, now)
        else:
            if not args.host:
                raise Refusal("no host: pass --host or set NOX_PREFLIGHT_HOST")
            item, body = 7, check_vps(args.host, args.ssh)
        write_receipt(args.data_dir, item, body, now)
        flat = {k: v for k, v in body.items() if k not in ("result",)}
        print(f"item {item}: {body['result']}")
        print(json.dumps(flat, sort_keys=True))
        return 0 if body["result"] == "pass" else 1
    except (Refusal, f0_extract.Refusal) as exc:
        print(f"refused: {exc}", file=sys.stderr)
        return 3
    except Exception as exc:  # sanitized: class name only
        print(f"error: {type(exc).__name__} at {args.command}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
