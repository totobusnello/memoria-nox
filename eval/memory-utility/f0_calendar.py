#!/usr/bin/env python3
"""F0 calendar runner: the remaining scheduled extractions of PROTOCOL.md v2.3 §3, on the owner's Mac.

Standard library only. The runner itself needs Python >= 3.9 (the Mac's /usr/bin/python3, which launchd
starts). The chain it runs uses ONE pinned interpreter (`--python`, default the Homebrew python@3.14 that ran
the 2026-12-14 F4-v4 comparator re-extraction), and every tick checks its version: Python 3.9's
`datetime.fromisoformat` refuses fractional seconds of other than 3 or 6 digits, which 3.11+ accepts, so
`f0_extract.parse_ts` could give a different record under another interpreter. A version other than
EXPECTED_PYTHON fails the run (receipt and notification); nothing falls back to another interpreter.

Each tick (launchd: hourly at minute 5, and at load) reads the UTC clock and the closed CALENDAR below. An
entry is due from 15:00 UTC of its date (so the two closing runs start after 14:34 UTC, §3) until it is
done. For each period with a due entry, in the order comparator, transition, window, extension, the runner
runs the chain the main session ran on 2026-12-14 (PROTOCOL §3, §8, §9.2), from a frozen copy of this
package whose every file is checked against its install manifest first:

  lock_test        python -I -B -m unittest discover -s tests -k RegistrationLockTest   (fixtures only)
  stage0_status    python -I -B stage0_checks.py status --data-dir D --require-pass
  trace_preflight  python -I -B trace_preflight.py --data-dir D --host H   (read-only on the host, §8)
  extract          python -I -B f0_extract.py extract --period P --data-dir D --copy-to C
  backup           python -I -B stage0_checks.py backup --data-dir D --copy-to C

Exactly once: `runs/extracted-<date>-<period>.json` after an extraction whose output and manifest check out
(a retry after a failed backup does not extract again), `runs/done-<date>-<period>.json` after the backup.
One extraction serves every due entry of its period (a late entry and today's share it). An entry started
after its date is marked late and notified: a missed day is reported, never skipped.

After each window or extension extraction, from that run's records (enums and integers only):
  - §8 weekly delta check: the period's sessions started in the 7 days before the run and how many have
    `instruction_deltas` > 0; none flags a possible client change (notification);
  - §3 "T2 lost again": whether any eligible session (owner or worker) has horizon exposure absent or
    time_varying; the owner is told (notification). Only the boolean is kept.
Once, after the 2027-01-04 window run (§3 "Extension, decided once"): from the F4-v4 window records, per
session the latest with a complete horizon, pilot ids out, the two counts of §3's minimum (owner sessions
with horizon exposure verified, >= 40; sessions of the 2026-11-08 population with horizon exposure
verified, >= 20, counted on L5 or pre-arm sessions only, as §4 reads the 2026-11-08 rule: conformity
correction of 2026-12-14, §12); either unmet -> extend. The arm of each session is the census's own
(`census.py` of the frozen package: `read_arm_log` on D/shim-arm, `read_live_at` from the deploy receipt,
`arm_of` with the record's `start_utc`); L10, contaminated, refused_trace and no_log do not count, and a
missing or malformed log or receipt fails the decision (fail-closed). Those three functions read only
second-precision UTC times, so the runner's interpreter gives them the chain's result. Counts (the
2026-11-08 one also by arm) and decision go to `runs/extension-decision.json`, never overwritten; the
notification says only yes or no. Extension entries run only after `extend`; after
`no_extension` they are marked not applicable. When every entry is done or not applicable the runner writes
`runs/closed.json`, unloads its job and removes its plist.

Writes only under D/runs/ and D/calendar/ (directories 0700, files 0600, whole, fsynced, renamed); every
runs/ record is copied to C/runs/ with the sha256 recomputed at the destination (§8). Receipts carry
integers, booleans, enums, UTC times and file names of this study's own patterns: never a child's output,
a path, a host or a digest. Notifications (osascript) are fixed phrases with a calendar date, a period and
a stage name, at most one per kind, entry and stage per UTC day.

    f0_calendar.py tick      --data-dir D --copy-to C [--python P] [--host H]       (what launchd runs)
    f0_calendar.py dry-run   --now 2026-12-20T15:05:00Z [--assume state|on-time] [--assume-decision ...]
    f0_calendar.py status    --data-dir D
    f0_calendar.py install   --data-dir D --copy-to C --host H [--python P]
    f0_calendar.py uninstall
The host comes from `--host` or NOX_PREFLIGHT_HOST and is written only into the plist that `install` puts
in ~/Library/LaunchAgents, outside every repository. Exit: 0 ok or nothing due, 1 a step failed (receipt
written), 3 refused (nothing written).
"""
from __future__ import annotations

import argparse
import fcntl
import glob
import hashlib
import json
import os
import plistlib
import re
import shutil
import subprocess
import sys
from datetime import date, datetime, timedelta, timezone

HERE = os.path.dirname(os.path.abspath(__file__))
LABEL = "com.toto.memory-utility.f0-calendar"
SAFE_PATH = "/usr/bin:/bin:/usr/sbin:/sbin"
DEFAULT_PYTHON = "/opt/homebrew/opt/python@3.14/bin/python3.14"
EXPECTED_PYTHON = (3, 14)
RELEASE = "F4-v4"  # the extractor release registered last in PROTOCOL §9.2 (a test keeps them equal)
DUE_HOUR_UTC = 15
TICK_MINUTE = 5
PERIOD_ORDER = ("comparator", "transition", "window", "extension")
CHECKED_PERIODS = ("window", "extension")  # §8 delta check and §3 T2 notice
WEEK = timedelta(days=7)
MIN_OWNER_VERIFIED = 40  # §3 "Minimum"
MIN_POP1108_VERIFIED = 20
CLOSING_WINDOW_RUN = "2027-01-04T14:34:00Z"  # §3: the run that closes the window starts at or after this
# §3 minimum, 2026-11-08 count: only L5 or pre-arm sessions (§4; conformity correction 2026-12-14, §12).
# census.arm_of's classes -> the decision's keys; the first two count, the rest are declared and excluded.
ARM_LOG_DIR = "shim-arm"  # D/shim-arm, the shim's event log (§6), the census's --arm-log
POP1108_ARMS = {"L5": "l5", "pre_live": "pre_live", "L10": "l10", "contaminated": "contaminated",
                "refused_trace": "refused_trace", "no_log": "no_log"}
POP1108_COUNTED = ("l5", "pre_live")
DECISION_RULE = "owner_verified>=40 and pop_2026_11_08_verified>=20 on l5 or pre_live"

# PROTOCOL §3 "Calendar", closed. (UTC date, period, what the run is for.)
CALENDAR = (
    ("2026-12-20", "comparator", "the whole comparator again (F4-v4), which completes its horizons"),
    ("2026-12-20", "transition", "counted, never pooled"),
    ("2026-12-20", "window", "first window run"),
    ("2026-12-27", "window", "weekly window run"),
    ("2027-01-03", "window", "weekly window run; the window ends at 14:34 UTC"),
    ("2027-01-04", "window", "closing window run (>= 14:34 UTC); then the extension decision, once"),
    ("2027-01-10", "extension", "only if the decision is extend"),
    ("2027-01-17", "extension", "only if extend; the extension ends at 14:34 UTC"),
    ("2027-01-18", "extension", "closing extension run (>= 14:34 UTC), only if extend"),
)
DECISION_KEY = "2027-01-04-window"

STEP_TIMEOUT = {"lock_test": 900, "stage0_status": 600, "trace_preflight": 1500, "extract": 4 * 3600,
                "backup": 900, "version": 60}
STAGES = ("interpreter", "package", "host", "lock_test", "stage0_status", "trace_preflight", "extract",
          "extract_output", "extract_manifest", "post_check", "backup", "marker", "decision", "copy",
          "decision_missing")
RESULTS = ("pass", "fail", "not_applicable", "blocked")
DECISIONS = ("extend", "no_extension")

UTC_RE = re.compile(r"^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}Z$")
DAY_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")
HOST_RE = re.compile(r"^[A-Za-z0-9._@-]+$")
VERSION_RE = re.compile(r"^(\d+)\.(\d+)\.(\d+)$")
UUID_RE = re.compile(r"^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$")
KEY_RE = re.compile(r"^\d{4}-\d{2}-\d{2}-(comparator|transition|window|extension)$")
RECORDS_RE = re.compile(r"^f0-(comparator|transition|window|extension)-\d{8}T\d{6}Z\.jsonl$")
MANIFEST_RE = re.compile(r"^f0-(comparator|transition|window|extension)-\d{8}T\d{6}Z\.manifest\.json$")
EXTRACT_OUT_RE = re.compile(r"^records written: (\d+)\nsha256: ([0-9a-f]{64})\ncopy: verified\n$")
SCHEMA_RE = re.compile(r"^f0-calendar-[a-z-]+\.v[0-9]+$")
NOTE_RE = re.compile(r"^[0-9A-Za-zÀ-ÿ .,:;()/§>=_-]{1,200}$")
TITLE = "Estudo F0 (memória)"


class Refusal(Exception):
    """A precondition failed; nothing was written. The message is a fixed phrase chosen here."""


class StepFailed(Exception):
    def __init__(self, stage: str, exit_code=None):
        super().__init__(stage)
        self.stage, self.exit_code = stage, exit_code


# ── small helpers ─────────────────────────────────────────────────────────────────────────────────

def parse_utc(text) -> datetime:
    if not isinstance(text, str) or not UTC_RE.match(text):
        raise ValueError("not a UTC second")
    return datetime.strptime(text, "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=timezone.utc)


def fmt(dt: datetime) -> str:
    return dt.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def stamp(dt: datetime) -> str:
    return dt.astimezone(timezone.utc).strftime("%Y%m%dT%H%M%SZ")


def due_at(day: str) -> datetime:
    d = date.fromisoformat(day)
    return datetime(d.year, d.month, d.day, DUE_HOUR_UTC, 0, 0, tzinfo=timezone.utc)


def key_of(day: str, period: str) -> str:
    return f"{day}-{period}"


def sha256_file(path: str) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def ensure_private_dir(path: str) -> None:
    os.makedirs(path, mode=0o700, exist_ok=True)
    os.chmod(path, 0o700)


def _write_temp(tmp: str, data: bytes) -> None:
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


def write_private(path: str, data: bytes) -> None:
    """Whole write under a temporary 0600 name, fsync, rename: an abrupt stop leaves nothing under `path`."""
    tmp = path + ".tmp"
    _write_temp(tmp, data)
    os.replace(tmp, path)


def write_json(path: str, obj: dict) -> None:
    closed(obj)
    write_private(path, (json.dumps(obj, indent=2, sort_keys=True) + "\n").encode("ascii"))


def copy_verified(src: str, dst: str) -> bool:
    """Second copy (§8): a temporary 0600 file in the destination, sha256 recomputed there and compared
    with the source's before the rename. False when an equal copy already existed."""
    want = sha256_file(src)
    if os.path.exists(dst) and sha256_file(dst) == want:
        return False
    with open(src, "rb") as fh:
        data = fh.read()
    tmp = dst + ".tmp"
    _write_temp(tmp, data)
    if sha256_file(tmp) != want:
        os.unlink(tmp)
        raise StepFailed("copy")
    os.replace(tmp, dst)
    return True


def load_json(path: str):
    with open(path, encoding="utf-8") as fh:
        return json.load(fh)


_SAFE_STR = (UTC_RE, DAY_RE, KEY_RE, RECORDS_RE, MANIFEST_RE, SCHEMA_RE, VERSION_RE,
             re.compile(r"^[a-z0-9_]{1,40}$"), re.compile(r"^[0-9a-f]{40}$"),
             re.compile(r"^owner_verified>=40 and pop_2026_11_08_verified>=20 on l5 or pre_live$"))


def closed(obj, path: str = "receipt") -> None:
    """Every file this runner writes holds integers, booleans, null, and strings of the closed patterns
    above (enums, UTC times, dates, keys, this study's file names). Anything else is a bug: refuse."""
    if obj is None or isinstance(obj, bool) or isinstance(obj, int):
        return
    if isinstance(obj, str):
        if not any(p.match(obj) for p in _SAFE_STR):
            raise ValueError(f"open string at {path}")
        return
    if isinstance(obj, list):
        for i, v in enumerate(obj):
            closed(v, f"{path}[{i}]")
        return
    if isinstance(obj, dict):
        for k, v in obj.items():
            if not isinstance(k, str) or not re.match(r"^[a-z0-9_]{1,40}$|^" + KEY_RE.pattern[1:], k):
                raise ValueError(f"open key at {path}")
            closed(v, f"{path}.{k}" if re.match(r"^[a-z0-9_]+$", k) else f"{path}.<key>")
        return
    raise ValueError(f"type at {path}")


def read_periods(pkg: str) -> dict:
    raw = load_json(os.path.join(pkg, "f0_rules.json"))["periods"]
    return {k: (parse_utc(a), parse_utc(b)) for k, (a, b) in raw.items()}


def read_pilot(data_dir: str) -> set:
    path = os.path.join(data_dir, "pilot-ids.txt")
    if not os.path.exists(path):
        return set()
    out = set()
    with open(path, encoding="ascii", errors="replace") as fh:
        for line in fh:
            s = line.strip()
            if not s:
                continue
            if not UUID_RE.match(s):
                raise StepFailed("decision")
            out.add(s)
    return out


def load_census(pkg: str):
    """`census.py` of the frozen package (checked against its manifest at the tick's health check), for §6's
    reading of the arm: `read_arm_log`, `read_live_at`, `arm_of`. It imports `f0_extract` and `stage0_pilot`
    from the same package; the path is restored afterwards."""
    import importlib.util
    saved = list(sys.path)
    try:
        spec = importlib.util.spec_from_file_location("f0_calendar_census", os.path.join(pkg, "census.py"))
        if spec is None or spec.loader is None:
            raise ImportError("census.py")
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
    finally:
        sys.path[:] = saved
    return mod


def package_files(pkg: str) -> dict:
    """relative path -> sha256 for every file of the package, bytecode caches and Finder files out."""
    out = {}
    for root, dirs, files in os.walk(pkg):
        dirs[:] = sorted(d for d in dirs if d != "__pycache__")
        for name in sorted(files):
            if name == ".DS_Store" or name.endswith(".pyc"):
                continue
            full = os.path.join(root, name)
            out[os.path.relpath(full, pkg)] = sha256_file(full)
    return out


def message_ok(text: str) -> bool:
    return bool(NOTE_RE.match(text))


# ── the calendar as a plan ────────────────────────────────────────────────────────────────────────

class Row:
    __slots__ = ("day", "period", "note", "key", "status", "late")

    def __init__(self, day, period, note, status, late):
        self.day, self.period, self.note = day, period, note
        self.key, self.status, self.late = key_of(day, period), status, late


def plan(now: datetime, marks: dict, decision) -> list:
    """Status of every calendar entry at `now`. `marks`: key -> done | extracted | not_applicable.
    Statuses: done, not_applicable, not_yet, due, due_backup_only, waiting_decision, to_mark_not_applicable."""
    rows = []
    for day, period, note in CALENDAR:
        k = key_of(day, period)
        mark = marks.get(k)
        late = now.date() > date.fromisoformat(day)
        if mark in ("done", "not_applicable"):
            status = mark
        elif period == "extension" and decision == "no_extension":
            status = "to_mark_not_applicable"  # at once: the calendar closes after the decision
        elif now < due_at(day):
            status = "not_yet"
        elif period == "extension" and decision is None:
            status = "waiting_decision"
        else:
            status = "due_backup_only" if mark == "extracted" else "due"
        rows.append(Row(day, period, note, status, late))
    return rows


# ── the runner ────────────────────────────────────────────────────────────────────────────────────

class Runner:
    def __init__(self, data_dir: str, copy_to: str, python: str, host: str, now: datetime, pkg: str,
                 osascript: str = "/usr/bin/osascript", launchctl: str = "/bin/launchctl",
                 plist_dir: str = ""):
        self.d, self.c, self.python, self.host, self.now, self.pkg = data_dir, copy_to, python, host, now, pkg
        self.osascript, self.launchctl = osascript, launchctl
        self.plist_dir = plist_dir or os.path.join(os.path.expanduser("~"), "Library", "LaunchAgents")
        self.runs = os.path.join(data_dir, "runs")
        self.notified = os.path.join(self.runs, "notified")
        self.python_version = None
        self.notifications = 0

    # state ------------------------------------------------------------------------------------------
    def marks(self) -> dict:
        out = {}
        for kind in ("extracted", "done", "not-applicable"):
            for p in glob.glob(os.path.join(self.runs, f"{kind}-*.json")):
                k = os.path.basename(p)[len(kind) + 1:-len(".json")]
                if not KEY_RE.match(k):
                    continue
                v = kind.replace("-", "_")
                if v == "extracted" and out.get(k) in ("done", "not_applicable"):
                    continue
                out[k] = v
        return out

    def decision(self):
        path = os.path.join(self.runs, "extension-decision.json")
        if not os.path.exists(path):
            return None
        value = load_json(path).get("decision")
        if value not in DECISIONS:
            raise StepFailed("decision")
        return value

    def child_env(self) -> dict:
        env = {k: os.environ[k] for k in ("HOME", "USER", "LOGNAME", "SSH_AUTH_SOCK", "TMPDIR", "LANG")
               if k in os.environ}
        env["PATH"] = SAFE_PATH
        return env

    # health -----------------------------------------------------------------------------------------
    def check_interpreter(self) -> None:
        try:
            p = subprocess.run([self.python, "-I", "-c", "import sys; print('%d.%d.%d' % sys.version_info[:3])"],
                               capture_output=True, stdin=subprocess.DEVNULL, env=self.child_env(),
                               timeout=STEP_TIMEOUT["version"])
        except (OSError, subprocess.TimeoutExpired):
            raise StepFailed("interpreter")
        text = p.stdout.decode("ascii", "replace").strip()
        m = VERSION_RE.match(text)
        if p.returncode != 0 or not m:
            raise StepFailed("interpreter", p.returncode)
        self.python_version = text
        if (int(m.group(1)), int(m.group(2))) != EXPECTED_PYTHON:
            raise StepFailed("interpreter")

    def check_package(self) -> None:
        path = os.path.join(self.d, "calendar", "pkg-manifest.json")
        try:
            want = load_json(path).get("files")
        except (OSError, ValueError):
            raise StepFailed("package")
        if not isinstance(want, dict) or package_files(self.pkg) != want:
            raise StepFailed("package")

    def health(self):
        """(stage that failed, or None). Interpreter, frozen package, host: before any step runs."""
        try:
            self.check_interpreter()
            self.check_package()
            if not self.host or not HOST_RE.match(self.host):
                raise StepFailed("host")
        except StepFailed as e:
            return e
        return None

    # steps ------------------------------------------------------------------------------------------
    def commands(self, period: str) -> list:
        d, c = self.d, self.c
        return [
            ("lock_test", ["-m", "unittest", "discover", "-s", "tests", "-k", "RegistrationLockTest"]),
            ("stage0_status", ["stage0_checks.py", "status", "--data-dir", d, "--require-pass"]),
            ("trace_preflight", ["trace_preflight.py", "--data-dir", d, "--host", self.host or "$NOX_PREFLIGHT_HOST"]),
            ("extract", ["f0_extract.py", "extract", "--period", period, "--data-dir", d, "--copy-to", c]),
            ("backup", ["stage0_checks.py", "backup", "--data-dir", d, "--copy-to", c]),
        ]

    def step(self, stage: str, args: list) -> str:
        """Run one step; its stdout is returned to the caller and never written anywhere; stderr is dropped."""
        cmd = [self.python, "-I", "-B"] + args
        try:
            p = subprocess.run(cmd, cwd=self.pkg, env=self.child_env(), stdin=subprocess.DEVNULL,
                               capture_output=True, timeout=STEP_TIMEOUT[stage])
        except subprocess.TimeoutExpired:
            raise StepFailed(stage, None)
        except OSError:
            raise StepFailed(stage, None)
        if p.returncode != 0:
            raise StepFailed(stage, p.returncode)
        return p.stdout.decode("ascii", "replace")

    def find_run(self, period: str, out: str) -> dict:
        m = EXTRACT_OUT_RE.match(out)
        if not m:
            raise StepFailed("extract_output")
        n, digest = int(m.group(1)), m.group(2)
        hits = []
        for p in glob.glob(os.path.join(self.d, f"f0-{period}-*.manifest.json")):
            name = os.path.basename(p)
            if not MANIFEST_RE.match(name):
                continue
            try:
                man = load_json(p)
            except (OSError, ValueError):
                continue
            try:
                fresh = parse_utc(man.get("run_utc")) >= self.now  # this tick's run, not an earlier equal file
            except ValueError:
                fresh = False
            if (fresh and man.get("records_sha256") == digest and man.get("records_written") == n
                    and man.get("period") == period and man.get("release") == RELEASE):
                hits.append((name, man))
        if len(hits) != 1:
            raise StepFailed("extract_manifest")
        name, man = hits[0]
        records = name[:-len(".manifest.json")] + ".jsonl"
        rpath = os.path.join(self.d, records)
        if not os.path.exists(rpath) or sha256_file(rpath) != digest:
            raise StepFailed("extract_manifest")
        try:
            run_utc = fmt(parse_utc(man.get("run_utc")))
        except ValueError:
            raise StepFailed("extract_manifest")
        return {"records_written": n, "records_file": records, "manifest_file": name, "run_utc": run_utc}

    # §8 delta week and §3 T2 notice -----------------------------------------------------------------
    def post_checks(self, period: str, run: dict) -> dict:
        lo, _hi = read_periods(self.pkg)[period]
        run_utc = parse_utc(run["run_utc"])
        week_lo = max(lo, run_utc - WEEK)
        week = with_deltas = 0
        t2 = False
        with open(os.path.join(self.d, run["records_file"]), encoding="utf-8") as fh:
            for line in fh:
                r = json.loads(line)
                if not isinstance(r, dict) or r.get("record_kind") != "session":
                    continue
                start = parse_utc(r.get("start_utc"))
                deltas = r.get("instruction_deltas")
                if week_lo <= start < run_utc:
                    week += 1
                    if isinstance(deltas, int) and not isinstance(deltas, bool) and deltas > 0:
                        with_deltas += 1
                if r.get("stratum") in ("owner", "worker") and r.get("exposure_horizon") in ("absent", "time_varying"):
                    t2 = True
        return {"week_sessions": week, "week_sessions_with_deltas": with_deltas,
                "delta_flag": with_deltas == 0, "t2_lost_seen": t2}

    # §3 extension decision --------------------------------------------------------------------------
    def read_arms(self):
        """(arm_of, parse_ts, events, live_at): §6's arm per session as the census reads it (`census.py`
        cmd_batch: `arm_of(events, sid, parse_ts(record start_utc), live_at)`). Fail-closed: census.py that
        cannot be loaded, a missing or malformed shim log (D/shim-arm) or deploy receipt fails the decision."""
        try:
            census = load_census(self.pkg)
        except Exception:
            raise StepFailed("decision")
        try:
            events = census.read_arm_log(os.path.join(self.d, ARM_LOG_DIR))
            live_at = census.read_live_at(self.d)
        except census.Refusal:
            raise StepFailed("decision")
        if events is None:
            raise StepFailed("decision")
        return census.arm_of, census.parse_ts, events, live_at

    def decide(self) -> dict:
        runs = []
        for p in glob.glob(os.path.join(self.d, "f0-window-*.manifest.json")):
            name = os.path.basename(p)
            if not MANIFEST_RE.match(name):
                continue
            man = load_json(p)
            if man.get("release") != RELEASE or man.get("period") != "window":
                continue
            records = os.path.join(self.d, name[:-len(".manifest.json")] + ".jsonl")
            if not os.path.exists(records) or sha256_file(records) != man.get("records_sha256"):
                raise StepFailed("decision")
            runs.append((parse_utc(man.get("run_utc")), records))
        if not runs:
            raise StepFailed("decision")
        runs.sort()
        if runs[-1][0] < parse_utc(CLOSING_WINDOW_RUN):
            raise StepFailed("decision")  # §3: decided after the closing run only
        latest = {}
        for _when, records in runs:
            with open(records, encoding="utf-8") as fh:
                for line in fh:
                    r = json.loads(line)
                    if r.get("record_kind") != "session" or r.get("horizon_complete") is not True:
                        continue
                    sid = r.get("session_id")
                    if not isinstance(sid, str) or not UUID_RE.match(sid):
                        raise StepFailed("decision")
                    latest[sid] = r  # the latest run wins (§3 "the latest F4-v4 record with a complete horizon")
        pilot = read_pilot(self.d)
        kept = [r for sid, r in latest.items() if sid not in pilot]
        owner_v = sum(1 for r in kept if r.get("stratum") == "owner" and r.get("exposure_horizon") == "verified")
        # 2026-11-08 population: L5 or pre-arm sessions only (§4: the L10 arm changes the delivered size, so the
        # rule never reads an L10 session); conformity correction of 2026-12-14 (§12), toward extension.
        arm_of, parse_ts, events, live_at = self.read_arms()
        by_arm = {k: 0 for k in POP1108_ARMS.values()}
        for r in kept:
            if r.get("pop_2026_11_08") is not True or r.get("exposure_horizon") != "verified":
                continue
            start = parse_ts(r.get("start_utc"))
            if start is None:
                raise StepFailed("decision")
            arm = arm_of(events, r["session_id"], start, live_at)
            if arm not in POP1108_ARMS:  # e.g. not_live: the log was read, so this cannot be
                raise StepFailed("decision")
            by_arm[POP1108_ARMS[arm]] += 1
        pop_v = sum(by_arm[k] for k in POP1108_COUNTED)
        met = owner_v >= MIN_OWNER_VERIFIED and pop_v >= MIN_POP1108_VERIFIED
        return {"schema": "f0-calendar-extension-decision.v2", "decided_utc": fmt(self.now),
                "rule": DECISION_RULE, "window_runs": len(runs),
                "owner_verified": owner_v, "pop_2026_11_08_verified": pop_v,
                "pop_2026_11_08_verified_by_arm": by_arm,
                "decision": "no_extension" if met else "extend"}

    # notifications ----------------------------------------------------------------------------------
    def notify(self, kind: str, entry: str, stage: str, text: str) -> None:
        """At most one per (UTC day, kind, entry, stage). Fixed phrases only; a failure is not fatal."""
        if not message_ok(text):
            raise ValueError("notification text outside the closed alphabet")
        ensure_private_dir(self.notified)
        mark = os.path.join(self.notified, f"{self.now.date().isoformat()}-{kind}-{entry}-{stage}")
        if os.path.exists(mark):
            return
        try:
            p = subprocess.run([self.osascript, "-e", f'display notification "{text}" with title "{TITLE}"'],
                               capture_output=True, stdin=subprocess.DEVNULL, timeout=30)
            ok = p.returncode == 0
        except (OSError, subprocess.TimeoutExpired):
            ok = False
        if ok:
            write_private(mark, b"")
            self.notifications += 1

    # one period -------------------------------------------------------------------------------------
    def run_group(self, period: str, group: list) -> list:
        out = []
        base = {r.key: {"key": r.key, "scheduled_date": r.day, "period": period, "late": r.late,
                        "result": "fail", "stage": None, "exit_code": None, "extracted_now": False,
                        "records_written": None, "records_file": None, "week_sessions": None,
                        "week_sessions_with_deltas": None, "delta_flag": None, "t2_lost_seen": None}
                for r in group}
        check_failed = False
        try:
            if any(r.status == "due" for r in group):
                run = None
                for stage, args in self.commands(period):
                    if stage == "backup":
                        break
                    text = self.step(stage, args)
                    if stage == "extract":
                        run = self.find_run(period, text)
                if run is None:
                    raise StepFailed("extract_output")
                for r in group:
                    write_json(os.path.join(self.runs, f"extracted-{r.key}.json"),
                               {"schema": "f0-calendar-extracted.v1", "key": r.key, "extracted_utc": run["run_utc"],
                                "records_written": run["records_written"], "records_file": run["records_file"],
                                "manifest_file": run["manifest_file"]})
                    base[r.key]["extracted_now"] = True
                if period in CHECKED_PERIODS:
                    try:
                        checks = self.post_checks(period, run)
                    except Exception:
                        checks, check_failed = None, True
                        self.notify("fail", group[-1].key, "post_check",
                                    f"F0 {period} de {group[-1].day}: checagem pós-corrida falhou. Avise a sessão principal.")
                    if checks:
                        for r in group:
                            base[r.key].update(checks)
                        if checks["delta_flag"]:
                            self.notify("delta", group[-1].key, "none",
                                        f"F0 {period} de {group[-1].day}: nenhuma sessão da semana com delta de instruções (§8). Possível mudança do cliente.")
                        if checks["t2_lost_seen"]:
                            self.notify("t2", group[-1].key, "none",
                                        f"F0 {period} de {group[-1].day}: sessões com T2 ausente ou variável (§3). Avise a sessão principal.")
            else:
                run = None
            if run is None:
                prev = load_json(os.path.join(self.runs, f"extracted-{group[0].key}.json"))
                run = {"records_written": prev.get("records_written"), "records_file": prev.get("records_file")}
            self.step("backup", self.commands(period)[-1][1])
            for r in group:
                write_json(os.path.join(self.runs, f"done-{r.key}.json"),
                           {"schema": "f0-calendar-done.v1", "key": r.key, "scheduled_date": r.day, "period": period,
                            "done_utc": fmt(self.now), "late": r.late, "shared_by": len(group),
                            "records_written": run["records_written"], "records_file": run["records_file"]})
                # done either way: the extraction and its copy stand; a failed §8/§3 check is reported as the
                # entry's failure (receipt, notification) and is not retried by extracting again
                base[r.key].update({"result": "fail" if check_failed else "pass",
                                    "stage": "post_check" if check_failed else None,
                                    "records_written": run["records_written"], "records_file": run["records_file"]})
                if r.late:
                    self.notify("late", r.key, "none",
                                f"F0 {period} de {r.day} feita com atraso em {self.now.date().isoformat()}.")
        except StepFailed as e:
            for r in group:
                base[r.key].update({"result": "fail", "stage": e.stage,
                                    "exit_code": e.exit_code if isinstance(e.exit_code, int) else None})
            self.notify("fail", group[-1].key, e.stage,
                        f"F0 {period} de {group[-1].day}: falhou em {e.stage}. Tenta de novo na próxima hora. Recibo em memory-utility-data/runs.")
        return [base[r.key] for r in group]

    # the tick ---------------------------------------------------------------------------------------
    def tick(self) -> int:
        ensure_private_dir(self.d)
        ensure_private_dir(self.runs)
        lock_path = os.path.join(self.runs, ".lock")
        lock = open(lock_path, "a")
        os.chmod(lock_path, 0o600)
        try:
            try:
                fcntl.flock(lock.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
            except OSError:
                print("f0-calendar: another tick holds the lock; nothing done")
                return 0
            try:
                return self._tick()
            except Exception as e:  # an internal error is reported too: never a silent hour
                name = type(e).__name__
                self.notify("fail", "all", "internal",
                            f"Calendário F0: erro interno {name if re.match(r'^[A-Za-z]{1,60}$', name) else 'Error'}. Avise a sessão principal.")
                raise
        finally:
            lock.close()

    def _tick(self) -> int:
        if os.path.exists(os.path.join(self.runs, "closed.json")):
            print("f0-calendar: calendar closed; nothing to do")
            return 0
        bad = self.health()
        write_json(os.path.join(self.runs, "last-tick.json"),
                   {"schema": "f0-calendar-last-tick.v1", "run_utc": fmt(self.now), "python_version": self.python_version,
                    "health": bad.stage if bad else "pass"})
        entries, decision_out = [], None
        failed = False
        try:
            decision = self.decision()
        except StepFailed:
            decision, failed = None, True
        rows = plan(self.now, self.marks(), decision)
        actionable = self.decision_pending() or any(
            r.status in ("due", "due_backup_only", "waiting_decision", "to_mark_not_applicable") for r in rows)
        settled = all(r.status in ("done", "not_applicable") for r in rows)
        if not actionable and not settled:
            if bad:
                self.notify("health", "all", bad.stage,
                            f"Calendário F0: verificação {bad.stage} falhou. Nada está pendente agora, mas conserte antes da próxima corrida.")
                print(f"f0-calendar: nothing due; health check failed ({bad.stage})")
                return 1
            print("f0-calendar: nothing due")
            return 0
        if not actionable:
            pass
        elif bad:
            for r in rows:
                if r.status in ("due", "due_backup_only"):
                    entries.append(self._entry(r, "fail", bad.stage, bad.exit_code))
            self.notify("fail", "all", bad.stage,
                        f"Calendário F0: verificação {bad.stage} falhou; nenhuma corrida feita. Recibo em memory-utility-data/runs.")
            failed = True
        else:
            for period in PERIOD_ORDER:
                if period == "extension":
                    decision_out, dfail = self.maybe_decide()
                    failed = failed or dfail
                    try:
                        decision = self.decision()
                    except StepFailed:
                        decision = None
                    rows = plan(self.now, self.marks(), decision)
                group = [r for r in rows if r.period == period and r.status in ("due", "due_backup_only")]
                for r in rows:
                    if r.period != period:
                        continue
                    if r.status == "to_mark_not_applicable":
                        write_json(os.path.join(self.runs, f"not-applicable-{r.key}.json"),
                                   {"schema": "f0-calendar-not-applicable.v1", "key": r.key,
                                    "marked_utc": fmt(self.now), "decision": "no_extension"})
                        entries.append(self._entry(r, "not_applicable", None, None))
                    elif r.status == "waiting_decision":
                        entries.append(self._entry(r, "blocked", "decision_missing", None))
                        self.notify("blocked", r.key, "decision_missing",
                                    f"F0 extension de {r.day}: sem a decisão de extensão (a corrida de 2027-01-04 não fechou). Avise a sessão principal.")
                        failed = True
                if group:
                    res = self.run_group(period, group)
                    entries.extend(res)
                    failed = failed or any(e["result"] != "pass" for e in res)
        closed_now = False
        if all(r.status in ("done", "not_applicable") for r in plan(self.now, self.marks(), self._decision_or_none())):
            write_json(os.path.join(self.runs, "closed.json"),
                       {"schema": "f0-calendar-closed.v1", "closed_utc": fmt(self.now)})
            closed_now = True
        receipt = {"schema": "f0-calendar-receipt.v1", "run_utc": fmt(self.now),
                   "utc_day": self.now.date().isoformat(), "python_version": self.python_version,
                   "health": bad.stage if bad else "pass", "entries": entries, "decision": decision_out,
                   "closed": closed_now, "notifications": self.notifications}
        name = f"receipt-{stamp(self.now)}.json"
        n = 1
        while os.path.exists(os.path.join(self.runs, name)):
            n += 1
            name = f"receipt-{stamp(self.now)}-{n}.json"
        write_json(os.path.join(self.runs, name), receipt)
        copied = self.mirror()
        for e in entries:
            print(f"f0-calendar {e['key']}: {e['result']}" + (f" ({e['stage']})" if e["stage"] else "")
                  + (" late" if e["late"] else "")
                  + (f"; records written: {e['records_written']}" if e["records_written"] is not None else ""))
        if decision_out:
            print(f"f0-calendar: extension decision {decision_out}")
        print(f"f0-calendar: receipt {name}; copied {copied}; notifications {self.notifications}")
        if closed_now:
            self.notify("closed", "all", "none", "Calendário F0 concluído: todas as corridas feitas. O job foi descarregado.")
            uninstall_job(self.launchctl, self.plist_dir)
            print("f0-calendar: calendar closed; job unloaded")
        return 1 if failed else 0

    def _decision_or_none(self):
        try:
            return self.decision()
        except StepFailed:
            return None

    def decision_pending(self) -> bool:
        marks = self.marks()
        return marks.get(DECISION_KEY) == "done" and not os.path.exists(
            os.path.join(self.runs, "extension-decision.json"))

    def maybe_decide(self):
        """(decision made now or None, failed). Once: after the 2027-01-04 window run is done."""
        if not self.decision_pending():
            return None, False
        try:
            dec = self.decide()
        except (StepFailed, OSError, ValueError, KeyError, TypeError):
            self.notify("fail", DECISION_KEY, "decision",
                        "F0: a decisão de extensão (§3) falhou. Avise a sessão principal.")
            return None, True
        path = os.path.join(self.runs, "extension-decision.json")
        if os.path.exists(path):  # never overwritten
            return None, False
        write_json(path, dec)
        self.notify("decision", DECISION_KEY, "none",
                    "Decisão de extensão (§3): " + ("sim, corridas em 10, 17 e 18 de janeiro." if dec["decision"] == "extend"
                                                    else "não. A janela fecha sem extensão."))
        return dec["decision"], False

    def _entry(self, r: Row, result: str, stage, exit_code) -> dict:
        return {"key": r.key, "scheduled_date": r.day, "period": r.period, "late": r.late, "result": result,
                "stage": stage, "exit_code": exit_code if isinstance(exit_code, int) else None,
                "extracted_now": False, "records_written": None, "records_file": None, "week_sessions": None,
                "week_sessions_with_deltas": None, "delta_flag": None, "t2_lost_seen": None}

    def mirror(self) -> int:
        """Copy every runs/ record to C/runs/, sha256 recomputed at the destination (§8)."""
        ensure_private_dir(self.c)
        dst = os.path.join(self.c, "runs")
        ensure_private_dir(dst)
        n = 0
        for p in sorted(glob.glob(os.path.join(self.runs, "*.json"))):
            name = os.path.basename(p)
            if name == "last-tick.json" or name.endswith(".tmp"):
                continue
            if copy_verified(p, os.path.join(dst, name)):
                n += 1
        return n


# ── dry run and status (read-only) ────────────────────────────────────────────────────────────────

def on_time_marks(now: datetime, decision) -> dict:
    """The state if every entry dated before today's UTC date ran on its date."""
    out = {}
    for day, period, _ in CALENDAR:
        if date.fromisoformat(day) < now.date():
            if period == "extension" and decision == "no_extension":
                out[key_of(day, period)] = "not_applicable"
            elif period != "extension" or decision == "extend":
                out[key_of(day, period)] = "done"
    return out


def dry_run(args) -> int:
    now = parse_utc(args.now)
    runner = Runner(args.data_dir, args.copy_to, args.python, "", now, args.pkg_dir)  # host shown as the variable
    if args.assume == "on-time":
        decision = args.assume_decision
        marks = on_time_marks(now, decision)
    else:
        marks = runner.marks() if os.path.isdir(runner.runs) else {}
        decision = runner._decision_or_none() if os.path.isdir(runner.runs) else None
    rows = plan(now, marks, decision)
    print(f"f0-calendar dry-run at {fmt(now)} (state: {args.assume}; extension decision: {decision or 'none yet'}); "
          "nothing is run, written or notified")
    for r in rows:
        extra = {"not_yet": f"not yet (due from {fmt(due_at(r.day))})",
                 "waiting_decision": "waits for the extension decision (made once after the 2027-01-04 run)",
                 "to_mark_not_applicable": "would be marked not applicable (decision: no_extension)",
                 "due_backup_only": "due: backup only (extracted earlier)"}.get(r.status, r.status)
        print(f"  {r.day} {r.period:<11} {extra}" + (" LATE" if r.late and r.status.startswith("due") else ""))
    print(f"  python {args.python}; cwd {args.pkg_dir}")
    any_due = False
    for period in PERIOD_ORDER:
        group = [r for r in rows if r.period == period and r.status in ("due", "due_backup_only")]
        if not group:
            continue
        any_due = True
        steps = runner.commands(period)
        if not any(r.status == "due" for r in group):
            steps = steps[-1:]
        print(f"  would run for {period} (entries: {', '.join(r.key for r in group)}):")
        for stage, a in steps:
            print(f"    {stage:<16} python -I -B {' '.join(a)}")
        if period in CHECKED_PERIODS and any(r.status == "due" for r in group):
            print("    then             §8 delta week and §3 T2 check on this run's records (counts, booleans)")
        if any(r.key == DECISION_KEY for r in group):
            print("    then             §3 extension decision, once (owner_verified >= 40 and pop_2026_11_08_verified >= 20,"
                  " the latter on L5 or pre-arm sessions only, arm read as the census reads it from shim-arm)")
    if not any_due:
        print("  would run: nothing")
    return 0


def status(args) -> int:
    runner = Runner(args.data_dir, args.copy_to, args.python, args.host,
                    datetime.now(timezone.utc).replace(microsecond=0), args.pkg_dir)
    marks = runner.marks() if os.path.isdir(runner.runs) else {}
    decision = runner._decision_or_none() if os.path.isdir(runner.runs) else None
    for r in plan(runner.now, marks, decision):
        detail = ""
        done = os.path.join(runner.runs, f"done-{r.key}.json")
        if r.status == "done" and os.path.exists(done):
            rec = load_json(done)
            detail = f" at {rec.get('done_utc')}" + (" (late)" if rec.get("late") else "") + \
                     f"; records written: {rec.get('records_written')}"
        print(f"{r.day} {r.period:<11} {r.status}{detail}")
    receipts = sorted(glob.glob(os.path.join(runner.runs, "receipt-*.json")))
    if receipts:
        rec = load_json(receipts[-1])
        print(f"last receipt: {os.path.basename(receipts[-1])} health {rec.get('health')}; "
              + "; ".join(f"{e['key']} {e['result']}" + (f" ({e['stage']})" if e.get("stage") else "")
                          for e in rec.get("entries", [])))
    lt = os.path.join(runner.runs, "last-tick.json")
    if os.path.exists(lt):
        rec = load_json(lt)
        print(f"last tick: {rec.get('run_utc')} health {rec.get('health')} python {rec.get('python_version')}")
    print(f"extension decision: {decision or 'none yet'}")
    print("calendar: " + ("closed" if os.path.exists(os.path.join(runner.runs, "closed.json")) else "open"))
    return 0


# ── launchd ───────────────────────────────────────────────────────────────────────────────────────

def plist_path(plist_dir: str) -> str:
    return os.path.join(plist_dir, LABEL + ".plist")


def uninstall_job(launchctl: str, plist_dir: str) -> None:
    """Best effort: unload the job and remove its plist; the data stays."""
    if os.path.exists(plist_path(plist_dir)):
        os.unlink(plist_path(plist_dir))
    try:
        subprocess.run([launchctl, "bootout", f"gui/{os.getuid()}/{LABEL}"], capture_output=True, timeout=30)
    except (OSError, subprocess.TimeoutExpired):
        pass


def build_plist(data_dir: str, copy_to: str, python: str, host: str) -> dict:
    out = os.path.join(data_dir, "calendar", "launchd")
    return {
        "Label": LABEL,
        "ProgramArguments": ["/usr/bin/python3", "-I", "-B", os.path.join(data_dir, "calendar", "pkg", "f0_calendar.py"),
                             "tick", "--data-dir", data_dir, "--copy-to", copy_to, "--python", python],
        "EnvironmentVariables": {"NOX_PREFLIGHT_HOST": host, "PATH": SAFE_PATH},
        "StartCalendarInterval": {"Minute": TICK_MINUTE},  # hourly; launchd runs a missed slot on wake
        "RunAtLoad": True, "ProcessType": "Background",
        "Umask": 0o077,  # launchd creates the stdout/stderr logs; 0600 like every other file
        "StandardOutPath": os.path.join(out, "stdout.log"), "StandardErrorPath": os.path.join(out, "stderr.log"),
    }


def source_commit(src: str):
    try:
        p = subprocess.run(["git", "-C", src, "rev-parse", "HEAD"], capture_output=True, timeout=30)
        q = subprocess.run(["git", "-C", src, "status", "--porcelain", "--", "."], capture_output=True, timeout=30)
    except (OSError, subprocess.TimeoutExpired):
        return None, None
    sha = p.stdout.decode("ascii", "replace").strip()
    if p.returncode != 0 or not re.match(r"^[0-9a-f]{40}$", sha):
        return None, None
    return sha, (q.returncode == 0 and not q.stdout.strip())


def install(args) -> int:
    if not args.host or not HOST_RE.match(args.host):
        raise Refusal("host missing or malformed: pass --host or set NOX_PREFLIGHT_HOST")
    now = datetime.now(timezone.utc).replace(microsecond=0)
    root = os.path.join(args.data_dir, "calendar")
    ensure_private_dir(args.data_dir)
    ensure_private_dir(root)
    ensure_private_dir(os.path.join(args.data_dir, "runs"))
    probe = Runner(args.data_dir, args.copy_to, args.python, args.host, now, HERE)
    try:
        probe.check_interpreter()
    except StepFailed:
        raise Refusal(f"interpreter missing or not Python {EXPECTED_PYTHON[0]}.{EXPECTED_PYTHON[1]}")
    sha, clean = source_commit(HERE)
    if clean is False and not args.allow_dirty:
        raise Refusal("the package has uncommitted changes: install from a clean checkout of main")
    new, pkg = os.path.join(root, "pkg.new"), os.path.join(root, "pkg")
    if os.path.exists(new):
        shutil.rmtree(new)
    shutil.copytree(HERE, new, ignore=shutil.ignore_patterns("__pycache__", "*.pyc", ".DS_Store"))
    for r, ds, fs in os.walk(new):
        os.chmod(r, 0o700)
        for f in fs:
            os.chmod(os.path.join(r, f), 0o600)
    files = package_files(new)
    lock_probe = Runner(args.data_dir, args.copy_to, args.python, args.host, now, new)
    try:
        lock_probe.step("lock_test", lock_probe.commands("window")[0][1])
    except StepFailed:
        shutil.rmtree(new)
        raise Refusal("RegistrationLockTest fails in the frozen copy: nothing installed")
    lock = open(os.path.join(args.data_dir, "runs", ".lock"), "a")
    try:
        fcntl.flock(lock.fileno(), fcntl.LOCK_EX)
        if os.path.exists(pkg):
            shutil.rmtree(pkg)
        os.rename(new, pkg)
        manifest = {"schema": "f0-calendar-pkg.v1", "files": files}  # keys are package paths: not closed()
        write_private(os.path.join(root, "pkg-manifest.json"),
                      (json.dumps(manifest, indent=2, sort_keys=True) + "\n").encode("ascii"))
        write_json(os.path.join(root, "install.json"),
                   {"schema": "f0-calendar-install.v1", "installed_utc": fmt(now), "source_commit": sha,
                    "files": len(files), "python_version": probe.python_version})
    finally:
        lock.close()
    ensure_private_dir(os.path.join(root, "launchd"))
    os.makedirs(args.plist_dir, exist_ok=True)
    path = plist_path(args.plist_dir)
    write_private(path, plistlib.dumps(build_plist(args.data_dir, args.copy_to, args.python, args.host)))
    os.chmod(path, 0o644)
    subprocess.run([args.launchctl, "bootout", f"gui/{os.getuid()}/{LABEL}"], capture_output=True)
    r = subprocess.run([args.launchctl, "bootstrap", f"gui/{os.getuid()}", path], capture_output=True)
    note = subprocess.run([args.osascript, "-e", f'display notification "Calendário F0 instalado: corridas a partir de 20/12, 12h BRT." with title "{TITLE}"'],
                          capture_output=True)
    print(f"f0-calendar install: {len(files)} files frozen; manifest sha256 "
          f"{sha256_file(os.path.join(root, 'pkg-manifest.json'))}; python {probe.python_version}; "
          f"source commit {sha or 'unknown'}; launchctl bootstrap exit {r.returncode}; test notification exit {note.returncode}")
    return 0 if r.returncode == 0 else 1


def uninstall(args) -> int:
    uninstall_job(args.launchctl, args.plist_dir)
    print("f0-calendar uninstall: job unloaded, plist removed, data kept")
    return 0


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="F0 calendar runner (PROTOCOL v2.3 §3).")
    ap.add_argument("command", choices=["tick", "dry-run", "status", "install", "uninstall"])
    ap.add_argument("--data-dir", default=os.path.expanduser("~/memory-utility-data"))
    ap.add_argument("--copy-to", default=os.path.expanduser("~/Backups/memory-utility-data-copy"))
    ap.add_argument("--python", default=DEFAULT_PYTHON)
    ap.add_argument("--host", default=os.environ.get("NOX_PREFLIGHT_HOST", ""))
    ap.add_argument("--now", default="", help="dry-run: the UTC instant to plan for (YYYY-MM-DDTHH:MM:SSZ)")
    ap.add_argument("--assume", choices=["state", "on-time"], default="state",
                    help="dry-run: the markers in the data directory, or every earlier entry done on its date")
    ap.add_argument("--assume-decision", choices=list(DECISIONS), default=None)
    ap.add_argument("--pkg-dir", default=HERE, help=argparse.SUPPRESS)  # tests
    ap.add_argument("--osascript", default="/usr/bin/osascript", help=argparse.SUPPRESS)  # tests
    ap.add_argument("--launchctl", default="/bin/launchctl", help=argparse.SUPPRESS)  # tests
    ap.add_argument("--plist-dir", default=os.path.join(os.path.expanduser("~"), "Library", "LaunchAgents"),
                    help=argparse.SUPPRESS)  # tests
    ap.add_argument("--tick-now", default="", help=argparse.SUPPRESS)  # tests: the tick's clock
    ap.add_argument("--allow-dirty", action="store_true", help=argparse.SUPPRESS)  # tests: install from a work tree
    args = ap.parse_args(argv)
    try:
        for value in (args.now, args.tick_now):
            if value:
                try:
                    parse_utc(value)
                except ValueError:
                    raise Refusal("time not YYYY-MM-DDTHH:MM:SSZ")
        if args.command == "uninstall":
            return uninstall(args)
        if args.command == "install":
            return install(args)
        if args.command == "status":
            return status(args)
        if args.command == "dry-run":
            if not args.now:
                raise Refusal("dry-run needs --now")
            return dry_run(args)
        now = parse_utc(args.tick_now) if args.tick_now else datetime.now(timezone.utc).replace(microsecond=0)
        return Runner(args.data_dir, args.copy_to, args.python, args.host, now, args.pkg_dir,
                      args.osascript, args.launchctl, args.plist_dir).tick()
    except Refusal as e:
        print(f"f0-calendar: refused ({e})")
        return 3
    except Exception as e:  # never a value: the class only
        print(f"f0-calendar: error {type(e).__name__}")
        return 1


if __name__ == "__main__":
    sys.exit(main())
