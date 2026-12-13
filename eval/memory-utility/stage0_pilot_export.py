#!/usr/bin/env python3
"""Stage-0 pilot exporter (FEASIBILITY §4 items 1 and 6; PROTOCOL §3 "Pilot", §5 "viewer and exporter
separate", §8). Standard library only.

A separate process from the viewer (`stage0_pilot.py`). It receives, on stdin, JSON lines of a closed
format: session ids (UUIDs) for `pilot-ids.txt`, or labels and flags (enums) for the counts file. It
never receives text: any key outside the closed format, any string outside its enum or pattern, is
refused before anything is written, and the refusal names the schema field, never the value.

    stage0_pilot_export.py pilot-ids --data-dir DIR     stdin: {"session_id": "<uuid>"} per line
    stage0_pilot_export.py counts    --data-dir DIR     stdin: header, labels, end (see FORMATS)

Writes, 0600 under 0700 directories, atomically (temporary name, full write, fsync, rename):
    DIR/pilot-ids.txt                          the union of every pilot id, one per line, sorted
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
THRESHOLD = 19  # FEASIBILITY §4 items 1 and 6: at least 19 of 20 agree
DRAW = 20

STRATA_CLASSES = ["owner", "worker", "excluded"]
STRATA_LABELS = ["owner", "worker", "excluded", "unsure"]
INDEX_KINDS = ["edit", "agent", "bash_mutating", "mcp_write", "none"]
INDEX_RELATIONS = ["same", "both_none", "owner_earlier", "owner_later",
                   "owner_none_classifier_some", "owner_some_classifier_none", "unsure"]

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
    "label_index": {
        "kind": {"enum": ["label"]},
        "classifier_kind": {"enum": INDEX_KINDS},
        "relation": {"enum": INDEX_RELATIONS},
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


def cmd_pilot_ids(data_dir: str, stream) -> int:
    new = {check_line(o, "pilot_id")["session_id"] for o in read_lines(stream)}
    ensure_private_dir(data_dir)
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


def counts_index(labels: list) -> dict:
    relations = {r: 0 for r in INDEX_RELATIONS}
    kinds = {k: 0 for k in INDEX_KINDS}
    for o in labels:
        relations[o["relation"]] += 1
        kinds[o["classifier_kind"]] += 1
    return {"agree": relations["same"] + relations["both_none"], "unsure": relations["unsure"],
            "relations": relations, "classifier_kind": kinds}


def cmd_counts(data_dir: str, stream) -> int:
    lines = read_lines(stream)
    if len(lines) < 2:
        raise Refusal("input: header and end required")
    header = check_line(lines[0], "header")
    end = check_line(lines[-1], "end")
    fmt = "label_strata" if header["check"] == "strata" else "label_index"
    labels = [check_line(o, fmt) for o in lines[1:-1]]
    if end["labelled"] != len(labels):
        raise Refusal("end.labelled: mismatch")
    if header["drawn"] != DRAW or len(labels) != DRAW:
        raise Refusal("labels: incomplete check")
    body = counts_strata(labels) if header["check"] == "strata" else counts_index(labels)
    out = {
        "schema": "stage0-pilot-counts.v1",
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
    stage = os.path.join(data_dir, "stage0")
    ensure_private_dir(data_dir)
    ensure_private_dir(stage)
    stamp = header["run_utc"].replace("-", "").replace(":", "")
    path = os.path.join(stage, f"pilot-{header['check']}-{stamp}.json")
    if os.path.exists(path):
        raise Refusal("counts file for this run already exists")
    write_private(path, (json.dumps(out, indent=2, sort_keys=True) + "\n").encode("ascii"))
    print(f"labelled: {len(labels)}; agree: {body['agree']}; threshold: {THRESHOLD}; result: {out['result']}")
    return 0


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("command", choices=["pilot-ids", "counts"])
    ap.add_argument("--data-dir", required=True)
    args = ap.parse_args(argv)
    try:
        if args.command == "pilot-ids":
            return cmd_pilot_ids(args.data_dir, sys.stdin)
        return cmd_counts(args.data_dir, sys.stdin)
    except Refusal as exc:
        print(f"refused: {exc}", file=sys.stderr)
        return 3
    except Exception as exc:  # sanitized: class name only, never a message or a value
        print(f"error: {type(exc).__name__} at {args.command}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
