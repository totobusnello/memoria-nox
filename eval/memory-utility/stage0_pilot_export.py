#!/usr/bin/env python3
"""Stage-0 pilot exporter (FEASIBILITY §4 items 1 and 6; PROTOCOL §3 "Pilot", §5 "viewer and exporter
separate", §8). Standard library only.

A separate process from the viewer (`stage0_pilot.py`). It receives, on stdin, JSON lines of a closed
format: session ids (UUIDs) for `pilot-ids.txt`, or labels and flags (enums) for the counts file. It
never receives text: any key outside the closed format, any string outside its enum or pattern, is
refused before anything is written, and the refusal names the schema field, never the value.

    stage0_pilot_export.py pilot-ids --data-dir DIR [--round N]
                                                        stdin: {"session_id": "<uuid>"} per line; with
                                                        --round, also DIR/stage0/recheck-NN-ids.txt
    stage0_pilot_export.py counts    --data-dir DIR     stdin: header, labels, end (see FORMATS)

Item 6 labels also carry closed categories of the owner's pick and of the classifier's pick (PROTOCOL
§12, F4-v3): a built-in tool name from `BUILTINS`, a Bash verb from the closed lists below (never an
argument, a path or text), or an MCP tool's short name restricted to `[a-z0-9_]{1,48}`; plus which kind
the registered release gives the owner's pick and which rule fired for each pick. A category outside these
is refused. The kind lists are the union over releases: F4-v4 (Amendment 2) gives only `edit`, `agent`
or none, F4-v3 also gave `bash_mutating` and `mcp_write`. Under F4-v4 or later every MCP pick must be
`mcp:other` (no server's tool name is kept), and the counts file keeps no cell below 3 of the joint
`pairs` table nor of the two pick margins (Kimi, counts privacy; the relations, kinds and agreement
stay exact, being the check's result).

Writes, 0600 under 0700 directories, atomically (temporary name, full write, fsync, rename):
    DIR/pilot-ids.txt                          the union of every pilot id, one per line, sorted
    DIR/stage0/recheck-NN-ids.txt              the ids of re-check round NN, written once; a later run
                                               of the same round (after an abort) must send the same ids
    DIR/stage0/pilot-<check>-<UTC stamp>.json  counts of one completed check
stdout: one fixed line with integers only.
"""
from __future__ import annotations

import argparse
import json
import os
import re
import sys
from datetime import datetime, timezone

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)
from f0_extract import ensure_private_dir, write_private  # noqa: E402

UUID_RE = re.compile(r"^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$")
UTC_RE = re.compile(r"^[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2}Z$")
HEX64_RE = re.compile(r"^[0-9a-f]{64}$")
RELEASE_RE = re.compile(r"^F4-v[0-9]{1,2}$")
THRESHOLD = 19  # FEASIBILITY §4 items 1 and 6: at least 19 of 20 agree
DRAW = 20

# Closed vocabulary of pick categories (item 6). The viewer builds categories only from these lists.
BUILTINS = ("Edit", "Write", "MultiEdit", "NotebookEdit", "Agent", "Task", "Read", "Glob", "Grep", "LS",
            "Skill", "WebFetch", "WebSearch", "TodoWrite", "ToolSearch", "SendMessage", "TaskCreate",
            "TaskUpdate", "TaskGet", "TaskList", "TaskOutput", "TaskStop", "KillShell", "BashOutput",
            "AskUserQuestion", "EnterPlanMode", "ExitPlanMode", "EnterWorktree", "ExitWorktree", "NotebookRead",
            "Monitor", "Workflow", "CronCreate", "CronDelete", "CronList", "SlashCommand", "LSP")
BASH_VERBS = ("ls", "cat", "grep", "rg", "find", "head", "tail", "sed", "awk", "echo", "printf", "ssh", "scp",
              "rsync", "curl", "wget", "mkdir", "cp", "mv", "rm", "rmdir", "touch", "ln", "wc", "jq", "sqlite3",
              "pwd", "for", "while", "if", "sleep", "pgrep", "ps", "kill", "pkill", "killall", "launchctl", "chmod",
              "chown", "tee", "open", "osascript", "uv", "pip", "pip3", "pytest", "make", "docker", "tmux", "wt",
              "test", "diff", "sort", "uniq", "cut", "tr", "xargs", "date", "stat", "du", "df", "shasum",
              "sha256sum", "file", "readlink", "realpath", "which", "true", "until", "timeout", "tar", "unzip",
              "brew", "defaults", "crontab", "systemctl", "npx", "basename", "dirname", "mdfind", "plutil",
              "security", "say", "afplay", "lsof", "nc", "dig", "ping", "gzip", "gunzip", "zcat", "base64",
              "openssl", "env", "printenv", "type", "trash", "ditto")
INTERPRETERS = ("python", "python3", "node", "bash", "sh", "zsh", "tsx", "ruby", "perl", "deno", "bun")
INTERPRETER_MODES = ("script", "inline", "module", "other")
GIT_SUBS = ("status", "log", "diff", "show", "add", "commit", "push", "pull", "fetch", "checkout", "switch",
            "branch", "merge", "rebase", "reset", "stash", "worktree", "rev-parse", "ls-files", "ls-tree", "tag",
            "remote", "config", "clone", "restore", "blame", "grep", "init", "submodule", "cherry-pick", "revert",
            "rm", "mv", "clean", "apply", "am", "describe", "shortlog", "reflog", "cat-file", "merge-base",
            "for-each-ref", "symbolic-ref", "check-ignore", "gc", "prune", "notes", "bisect")
GH_SUBS = ("pr", "issue", "api", "run", "workflow", "release", "repo", "auth", "search", "browse", "gist",
           "secret", "label")
PKG_MGRS = ("npm", "pnpm", "yarn")
PKG_SUBS = ("run", "test", "install", "ci", "add", "publish", "exec", "start", "view", "ls", "init")
BASH_SPECIAL = ("path_script", "ship", "shell_only", "empty", "other")


def _bash_categories() -> frozenset:
    out = set(BASH_VERBS) | set(BASH_SPECIAL)
    out |= {f"{i}_{m}" for i in INTERPRETERS for m in INTERPRETER_MODES}
    out |= {"git_" + g.replace("-", "_") for g in GIT_SUBS + ("other",)}
    out |= {"gh_" + g for g in GH_SUBS + ("other",)}
    out |= {f"{m}_{s}" for m in PKG_MGRS for s in PKG_SUBS + ("other",)}
    return frozenset("bash:" + c for c in out)


BASH_CATEGORIES = _bash_categories()
TOOL_CATEGORIES = frozenset("tool:" + b for b in BUILTINS + ("other",))
MCP_CATEGORY_RE = re.compile(r"^mcp:[a-z0-9_]{1,48}$")
RULE_RE = re.compile(r"^(?:none|unsure|tool|mcp_token|bash_rule_[0-9]{2})$")


def is_category(v) -> bool:
    return isinstance(v, str) and (v in ("none", "unsure") or v in TOOL_CATEGORIES or v in BASH_CATEGORIES
                                   or bool(MCP_CATEGORY_RE.match(v)))

STRATA_CLASSES = ["owner", "worker", "excluded"]
STRATA_LABELS = ["owner", "worker", "excluded", "unsure"]
INDEX_KINDS = ["edit", "agent", "bash_mutating", "mcp_write", "none"]
INDEX_RELATIONS = ["same", "both_none", "owner_earlier", "owner_later",
                   "owner_none_classifier_some", "owner_some_classifier_none", "unsure"]
OWNER_PICK_KINDS = ["edit", "agent", "bash_mutating", "mcp_write", "not_counted", "none", "unsure"]

INT = {"type": "int"}
FORMATS = {
    "pilot_id": {"session_id": {"type": "uuid"}},
    "header": {
        "kind": {"enum": ["header"]},
        "check": {"enum": ["strata", "index"]},
        "run_utc": {"type": "utc"},
        "pool_total": INT, "pool_owner": INT, "pool_rest": INT, "drawn": INT,
    },
    "label_strata": {
        "kind": {"enum": ["label"]},
        "classifier": {"enum": STRATA_CLASSES},
        "label": {"enum": STRATA_LABELS},
    },
    "header_index": {
        "kind": {"enum": ["header"]},
        "check": {"enum": ["index"]},
        "run_utc": {"type": "utc"},
        "pool_total": INT, "pool_owner": INT, "pool_rest": INT, "drawn": INT,
        "draw": {"enum": ["pilot", "recheck"]},
        "round": INT,
        "release": {"type": "release"},
        "extractor_sha256": {"type": "hex64"}, "rules_sha256": {"type": "hex64"}, "schema_sha256": {"type": "hex64"},
        "pool_no_reading_owner": INT, "pool_comparator_owner": INT,
        "drawn_from_no_reading": INT, "drawn_from_comparator": INT, "comparator_owner_remaining": INT,
    },
    "label_index": {
        "kind": {"enum": ["label"]},
        "classifier_kind": {"enum": INDEX_KINDS},
        "relation": {"enum": INDEX_RELATIONS},
        "owner_pick": {"type": "category"},
        "owner_pick_kind": {"enum": OWNER_PICK_KINDS},
        "owner_pick_rule": {"type": "rule"},
        "classifier_pick": {"type": "category"},
        "classifier_rule": {"type": "rule"},
    },
    "end": {"kind": {"enum": ["end"]}, "labelled": INT},
}


class Refusal(Exception):
    """The message is a fixed phrase or a schema field name, never input data."""


def check_line(obj, fmt_name: str) -> dict:
    fmt = FORMATS[fmt_name]
    if not isinstance(obj, dict):
        raise Refusal(f"{fmt_name}: not an object")
    for key in obj:
        if key not in fmt:
            raise Refusal(f"{fmt_name}: additional field")
    for key, rule in fmt.items():
        if key not in obj:
            raise Refusal(f"{fmt_name}.{key}: required")
        v = obj[key]
        if "enum" in rule:
            if not isinstance(v, str) or v not in rule["enum"]:
                raise Refusal(f"{fmt_name}.{key}: enum")
        elif rule["type"] == "int":
            if not isinstance(v, int) or isinstance(v, bool) or v < 0:
                raise Refusal(f"{fmt_name}.{key}: integer")
        elif rule["type"] == "uuid":
            if not isinstance(v, str) or not UUID_RE.match(v):
                raise Refusal(f"{fmt_name}.{key}: uuid")
        elif rule["type"] == "utc":
            if not isinstance(v, str) or not UTC_RE.match(v):
                raise Refusal(f"{fmt_name}.{key}: utc")
        elif rule["type"] == "hex64":
            if not isinstance(v, str) or not HEX64_RE.match(v):
                raise Refusal(f"{fmt_name}.{key}: hex64")
        elif rule["type"] == "release":
            if not isinstance(v, str) or not RELEASE_RE.match(v):
                raise Refusal(f"{fmt_name}.{key}: release")
        elif rule["type"] == "category":
            if not is_category(v):
                raise Refusal(f"{fmt_name}.{key}: category")
        elif rule["type"] == "rule":
            if not isinstance(v, str) or not RULE_RE.match(v):
                raise Refusal(f"{fmt_name}.{key}: rule")
    return obj


def read_lines(stream) -> list:
    out = []
    for raw in stream:
        raw = raw.strip()
        if not raw:
            continue
        try:
            out.append(json.loads(raw))
        except ValueError:
            raise Refusal("input: not json") from None
    return out


def cmd_pilot_ids(data_dir: str, stream, round_no: int = 0) -> int:
    new = {check_line(o, "pilot_id")["session_id"] for o in read_lines(stream)}
    ensure_private_dir(data_dir)
    if round_no:
        if len(new) != DRAW:
            raise Refusal("round ids: incomplete draw")
        stage = os.path.join(data_dir, "stage0")
        ensure_private_dir(stage)
        rpath = os.path.join(stage, f"recheck-{round_no:02d}-ids.txt")
        body = "".join(i + "\n" for i in sorted(new)).encode("ascii")
        if os.path.exists(rpath):
            with open(rpath, "rb") as fh:
                if fh.read() != body:
                    raise Refusal("round ids differ from the ids this round already drew")
        else:
            write_private(rpath, body)
    path = os.path.join(data_dir, "pilot-ids.txt")
    old: set = set()
    if os.path.exists(path):
        with open(path, encoding="ascii", errors="replace") as fh:
            for line in fh:
                line = line.strip()
                if not UUID_RE.match(line):
                    raise Refusal("pilot-ids.txt: not a uuid line")
                old.add(line)
    ids = sorted(old | new)
    write_private(path, "".join(i + "\n" for i in ids).encode("ascii"))
    print(f"pilot ids: {len(new)} received, {len(ids)} in file")
    return 0


def counts_strata(labels: list) -> dict:
    confusion = {f"{c}__{l}": 0 for c in STRATA_CLASSES for l in STRATA_LABELS}
    for o in labels:
        confusion[f"{o['classifier']}__{o['label']}"] += 1
    agree = sum(confusion[f"{c}__{c}"] for c in STRATA_CLASSES)
    unsure = sum(confusion[f"{c}__unsure"] for c in STRATA_CLASSES)
    return {"agree": agree, "unsure": unsure, "confusion": confusion}


SMALL = 3  # cells below this are not written (counts privacy, as the census's small-cell rule)


def _small(margin: dict) -> dict:
    return {k: (v if v >= SMALL else "<3") for k, v in margin.items()}


def counts_index(labels: list) -> dict:
    relations = {r: 0 for r in INDEX_RELATIONS}
    kinds = {k: 0 for k in INDEX_KINDS}
    owner_kinds = {k: 0 for k in OWNER_PICK_KINDS}
    owner_pick: dict = {}
    classifier_pick: dict = {}
    pairs: dict = {}
    for o in labels:
        relations[o["relation"]] += 1
        kinds[o["classifier_kind"]] += 1
        owner_kinds[o["owner_pick_kind"]] += 1
        owner_pick[o["owner_pick"]] = owner_pick.get(o["owner_pick"], 0) + 1
        classifier_pick[o["classifier_pick"]] = classifier_pick.get(o["classifier_pick"], 0) + 1
        key = " | ".join((o["relation"], o["owner_pick"], o["owner_pick_kind"], o["owner_pick_rule"],
                          o["classifier_pick"], o["classifier_rule"]))
        pairs[key] = pairs.get(key, 0) + 1
    kept = {k: v for k, v in pairs.items() if v >= SMALL}
    return {"agree": relations["same"] + relations["both_none"], "unsure": relations["unsure"],
            "relations": relations, "classifier_kind": kinds, "owner_pick_kind": owner_kinds,
            "owner_pick": _small(owner_pick), "classifier_pick": _small(classifier_pick),
            "pairs_key": "relation | owner_pick | owner_pick_kind | owner_pick_rule | classifier_pick | classifier_rule",
            "pairs": kept, "pairs_suppressed_sessions": sum(v for v in pairs.values() if v < SMALL)}


def cmd_counts(data_dir: str, stream) -> int:
    lines = read_lines(stream)
    if len(lines) < 2:
        raise Refusal("input: header and end required")
    is_index = isinstance(lines[0], dict) and lines[0].get("check") == "index"
    header = check_line(lines[0], "header_index" if is_index else "header")
    end = check_line(lines[-1], "end")
    fmt = "label_strata" if header["check"] == "strata" else "label_index"
    labels = [check_line(o, fmt) for o in lines[1:-1]]
    if is_index and int(header["release"].split("v")[1]) >= 4:
        for o in labels:  # F4-v4 (Codex 4): an MCP pick is never a decision, and no tool name is kept
            for key in ("owner_pick", "classifier_pick"):
                if o[key].startswith("mcp:") and o[key] != "mcp:other":
                    raise Refusal(f"label_index.{key}: category")
    if end["labelled"] != len(labels):
        raise Refusal("end.labelled: mismatch")
    if header["drawn"] != DRAW or len(labels) != DRAW:
        raise Refusal("labels: incomplete check")
    body = counts_strata(labels) if header["check"] == "strata" else counts_index(labels)
    out = {
        "schema": "stage0-pilot-counts.v3" if is_index else "stage0-pilot-counts.v1",
        "check": header["check"],
        "item": 1 if header["check"] == "strata" else 6,
        "run_utc": header["run_utc"],
        "pool": {"total": header["pool_total"], "owner": header["pool_owner"], "rest": header["pool_rest"]},
        "drawn": header["drawn"],
        "labelled": len(labels),
        "threshold": THRESHOLD,
        "result": "pass" if body["agree"] >= THRESHOLD else "fail",
    }
    out.update(body)
    if is_index:
        out.update({k: header[k] for k in ("draw", "round", "release", "extractor_sha256", "rules_sha256",
                                           "schema_sha256")})
        out["pool"].update({"no_reading_owner": header["pool_no_reading_owner"],
                            "comparator_owner": header["pool_comparator_owner"]})
        out["drawn_from"] = {"no_reading": header["drawn_from_no_reading"],
                             "comparator": header["drawn_from_comparator"]}
        out["comparator_owner_remaining"] = header["comparator_owner_remaining"]
        if header["drawn_from_no_reading"] + header["drawn_from_comparator"] != header["drawn"]:
            raise Refusal("header.drawn_from: mismatch")
    stage = os.path.join(data_dir, "stage0")
    ensure_private_dir(data_dir)
    ensure_private_dir(stage)
    stamp = header["run_utc"].replace("-", "").replace(":", "")
    path = os.path.join(stage, f"pilot-{header['check']}-{stamp}.json")
    if os.path.exists(path):
        raise Refusal("counts file for this run already exists")
    write_private(path, (json.dumps(out, indent=2, sort_keys=True) + "\n").encode("ascii"))
    tail = (f"; comparator owner sessions left for the reading: {out['comparator_owner_remaining']}"
            if is_index else "")
    print(f"labelled: {len(labels)}; agree: {body['agree']}; threshold: {THRESHOLD}; result: {out['result']}{tail}")
    return 0


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("command", choices=["pilot-ids", "counts"])
    ap.add_argument("--data-dir", required=True)
    ap.add_argument("--round", type=int, default=0, choices=range(0, 100), metavar="N")
    args = ap.parse_args(argv)
    try:
        if args.command == "pilot-ids":
            return cmd_pilot_ids(args.data_dir, sys.stdin, args.round)
        return cmd_counts(args.data_dir, sys.stdin)
    except Refusal as exc:
        print(f"refused: {exc}", file=sys.stderr)
        return 3
    except Exception as exc:  # sanitized: class name only, never a message or a value
        print(f"error: {type(exc).__name__} at {args.command}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
