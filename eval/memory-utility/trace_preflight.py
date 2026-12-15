#!/usr/bin/env python3
"""Trace preflight (PROTOCOL §8 "Trace preflight"; FEASIBILITY §2, §4 item 4). Standard library only.

Before every scheduled F0 extraction, and once in stage 0, this reads the production host over ssh,
READ-ONLY, and writes a dated pass/fail receipt in a closed format to the data directory on the Mac.
It fails when any of the three checks fails, and when the host's state cannot be read:

  1. `NOX_SEARCH_TRACE` set in the server's launch environment: the MCP server's launch (an ssh
     command that sources the env file, then runs the served build), the env file itself, the systemd
     units of the nox-mem services (Environment and EnvironmentFiles), and every live nox-mem process
     (command line naming nox-mem or the MCP server, or working directory in the nox-mem tree);
  2. a reader in the served build: any served `dist` file that names `NOX_SEARCH_TRACE`;
  3. any trace file: the path any of the above names, plus files carrying the trace record's signature
     (`"switches":{"ftsCandidates"`, nox-mem 3.11.6 `src/search.ts`) in the nox-mem tree, /tmp, /var/tmp
     and /root (no database, archive or dependency directory read).

The remote script only reads (`grep`, `find`, `systemctl show`, `/proc/*/environ`), under the lowest CPU
and I/O priority, and prints `key=<integer>` lines. The host name comes from `--host` or
`NOX_PREFLIGHT_HOST` and is never written: the receipt holds integers, enums and a UTC time.

    trace_preflight.py --data-dir DIR [--host HOST] [--ssh ssh]
stdout: `trace preflight: pass|fail` and, on fail, the failed check names (schema names).
Exit: 0 pass, 1 fail (receipt written), 3 refused (nothing written).
"""
from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
from datetime import datetime, timezone

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)
from f0_extract import ensure_private_dir, write_private  # noqa: E402

KEYS = ("env_launch", "env_file", "env_systemd", "env_live_procs", "live_procs_checked",
        "dist_present", "dist_files", "reader_files", "trace_named_paths", "trace_signature_files",
        "trace_name_files", "read_errors")

REMOTE = r"""
set -u
ENVF=/root/.openclaw/.env
NM=/root/.openclaw/workspace/tools/nox-mem
SIG='"switches":{"ftsCandidates"'
LOW="nice -n 19 ionice -c3"
$LOW true >/dev/null 2>&1 || LOW="nice -n 19"
err=0
n() { tr -dc '0-9' | sed 's/^$/0/'; }
# 1. launch environment
echo "env_launch=$( (set -a; . "$ENVF" >/dev/null 2>&1; set +a; env) | grep -c '^NOX_SEARCH_TRACE=' | n)"
if [ -r "$ENVF" ]; then echo "env_file=$(grep -cE '^[[:space:]]*(export[[:space:]]+)?NOX_SEARCH_TRACE=' "$ENVF" | n)"; else echo "env_file=0"; err=$((err+1)); fi
sd=0
for u in $(systemctl list-units --type=service --all --no-legend --plain 2>/dev/null | awk '{print $1}' | grep -E '^nox-mem'); do
  sd=$((sd + $(systemctl show -p Environment --value "$u" 2>/dev/null | tr ' ' '\n' | grep -c '^NOX_SEARCH_TRACE=' | n)))
  for f in $(systemctl show -p EnvironmentFiles --value "$u" 2>/dev/null | tr ' ' '\n' | grep '^/' ); do
    [ -r "$f" ] && sd=$((sd + $(grep -cE '^[[:space:]]*(export[[:space:]]+)?NOX_SEARCH_TRACE=' "$f" | n)))
  done
done
echo "env_systemd=$sd"
live=0; checked=0; named=""
pids=$( { pgrep -f 'nox-mem|mcp-server[.]js' 2>/dev/null
          for d in /proc/[0-9]*; do case "$(readlink "$d/cwd" 2>/dev/null)" in "$NM"|"$NM"/*) echo "${d#/proc/}";; esac; done
        } | sort -un )
for p in $pids; do
  [ "$p" = "$$" ] && continue
  if [ -r "/proc/$p/environ" ]; then
    checked=$((checked+1))
    v=$(tr '\0' '\n' < "/proc/$p/environ" 2>/dev/null | grep '^NOX_SEARCH_TRACE=' | head -1 | cut -d= -f2-)
    if [ -n "$v" ] || tr '\0' '\n' < "/proc/$p/environ" 2>/dev/null | grep -q '^NOX_SEARCH_TRACE='; then live=$((live+1)); named="$named $v"; fi
  fi
done
echo "env_live_procs=$live"
echo "live_procs_checked=$checked"
# 2. reader in the served build
if [ -d "$NM/dist" ]; then
  echo "dist_present=1"
  echo "dist_files=$(find "$NM/dist" -type f -name '*.js' | wc -l | n)"
  echo "reader_files=$($LOW grep -rlF NOX_SEARCH_TRACE "$NM/dist" 2>/dev/null | wc -l | n)"
else
  echo "dist_present=0"; echo "dist_files=0"; echo "reader_files=0"
fi
# 3. trace files
fv=$( (set -a; . "$ENVF" >/dev/null 2>&1; set +a; printf '%s' "${NOX_SEARCH_TRACE:-}") )
tn=0
for f in $fv $named; do [ -n "$f" ] && [ -e "$f" ] && tn=$((tn+1)); done
echo "trace_named_paths=$tn"
echo "trace_signature_files=$($LOW grep -rlsIF --exclude-dir=node_modules --exclude-dir=.git --exclude-dir=action-archive --exclude='*.db' --exclude='*.db-*' --exclude='*.sqlite*' --exclude='*.gz' --exclude='*.zst' "$SIG" "$NM" /tmp /var/tmp /root/medicoes 2>/dev/null | wc -l | n)"
echo "trace_name_files=$($LOW find /root /tmp /var/tmp -xdev -maxdepth 6 -type f \( -iname '*search-trace*' -o -iname '*search_trace*' -o -iname '*searchtrace*' \) -not -path '*/node_modules/*' 2>/dev/null | wc -l | n)"
echo "read_errors=$err"
"""


class Refusal(Exception):
    """A precondition failed; the message is a fixed phrase, never host data."""


def parse(stdout: str) -> dict | None:
    """The remote's `key=<integer>` lines; None when any key is missing, repeated or not an integer."""
    out: dict = {}
    for line in stdout.splitlines():
        if "=" not in line:
            continue
        key, _, value = line.strip().partition("=")
        if key not in KEYS:
            continue
        if key in out or not value.isdigit():
            return None
        out[key] = int(value)
    return out if set(out) == set(KEYS) else None


def evaluate(values: dict | None) -> tuple:
    """(result, failed check names). Unreadable state fails, never passes."""
    if values is None:
        return "fail", ["unreadable"]
    failed = []
    if values["env_launch"] or values["env_file"] or values["env_systemd"] or values["env_live_procs"]:
        failed.append("env_set")
    if not values["dist_present"] or not values["dist_files"]:
        failed.append("unreadable_build")
    if values["reader_files"]:
        failed.append("reader_in_build")
    if values["trace_named_paths"] or values["trace_signature_files"] or values["trace_name_files"]:
        failed.append("trace_file")
    if values["read_errors"]:
        failed.append("unreadable")
    return ("fail" if failed else "pass"), failed


def run_remote(ssh: str, host: str, timeout: int = 600) -> dict | None:
    cmd = [ssh, "-o", "BatchMode=yes", "-o", "ConnectTimeout=20", host, "bash -s"]
    try:
        proc = subprocess.run(cmd, input=REMOTE, capture_output=True, text=True, timeout=timeout)
    except (OSError, subprocess.TimeoutExpired):
        return None
    if proc.returncode != 0:
        return None
    return parse(proc.stdout)


def receipt(values: dict | None, result: str, failed: list, now: datetime) -> dict:
    return {
        "schema": "trace-preflight.v1",
        "item": 4,
        "run_utc": now.strftime("%Y-%m-%dT%H:%M:%SZ"),
        "utc_day": now.strftime("%Y-%m-%d"),
        "result": result,
        "failed": failed,
        "checks": {k: (values[k] if values else None) for k in KEYS},
    }


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--data-dir", required=True)
    ap.add_argument("--host", default=os.environ.get("NOX_PREFLIGHT_HOST"))
    ap.add_argument("--ssh", default="ssh")
    args = ap.parse_args(argv)
    try:
        if not args.host:
            raise Refusal("no host: pass --host or set NOX_PREFLIGHT_HOST")
        now = datetime.now(timezone.utc)
        values = run_remote(args.ssh, args.host)
        result, failed = evaluate(values)
        rec = receipt(values, result, failed, now)
        stage = os.path.join(args.data_dir, "stage0")
        ensure_private_dir(args.data_dir)
        ensure_private_dir(stage)
        path = os.path.join(stage, f"trace-preflight-{now.strftime('%Y%m%dT%H%M%SZ')}.json")
        write_private(path, (json.dumps(rec, indent=2, sort_keys=True) + "\n").encode("ascii"))
        print(f"trace preflight: {result}" + (f" ({', '.join(failed)})" if failed else ""))
        return 0 if result == "pass" else 1
    except Refusal as exc:
        print(f"refused: {exc}", file=sys.stderr)
        return 3
    except Exception as exc:  # sanitized: class name only
        print(f"error: {type(exc).__name__} at preflight", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
