#!/usr/bin/env python3
"""F0-b census exporter (PROTOCOL.md v2.2 §5 "Stored", "Reported"; §8). Standard library only.

A separate process from the viewer (`census.py`). It receives, on stdin, JSON lines of a closed format:
session ids (UUIDs), enum labels and computed flags. It never receives text: any key outside the format,
any string outside its enum or pattern, any inconsistent combination is refused before anything is
written, and the refusal names a schema field, never a value.

    census_export.py open   --data-dir DIR    stdin: one "batch" line, then "queue" and "lost" lines
    census_export.py reveal --data-dir DIR    stdin: one "reveal" line (pending -> revealed)
    census_export.py commit --data-dir DIR    stdin: one "commit" line (labels and flags of one session)
    census_export.py close  --data-dir DIR    deletes the queue; pending sessions are counted unlabelled
    census_export.py backup --data-dir DIR --copy-to DIR2    second copy, sha256 checked at the destination
    census_export.py report --data-dir DIR    only after close: tables with complementary suppression

State: DIR/census/census-state.json (0600 under 0700 directories), rewritten whole and atomically (temporary
name, full write, fsync, rename) at each step, so a session is counted at most once:
- `queue`: sampled session id -> pending | revealed | done. No label is ever stored by id; the queue is
  deleted at close (§5: "deleted at close; no session table survives").
- `batches`: per ISO week of the run (the weekly batch), `cells` (count per combination of labels and
  flags) and `coverage` (queued, labelled, not_applicable_no_index, lost, abandoned_after_reveal,
  unlabelled_at_close) plus the last run's on-disk snapshot.
A session whose reveal was shown and whose labels never arrived (the process stopped) is counted
`abandoned_after_reveal` at the next open and never shown again, so no label is given after a reveal.
stdout: one fixed line with integers only (report: markdown tables of aggregates).
"""
from __future__ import annotations

import argparse
import json
import os
import re
import sys
from datetime import datetime, timezone
from fractions import Fraction

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)
from f0_extract import _write_temp, ensure_private_dir, sha256_file, write_private  # noqa: E402

STATE_DIR = "census"
STATE_FILE = "census-state.json"
SCHEMA = "census-state.v1"
THRESHOLD = 3_650_722_201  # PROTOCOL §5: floor(0.85 * 2^32)
SMALL = 3                  # PROTOCOL §5: a cell below 3 prints "<3"

UUID_RE = re.compile(r"^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$")
UTC_RE = re.compile(r"^[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2}Z$")
HEX64_RE = re.compile(r"^[0-9a-f]{64}$")
WEEK_RE = re.compile(r"^[0-9]{4}-W[0-9]{2}$")

N1 = ["yes", "no", "unsure", "not_applicable_no_index"]
N3 = ["yes", "no", "unsure", "not_asked"]
N2B = ["yes", "no", "unsure", "not_asked"]
X = ["yes", "no", "not_asked"]
Q = ["yes", "partly", "no", "not_applicable", "not_asked"]
N2 = ["existed", "absent", "not_verifiable", "not_asked"]
INDEX_KINDS = ["edit", "agent", "none"]  # the primary index decision only (PROTOCOL §4, Amendment 2)
TRI = ["true", "false", "na"]
BOOL = ["true", "false"]
EXP_INDEX = ["verified", "other_digest", "absent", "unknown", "no_index_decision"]
EXP_HORIZON = ["verified", "absent", "time_varying", "other_digest", "unknown"]
ARM = ["not_live", "pre_live", "L5", "L10", "contaminated", "no_log", "refused_trace"]

# the order of a cell key; labels first, then the computed flags (§5 "Stored")
KEY = (("n1", N1), ("n3", N3), ("n2b", N2B), ("x", X), ("q", Q), ("n2", N2),
       ("index_kind", INDEX_KINDS), ("timely_attempted", TRI), ("timely_executed", TRI),
       ("timely_delivered", TRI), ("any_search", BOOL), ("exposure_at_index", EXP_INDEX),
       ("exposure_horizon", EXP_HORIZON), ("arm", ARM))

INT = {"type": "int"}
SNAPSHOT_KEYS = ("eligible_on_disk", "in_sample_on_disk", "pilot_excluded", "horizon_open_in_sample",
                 "mcp_only_in_sample")
COVERAGE_KEYS = ("queued", "labelled", "not_applicable_no_index", "lost", "abandoned_after_reveal",
                 "unlabelled_at_close")
FORMATS = {
    "batch": dict({"kind": {"enum": ["batch"]}, "batch_utc": {"type": "utc"},
                   "seed_sha256": {"type": "hex64"}}, **{k: INT for k in SNAPSHOT_KEYS}),
    "queue": {"kind": {"enum": ["queue"]}, "session_id": {"type": "uuid"}},
    "lost": {"kind": {"enum": ["lost"]}, "session_id": {"type": "uuid"}},
    "reveal": {"kind": {"enum": ["reveal"]}, "session_id": {"type": "uuid"}},
    "commit": dict({"kind": {"enum": ["commit"]}, "batch_utc": {"type": "utc"}, "session_id": {"type": "uuid"}},
                   **{k: {"enum": vals} for k, vals in KEY}),
}


class Refusal(Exception):
    """The message is a fixed phrase or a schema field name, never input data."""


# ── closed format ────────────────────────────────────────────────────────────────────────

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
        else:
            pattern = {"uuid": UUID_RE, "utc": UTC_RE, "hex64": HEX64_RE}[rule["type"]]
            if not isinstance(v, str) or not pattern.match(v):
                raise Refusal(f"{fmt_name}.{key}: {rule['type']}")
    return obj


def check_commit_consistency(c: dict) -> None:
    """Combinations the protocol cannot produce are refused (field names only in the message)."""
    no_index = c["n1"] == "not_applicable_no_index"
    if no_index != (c["index_kind"] == "none"):
        raise Refusal("commit.index_kind: inconsistent with n1")
    if no_index != (c["exposure_at_index"] == "no_index_decision"):
        raise Refusal("commit.exposure_at_index: inconsistent with n1")
    for k in ("timely_attempted", "timely_executed", "timely_delivered"):
        if no_index != (c[k] == "na"):
            raise Refusal(f"commit.{k}: inconsistent with n1")
    for k in ("n3", "n2b", "x", "q", "n2"):
        if no_index != (c[k] == "not_asked"):
            raise Refusal(f"commit.{k}: inconsistent with n1")
    if c["n1"] == "no" and c["n2"] != "not_verifiable":
        raise Refusal("commit.n2: no fact to verify when n1 is no")
    if c["timely_delivered"] == "true" and c["timely_executed"] != "true":
        raise Refusal("commit.timely_delivered: inconsistent")
    if c["timely_executed"] == "true" and c["timely_attempted"] != "true":
        raise Refusal("commit.timely_executed: inconsistent")
    if c["any_search"] == "false" and c["timely_attempted"] == "true":
        raise Refusal("commit.any_search: inconsistent")


def cell_key(c: dict) -> str:
    return "|".join(f"{k}={c[k]}" for k, _ in KEY)


def parse_cell_key(key: str) -> dict:
    parts = key.split("|")
    if len(parts) != len(KEY):
        raise Refusal("state.cells: key")
    out = {}
    for part, (name, vals) in zip(parts, KEY):
        k, _, v = part.partition("=")
        if k != name or v not in vals:
            raise Refusal("state.cells: key")
        out[k] = v
    return out


def week_of(utc: str) -> str:
    dt = datetime.strptime(utc, "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=timezone.utc)
    y, w, _ = dt.isocalendar()
    return f"{y}-W{w:02d}"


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


# ── state ────────────────────────────────────────────────────────────────────────────────

def state_path(data_dir: str) -> str:
    return os.path.join(data_dir, STATE_DIR, STATE_FILE)


def empty_state() -> dict:
    return {"schema": SCHEMA, "threshold": THRESHOLD, "seed_sha256": None, "closed": False, "queue": {},
            "batches": {}}


def validate_state(s) -> dict:
    """The state file is re-checked on every read: ids, enums and integers only."""
    if not isinstance(s, dict) or s.get("schema") != SCHEMA or s.get("threshold") != THRESHOLD:
        raise Refusal("state: schema")
    allowed = {"schema", "threshold", "seed_sha256", "closed", "queue", "batches"}
    if set(s) - allowed or not isinstance(s.get("closed"), bool):
        raise Refusal("state: additional field")
    if s["seed_sha256"] is not None and not (isinstance(s["seed_sha256"], str) and HEX64_RE.match(s["seed_sha256"])):
        raise Refusal("state.seed_sha256: hex64")
    if "queue" in s:
        if s["closed"] or not isinstance(s["queue"], dict):
            raise Refusal("state.queue: object")
        for k, v in s["queue"].items():
            if not UUID_RE.match(k) or v not in ("pending", "revealed", "done"):
                raise Refusal("state.queue: entry")
    elif not s["closed"]:
        raise Refusal("state.queue: required")
    if not isinstance(s.get("batches"), dict):
        raise Refusal("state.batches: object")
    for wk, b in s["batches"].items():
        if not WEEK_RE.match(wk) or not isinstance(b, dict) or set(b) != {"runs", "snapshot", "coverage", "cells"}:
            raise Refusal("state.batches: entry")
        for part, keys in (("snapshot", SNAPSHOT_KEYS), ("coverage", COVERAGE_KEYS)):
            if not isinstance(b[part], dict) or set(b[part]) != set(keys):
                raise Refusal(f"state.batches.{part}: keys")
        for v in [b["runs"], *b["snapshot"].values(), *b["coverage"].values(), *b["cells"].values()]:
            if not isinstance(v, int) or isinstance(v, bool) or v < 0:
                raise Refusal("state.batches: integer")
        for k in b["cells"]:
            parse_cell_key(k)
    return s


def load_state(data_dir: str) -> dict:
    path = state_path(data_dir)
    if not os.path.exists(path):
        return empty_state()
    with open(path, encoding="ascii") as fh:
        return validate_state(json.load(fh))


def save_state(data_dir: str, s: dict) -> None:
    validate_state(s)
    ensure_private_dir(data_dir)
    ensure_private_dir(os.path.join(data_dir, STATE_DIR))
    write_private(state_path(data_dir), (json.dumps(s, indent=1, sort_keys=True) + "\n").encode("ascii"))


def batch_entry(s: dict, week: str) -> dict:
    return s["batches"].setdefault(week, {"runs": 0, "snapshot": {k: 0 for k in SNAPSHOT_KEYS},
                                          "coverage": {k: 0 for k in COVERAGE_KEYS}, "cells": {}})


def open_state(data_dir: str) -> dict:
    s = load_state(data_dir)
    if s["closed"]:
        raise Refusal("census already closed")
    return s


# ── commands that write ──────────────────────────────────────────────────────────────────

def cmd_open(data_dir: str, stream) -> int:
    lines = read_lines(stream)
    if not lines:
        raise Refusal("input: batch line required")
    head = check_line(lines[0], "batch")
    new, lost = [], []
    for o in lines[1:]:
        kind = o.get("kind") if isinstance(o, dict) else None
        if kind == "queue":
            new.append(check_line(o, "queue")["session_id"])
        elif kind == "lost":
            lost.append(check_line(o, "lost")["session_id"])
        else:
            raise Refusal("input: kind")
    s = open_state(data_dir)
    if s["seed_sha256"] is None:
        s["seed_sha256"] = head["seed_sha256"]
    elif s["seed_sha256"] != head["seed_sha256"]:
        raise Refusal("batch.seed_sha256: differs from the state's")
    b = batch_entry(s, week_of(head["batch_utc"]))
    b["runs"] += 1
    b["snapshot"] = {k: head[k] for k in SNAPSHOT_KEYS}
    abandoned = 0
    for sid, st in s["queue"].items():  # a reveal shown in an earlier run whose labels never arrived
        if st == "revealed":
            s["queue"][sid] = "done"
            abandoned += 1
    b["coverage"]["abandoned_after_reveal"] += abandoned
    for sid in lost:
        if s["queue"].get(sid) != "pending":
            raise Refusal("lost: not a pending session")
        s["queue"][sid] = "done"
        b["coverage"]["lost"] += 1
    for sid in new:
        if sid in s["queue"]:
            raise Refusal("queue: already queued")
        s["queue"][sid] = "pending"
        b["coverage"]["queued"] += 1
    save_state(data_dir, s)
    pending = sum(1 for v in s["queue"].values() if v == "pending")
    print(f"queued: {len(new)}; lost: {len(lost)}; abandoned: {abandoned}; pending: {pending}")
    return 0


def cmd_reveal(data_dir: str, stream) -> int:
    lines = read_lines(stream)
    if len(lines) != 1:
        raise Refusal("input: one reveal line")
    sid = check_line(lines[0], "reveal")["session_id"]
    s = open_state(data_dir)
    if s["queue"].get(sid) != "pending":
        raise Refusal("reveal: not a pending session")
    s["queue"][sid] = "revealed"
    save_state(data_dir, s)
    print("revealed: 1")
    return 0


def cmd_commit(data_dir: str, stream) -> int:
    lines = read_lines(stream)
    if len(lines) != 1:
        raise Refusal("input: one commit line")
    c = check_line(lines[0], "commit")
    check_commit_consistency(c)
    s = open_state(data_dir)
    state = s["queue"].get(c["session_id"])
    need = "pending" if c["n1"] == "not_applicable_no_index" else "revealed"
    if state != need:
        raise Refusal("commit: session not in the state this label needs")
    week = week_of(c["batch_utc"])
    if week not in s["batches"]:
        raise Refusal("commit: batch not opened")
    b = s["batches"][week]
    key = cell_key(c)
    b["cells"][key] = b["cells"].get(key, 0) + 1
    b["coverage"]["not_applicable_no_index" if need == "pending" else "labelled"] += 1
    s["queue"][c["session_id"]] = "done"
    save_state(data_dir, s)
    print("committed: 1")
    return 0


def cmd_close(data_dir: str) -> int:
    s = open_state(data_dir)
    if not s["batches"]:
        raise Refusal("no batch to close")
    last = sorted(s["batches"])[-1]
    b = s["batches"][last]
    unl = sum(1 for v in s["queue"].values() if v == "pending")
    ab = sum(1 for v in s["queue"].values() if v == "revealed")
    b["coverage"]["unlabelled_at_close"] += unl
    b["coverage"]["abandoned_after_reveal"] += ab
    del s["queue"]
    s["closed"] = True
    save_state(data_dir, s)
    print(f"closed; unlabelled: {unl}; abandoned: {ab}")
    return 0


def cmd_backup(data_dir: str, copy_to: str) -> int:
    """Second copy (§8): temporary 0600 file in the destination, sha256 recomputed there and compared with
    the source before the rename; the earlier copy is replaced only by a verified one."""
    src = state_path(data_dir)
    if not os.path.exists(src):
        raise Refusal("no state to copy")
    ensure_private_dir(copy_to)
    ensure_private_dir(os.path.join(copy_to, STATE_DIR))
    dst = os.path.join(copy_to, STATE_DIR, STATE_FILE)
    want = sha256_file(src)
    with open(src, "rb") as fh:
        data = fh.read()
    tmp = dst + ".tmp"
    _write_temp(tmp, data)
    if sha256_file(tmp) != want:
        os.unlink(tmp)
        raise Refusal("copy differs from the source")
    os.replace(tmp, dst)
    print("copy: verified")
    return 0


# ── complementary small-cell suppression (§5 "Reported") ──────────────────────────────────
#
# A family is one two-way table (rows x cols) over a population, optionally also shown per batch. Every
# printed number is a linear functional of the family's base cells (batch, row, col): a cell, a row or
# column margin, a total, per batch and over all batches. A number below SMALL is primary-suppressed
# ("<3", margins included). Then, until no primary number can be recovered, a second number in the same
# row, column or position of another batch is suppressed, else the margin that recovers it is dropped:
#   - recovered by subtraction = the primary's functional lies in the span of the printed ones (exact
#     rational arithmetic for the final audit);
#   - recovered by non-negativity = a printed margin minus its printed cells leaves 0 over suppressed
#     cells, so each of them is 0.
# Families share the functionals that depend on N1 alone (the N1 totals and the grand total): one that a
# family prints, or can derive from what it prints, counts as printed in every family, and one dropped
# anywhere is dropped everywhere; the families are re-run until nothing changes.

_P = (1 << 61) - 1


def _reduce(basis: list, v: list, mod: int | None) -> list:
    for col, row in basis:
        c = v[col]
        if c:
            v = [(a - c * b) % mod for a, b in zip(v, row)] if mod else [a - c * b for a, b in zip(v, row)]
    return v


def _basis(vectors: list, mod: int | None) -> list:
    basis = []
    for v in vectors:
        r = _reduce(basis, list(v) if mod else [Fraction(a) for a in v], mod)
        piv = next((i for i, a in enumerate(r) if a), None)
        if piv is None:
            continue
        inv = pow(r[piv], -1, mod) if mod else 1 / r[piv]
        basis.append((piv, [(a * inv) % mod for a in r] if mod else [a * inv for a in r]))
    return basis


def _in_span(basis: list, v: list, mod: int | None) -> bool:
    return not any(_reduce(basis, list(v) if mod else [Fraction(a) for a in v], mod))


class Family:
    def __init__(self, name: str, rows: list, cols: list, batches: list, counts: dict,
                 shared: dict | None = None):
        """counts: (batch, row, col) -> int. shared: local functional id -> global id."""
        self.name, self.rows, self.cols = name, rows, cols
        self.batches = batches if len(batches) > 1 else ["ALL"]
        self.base = [(b, r, c) for b in self.batches for r in rows for c in cols]
        if self.batches == ["ALL"]:
            counts = {("ALL", r, c): sum(n for (_b, rr, cc), n in counts.items() if rr == r and cc == c)
                      for r in rows for c in cols}
        self.counts = {k: counts.get(k, 0) for k in self.base}
        levels = (self.batches + ["ALL"]) if self.batches != ["ALL"] else ["ALL"]
        self.funcs = {}
        for lvl in levels:
            for r in rows:
                for c in cols:
                    self.funcs[("cell", lvl, r, c)] = lambda b, rr, cc, lvl=lvl, r=r, c=c: (
                        (lvl == "ALL" or b == lvl) and rr == r and cc == c)
            for r in rows:
                self.funcs[("row", lvl, r)] = lambda b, rr, cc, lvl=lvl, r=r: (lvl == "ALL" or b == lvl) and rr == r
            for c in cols:
                self.funcs[("col", lvl, c)] = lambda b, rr, cc, lvl=lvl, c=c: (lvl == "ALL" or b == lvl) and cc == c
            self.funcs[("tot", lvl)] = lambda b, rr, cc, lvl=lvl: lvl == "ALL" or b == lvl
        self.vec = {f: [1 if pred(*k) else 0 for k in self.base] for f, pred in self.funcs.items()}
        self.value = {f: sum(self.counts[k] for k, on in zip(self.base, self.vec[f]) if on) for f in self.funcs}
        self.shared = shared or {}

    def cells_of(self, f) -> list:
        """Cell functionals at the same level that make up a margin."""
        kind, lvl = f[0], f[1]
        if kind == "row":
            return [("cell", lvl, f[2], c) for c in self.cols]
        if kind == "col":
            return [("cell", lvl, r, f[2]) for r in self.rows]
        if kind == "tot":
            return [("cell", lvl, r, c) for r in self.rows for c in self.cols]
        return []

    def margins_of(self, f) -> list:
        _, lvl, r, c = f
        return [("row", lvl, r), ("col", lvl, c), ("tot", lvl)]

    def sibling_margins(self, f) -> list:
        """Margins that, with f, add up to a total (other rows or columns, the total, other levels)."""
        kind, lvl = f[0], f[1]
        levels = self.batches + ["ALL"] if self.batches != ["ALL"] else ["ALL"]
        out = []
        if kind == "row":
            out += [("row", lvl, r) for r in self.rows if r != f[2]] + [("tot", lvl)]
            out += [("row", l2, f[2]) for l2 in levels if l2 != lvl]
        elif kind == "col":
            out += [("col", lvl, c) for c in self.cols if c != f[2]] + [("tot", lvl)]
            out += [("col", l2, f[2]) for l2 in levels if l2 != lvl]
        else:
            out += [("tot", l2) for l2 in levels if l2 != lvl]
            out += [("row", lvl, r) for r in self.rows] + [("col", lvl, c) for c in self.cols]
        return out

    def partners(self, f) -> list:
        _, lvl, r, c = f
        out = [("cell", lvl, r, cc) for cc in self.cols if cc != c]
        out += [("cell", lvl, rr, c) for rr in self.rows if rr != r]
        if self.batches != ["ALL"]:
            out += [("cell", l2, r, c) for l2 in self.batches + ["ALL"] if l2 != lvl]
        return out


class SuppressionImpossible(Exception):
    pass


def _suppress_family(fam: Family, public: set, dropped: set) -> dict:
    """status per functional: pub, primary, comp (complementary cell) or drop (margin not printed)."""
    status = {}
    for f in fam.funcs:
        g = fam.shared.get(f)
        if fam.value[f] < SMALL:
            status[f] = "primary"
        elif g is not None and g in dropped and g not in public:
            status[f] = "drop"
        else:
            status[f] = "pub"
    primary = [f for f in fam.funcs if status[f] == "primary"]

    def printed(f):
        return status[f] == "pub" or (fam.shared.get(f) in public)

    def zero_residual(f):
        """A printed margin whose printed cells leave 0 for its suppressed cells discloses them."""
        if f[0] == "cell" or not printed(f):
            return False
        cells = fam.cells_of(f)
        hidden = [c for c in cells if not printed(c)]
        return bool(hidden) and fam.value[f] - sum(fam.value[c] for c in cells if printed(c)) == 0

    for _ in range(4 * len(fam.funcs) + 8):
        basis = _basis([fam.vec[f] for f in fam.funcs if printed(f)], _P)
        exposed = [f for f in primary if _in_span(basis, fam.vec[f], _P)]
        zeros = [m for m in fam.funcs if zero_residual(m)]
        if not exposed and not zeros:
            exact = _basis([fam.vec[f] for f in fam.funcs if printed(f)], None)
            exposed = [f for f in primary if _in_span(exact, fam.vec[f], None)]
            if not exposed:
                return status
        # one fix per pass, then the audit again: fewer numbers hidden than fixing every exposure at once
        if not (_hide_for_cell(fam, status, printed, public, exposed[0]) if exposed and exposed[0][0] == "cell"
                else _hide_for_margin(fam, status, public, exposed[0]) if exposed
                else _hide_for_zero(fam, status, public, zeros[0])):
            if not _hide_any(fam, status, public):
                raise SuppressionImpossible(fam.name)
    raise SuppressionImpossible(fam.name)


def _hideable(fam: Family, status: dict, public: set, g) -> bool:
    return status[g] == "pub" and fam.shared.get(g) not in public


def _hide(fam: Family, status: dict, cand: list) -> bool:
    if not cand:
        return False
    g = min(cand, key=lambda c: (fam.value[c], str(c)))
    status[g] = "comp" if g[0] == "cell" else "drop"
    return True


def _hide_for_cell(fam: Family, status: dict, printed, public: set, f) -> bool:
    """A second cell in the same row, column or position of another batch, completing a rectangle when
    the row and the column already hold a hidden cell."""
    _, lvl, r, c = f
    row = [("cell", lvl, r, cc) for cc in fam.cols if cc != c]
    col = [("cell", lvl, rr, c) for rr in fam.rows if rr != r]
    levels = fam.batches + ["ALL"] if fam.batches != ["ALL"] else []
    pos = [("cell", l2, r, c) for l2 in levels if l2 != lvl]
    groups = []
    if printed(("row", lvl, r)) and all(printed(g) for g in row):
        groups.append(row)
    if printed(("col", lvl, c)) and all(printed(g) for g in col):
        groups.append(col)
    if pos and all(printed(g) for g in pos):
        groups.append(pos)
    hid_c = [g[3] for g in row if not printed(g)]
    hid_r = [g[2] for g in col if not printed(g)]
    groups.append([("cell", lvl, r2, c2) for r2 in hid_r for c2 in hid_c])
    groups.append(fam.partners(f))
    for grp in groups:
        if _hide(fam, status, [g for g in grp if _hideable(fam, status, public, g)]):
            return True
    return _hide(fam, status, [m for m in fam.margins_of(f) if _hideable(fam, status, public, m)])


def _hide_for_margin(fam: Family, status: dict, public: set, f) -> bool:
    """A primary margin recovered from the other margins: hide a sibling margin."""
    return _hide(fam, status, [m for m in fam.sibling_margins(f) if _hideable(fam, status, public, m)])


def _hide_for_zero(fam: Family, status: dict, public: set, m) -> bool:
    if _hide(fam, status, [c for c in fam.cells_of(m) if _hideable(fam, status, public, c) and fam.value[c] > 0]):
        return True
    return _hide(fam, status, [m] if _hideable(fam, status, public, m) else [])


def _hide_any(fam: Family, status: dict, public: set) -> bool:
    """Last resort, always progress: the smallest printed number of the family that may be hidden."""
    return _hide(fam, status, [g for g in fam.funcs if _hideable(fam, status, public, g)])


def suppress(families: list) -> dict:
    """Run every family until the shared functionals agree; returns {family name: status}."""
    public: set = set()
    dropped: set = set()
    for _ in range(50):
        result, new_public, new_dropped = {}, set(), set()
        for fam in families:
            st = _suppress_family(fam, public, dropped)
            result[fam.name] = st
            printed = [f for f in fam.funcs if st[f] == "pub" or fam.shared.get(f) in public]
            basis = _basis([fam.vec[f] for f in printed], None)
            for f, g in fam.shared.items():
                if st[f] == "drop":
                    new_dropped.add(g)
                elif _in_span(basis, fam.vec[f], None):
                    new_public.add(g)
        if new_public <= public and new_dropped <= dropped:
            return result
        public |= new_public
        dropped |= new_dropped
    raise SuppressionImpossible("shared")


def render(fam: Family, status: dict, lvl: str, row_names: dict, col_names: dict) -> str:
    def show(f):
        if fam.value[f] < SMALL:
            return "<3"
        if status[f] in ("comp", "drop"):
            return "—"
        return str(fam.value[f])
    head = "| | " + " | ".join(col_names[c] for c in fam.cols) + " | total |\n"
    head += "|---" * (len(fam.cols) + 2) + "|\n"
    body = ""
    for r in fam.rows:
        body += f"| {row_names[r]} | " + " | ".join(show(("cell", lvl, r, c)) for c in fam.cols)
        body += f" | {show(('row', lvl, r))} |\n"
    body += "| total | " + " | ".join(show(("col", lvl, c)) for c in fam.cols) + f" | {show(('tot', lvl))} |\n"
    return head + body


# ── report (after close only) ────────────────────────────────────────────────────────────

LAB = ["yes", "no", "unsure"]
PT = {"yes": "yes", "no": "no", "unsure": "unsure", "partly": "partly", "not_applicable": "not applicable",
      "existed": "existed", "absent": "absent", "not_verifiable": "not verifiable"}
F1_COLS = [(td, e) for td in ("true", "false") for e in ("verified", "other_digest", "absent", "unknown")]


def build_families(s: dict) -> list:
    weeks = sorted(s["batches"])
    rows = []
    for wk in weeks:
        for key, n in s["batches"][wk]["cells"].items():
            c = parse_cell_key(key)
            if c["n1"] in LAB:
                rows.append((wk, c, n))

    def counts(rowf, colf, keep=lambda c: True, per_batch=False):
        out: dict = {}
        for wk, c, n in rows:
            if keep(c):
                k = (wk if per_batch else "ALL", rowf(c), colf(c))
                out[k] = out.get(k, 0) + n
        return out

    n1_shared = {("row", "ALL", r): ("n1", r) for r in LAB}
    n1_shared[("tot", "ALL")] = ("n1", "total")
    fams = [
        Family("f1", LAB, F1_COLS, weeks, counts(lambda c: c["n1"], lambda c: (c["timely_delivered"],
                                                                                c["exposure_at_index"]),
                                                per_batch=True), dict(n1_shared)),
        Family("f2", ["yes", "no", "unsure"], ["yes", "no", "unsure"], ["ALL"],
               counts(lambda c: c["n3"], lambda c: c["n2b"], keep=lambda c: c["n1"] == "yes"),
               {("tot", "ALL"): ("n1", "yes")}),
        Family("f3", LAB, ["existed", "absent", "not_verifiable"], ["ALL"],
               counts(lambda c: c["n1"], lambda c: c["n2"]), dict(n1_shared)),
        Family("f4", LAB, ["yes", "no"], ["ALL"], counts(lambda c: c["n1"], lambda c: c["x"]), dict(n1_shared)),
        Family("f5", LAB, ["yes", "partly", "no", "not_applicable"], ["ALL"],
               counts(lambda c: c["n1"], lambda c: c["q"]), dict(n1_shared)),
    ]
    return fams


def report_text(s: dict) -> str:
    fams = build_families(s)
    try:
        status = suppress(fams)
    except SuppressionImpossible:
        raise Refusal("suppression cannot protect the tables; nothing printed") from None
    f1 = fams[0]
    st1 = status["f1"]
    names = {r: PT.get(r, r) for r in LAB + ["not_verifiable", "existed", "absent", "partly", "not_applicable"]}
    f1_cols = {c: ("delivered before" if c[0] == "true" else "not delivered before") + " · " + c[1]
               for c in F1_COLS}
    out = ["# F0-b need census: aggregates only (PROTOCOL v2.2 §5)\n",
           "Cells below 3 print `<3`; `—` is a complementary suppression or a margin not printed.\n"]
    cov = {k: sum(b["coverage"][k] for b in s["batches"].values()) for k in COVERAGE_KEYS}
    snap = s["batches"][sorted(s["batches"])[-1]]["snapshot"] if s["batches"] else {k: 0 for k in SNAPSHOT_KEYS}
    tot_hidden = st1[("tot", "ALL")] in ("comp", "drop") or f1.value[("tot", "ALL")] < SMALL
    out.append("\n## Coverage\n\n| sampled | labelled | not_applicable_no_index | lost | abandoned after reveal | "
               "unlabelled at close | pilot excluded | in sample, no transcript |\n|---|---|---|---|---|---|---|---|\n")
    labelled = "—" if tot_hidden else str(cov["labelled"])
    sampled = "—" if tot_hidden else str(cov["queued"])
    out.append(f"| {sampled} | {labelled} | {cov['not_applicable_no_index']} | {cov['lost']} | "
               f"{cov['abandoned_after_reveal']} | {cov['unlabelled_at_close']} | {snap['pilot_excluded']} | "
               f"{snap['mcp_only_in_sample']} |\n")
    out.append("\n## N1 × timely delivered × exposure at the index decision, all batches\n\n")
    out.append(render(f1, st1, "ALL", names, f1_cols))
    if f1.batches != ["ALL"]:
        for wk in f1.batches:
            out.append(f"\n### batch {wk}\n\n" + render(f1, st1, wk, names, f1_cols))
    for fam, title in ((fams[1], "N3 (rows) × N2b (columns), within N1 = yes"),
                       (fams[2], "N1 × N2 (existence)"), (fams[3], "N1 × X (owner asked for memory)"),
                       (fams[4], "N1 × Q (delivered memory had what was needed)")):
        cols = {c: PT.get(c, c) for c in fam.cols}
        out.append(f"\n## {title}\n\n" + render(fam, status[fam.name], "ALL", names, cols))
    return "".join(out)


def cmd_report(data_dir: str) -> int:
    s = load_state(data_dir)
    if not s["closed"]:
        raise Refusal("report only after close (no aggregate while labelling)")
    sys.stdout.write(report_text(s))
    return 0


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("command", choices=["open", "reveal", "commit", "close", "backup", "report"])
    ap.add_argument("--data-dir", required=True)
    ap.add_argument("--copy-to")
    args = ap.parse_args(argv)
    try:
        if args.command == "open":
            return cmd_open(args.data_dir, sys.stdin)
        if args.command == "reveal":
            return cmd_reveal(args.data_dir, sys.stdin)
        if args.command == "commit":
            return cmd_commit(args.data_dir, sys.stdin)
        if args.command == "close":
            return cmd_close(args.data_dir)
        if args.command == "backup":
            if not args.copy_to:
                raise Refusal("--copy-to required")
            return cmd_backup(args.data_dir, args.copy_to)
        return cmd_report(args.data_dir)
    except Refusal as exc:
        print(f"refused: {exc}", file=sys.stderr)
        return 3
    except Exception as exc:  # sanitized: class name only, never a message or a value
        print(f"error: {type(exc).__name__} at {args.command}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
