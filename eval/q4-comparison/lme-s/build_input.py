#!/usr/bin/env python3
"""Blind input builder of the LongMemEval_S study (PROTOCOL.md §2, gates G0 and G4).

Reads `longmemeval_s_cleaned.json` once and writes two separate files:

* the ARM INPUT (`arm-input.jsonl`): one record per question with an opaque store key, the
  question text, and its unique sessions, each with an opaque session key, its date and, per turn,
  only `role` and `content`. Nothing else from the file reaches it: no session id, no question id,
  no `has_answer`, no gold, no haystack position.
* the SCORER TABLE (`scorer-table.jsonl`): store key -> question id, type, base id, gold session
  keys, and session key -> `qid::sid`. Only the scorer reads it; it is never passed to a driver.

Keys (§2): questions in ascending `question_id` order (Python string order); ONE
`random.Random(42)` for the whole build; per question, first the store key, then one key per unique
session in haystack order (first occurrence wins), each `getrandbits(48)` as 12 hex digits, redrawn
on a collision with any key drawn so far; then `rng.shuffle` of the question's sessions (turn order
untouched). Serialisation: UTF-8 JSONL, `sort_keys=True`, compact separators.

The text renderers used by every arm live here too, so that all drivers see the same text:
`session_text()` (nox-mem, N-core, B-sess) and `m0_turn_content()` (M0).

Usage:
  build_input.py --data cache/raw/longmemeval_s_cleaned.json --out DIR [--check-manifest FILE]
Writes DIR/arm-input.jsonl, DIR/scorer-table.jsonl and DIR/input-manifest.json (sha256 of the
three: data file, arm input, scorer table). With --check-manifest it compares the fresh build with a
committed manifest and exits 1 on any difference (G0).
"""
from __future__ import annotations

import argparse
import hashlib
import json
import random
import sys
from pathlib import Path
from typing import Any, Iterable

DATA_SHA256 = "d6f21ea9d60a0d56f34a05b609c79c88a451d2ae03597821ea3d5a9678c3a442"
SEED = 42
ABS_SUFFIX = "_abs"

# Fields of the arm input, by level. G4 checks that nothing else is present.
ARM_QUESTION_FIELDS = frozenset({"store_key", "query", "sessions"})
ARM_SESSION_FIELDS = frozenset({"key", "date", "turns"})
ARM_TURN_FIELDS = frozenset({"role", "content"})


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for block in iter(lambda: f.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest()


def dumps(obj: Any) -> str:
    return json.dumps(obj, sort_keys=True, ensure_ascii=False, separators=(",", ":"))


def _draw_key(rng: random.Random, used: set[str]) -> str:
    while True:
        k = f"{rng.getrandbits(48):012x}"
        if k not in used:
            used.add(k)
            return k


def _keep_turn(t: dict) -> bool:
    role, content = t.get("role"), t.get("content")
    return isinstance(role, str) and role != "system" and isinstance(content, str) and content.strip() != ""


def build(questions: list[dict]) -> tuple[list[dict], list[dict]]:
    """Return (arm_records, scorer_records), both in ascending question_id order."""
    rng = random.Random(SEED)
    used: set[str] = set()
    arm, table = [], []
    for q in sorted(questions, key=lambda x: x["question_id"]):
        qid = q["question_id"]
        store_key = _draw_key(rng, used)
        sids, dates, sessions = q["haystack_session_ids"], q["haystack_dates"], q["haystack_sessions"]
        if not (len(sids) == len(dates) == len(sessions)):
            raise ValueError(f"{qid}: haystack lists of different lengths")
        seen: set[str] = set()
        rows = []  # (key, sid, date, turns)
        for sid, date, sess in zip(sids, dates, sessions):
            if sid in seen:
                continue
            seen.add(sid)
            turns = [{"role": t["role"], "content": t["content"]} for t in sess if _keep_turn(t)]
            rows.append((_draw_key(rng, used), sid, date, turns))
        rng.shuffle(rows)
        gold_sids = set(q["answer_session_ids"])
        missing = gold_sids - seen
        if missing:
            raise ValueError(f"{qid}: gold sessions not in haystack: {sorted(missing)}")
        arm.append({
            "store_key": store_key,
            "query": q["question"],
            "sessions": [{"key": k, "date": d, "turns": t} for k, _, d, t in rows],
        })
        table.append({
            "store_key": store_key,
            "question_id": qid,
            "question_type": q["question_type"],
            "base_id": qid[: -len(ABS_SUFFIX)] if qid.endswith(ABS_SUFFIX) else qid,
            "gold_keys": sorted(k for k, sid, _, _ in rows if sid in gold_sids),
            "sessions": {k: f"{qid}::{sid}" for k, sid, _, _ in rows},
        })
    return arm, table


# --- text renderers shared by the drivers (§2) ---------------------------------------------------

def _one_line(s: str) -> str:
    return s.replace("\r", " ").replace("\n", " ")


def session_text(session: dict) -> str:
    """Session text for nox-mem, N-core and B-sess: the date line, then `role: content` per turn."""
    lines = [f"[date={session['date']}]"]
    lines += [f"{t['role']}: {_one_line(t['content'])}" for t in session["turns"]]
    return "\n".join(lines)


def m0_turn_content(session: dict, turn: dict) -> str:
    """Content of one M0 message: the same date line, a space, then the turn content as is."""
    return f"[date={session['date']}] {turn['content']}"


# --- G4 helpers ----------------------------------------------------------------------------------

def check_arm_schema(arm: Iterable[dict]) -> list[str]:
    """Allow-list check of the arm input: every level carries only its permitted fields."""
    errors = []
    for i, q in enumerate(arm):
        if set(q) != ARM_QUESTION_FIELDS:
            errors.append(f"question {i}: fields {sorted(set(q) ^ ARM_QUESTION_FIELDS)}")
        for j, s in enumerate(q.get("sessions", [])):
            if set(s) != ARM_SESSION_FIELDS:
                errors.append(f"question {i} session {j}: fields {sorted(set(s) ^ ARM_SESSION_FIELDS)}")
            for k, t in enumerate(s.get("turns", [])):
                if set(t) != ARM_TURN_FIELDS:
                    errors.append(f"question {i} session {j} turn {k}: fields {sorted(set(t) ^ ARM_TURN_FIELDS)}")
    return errors


def forbidden_ids(questions: Iterable[dict]) -> set[str]:
    """Every session id and question id of the file: none may appear outside the allowed text."""
    out: set[str] = set()
    for q in questions:
        out.add(q["question_id"])
        out.update(q["haystack_session_ids"])
        out.update(q["answer_session_ids"])
    return out


_LENGTHS: dict[int, tuple[frozenset, list[int]]] = {}


def _contains_id(s: str, forbidden: set[str]) -> bool:
    """True if `s` equals a forbidden id or contains one of 8+ characters as a substring.

    One set lookup per (position, id length): linear in len(s) times the number of distinct id
    lengths, instead of one `in` per id.
    """
    if s in forbidden:
        return True
    cached = _LENGTHS.get(id(forbidden))
    if cached is None or cached[0] is not forbidden:
        cached = (forbidden, sorted({len(f) for f in forbidden if len(f) >= 8}))
        _LENGTHS[id(forbidden)] = cached
    for n in cached[1]:
        if n > len(s):
            break
        for i in range(len(s) - n + 1):
            if s[i:i + n] in forbidden:
                return True
    return False


def find_leaks(obj: Any, forbidden: set[str], text_fields: frozenset[str] = frozenset()) -> list[str]:
    """Walk a payload/metadata object and report any forbidden id or `has_answer`.

    Values under a key in `text_fields` are the benchmark text itself and are checked against the
    manifest elsewhere (G3/G4), not here: legitimate content may contain strings like `answer_start`.
    Every other key and string value is checked for an exact forbidden id, a substring that is a
    forbidden id, or the key `has_answer`.
    """
    leaks: list[str] = []

    def walk(o: Any, path: str) -> None:
        if isinstance(o, dict):
            for k, v in o.items():
                p = f"{path}.{k}" if path else str(k)
                if k == "has_answer" or k in forbidden:
                    leaks.append(f"{p}: forbidden key")
                if k in text_fields:
                    continue
                walk(v, p)
        elif isinstance(o, (list, tuple)):
            for i, v in enumerate(o):
                walk(v, f"{path}[{i}]")
        elif isinstance(o, str):
            if "has_answer" in o or _contains_id(o, forbidden):
                leaks.append(f"{path}: forbidden value {o[:60]!r}")

    walk(obj, "")
    return leaks


# --- main ------------------------------------------------------------------------------------------

def write_jsonl(path: Path, records: list[dict]) -> str:
    with open(path, "w", encoding="utf-8") as f:
        for r in records:
            f.write(dumps(r) + "\n")
    return sha256_file(path)


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--data", required=True, type=Path)
    ap.add_argument("--out", required=True, type=Path)
    ap.add_argument("--check-manifest", type=Path)
    a = ap.parse_args(argv)

    data_sha = sha256_file(a.data)
    if data_sha != DATA_SHA256:
        print(f"G0 FAIL: {a.data} sha256 {data_sha} != {DATA_SHA256}", file=sys.stderr)
        return 1
    questions = json.loads(a.data.read_text(encoding="utf-8"))
    arm, table = build(questions)

    errors = check_arm_schema(arm)
    forb = forbidden_ids(questions)
    for q in arm:  # everything but the turn text and the query must be free of ids
        meta = {"store_key": q["store_key"],
                "sessions": [{"key": s["key"], "date": s["date"],
                              "roles": [t["role"] for t in s["turns"]]} for s in q["sessions"]]}
        errors += find_leaks(meta, forb)
    if errors:
        print("G4 FAIL:\n  " + "\n  ".join(errors[:20]), file=sys.stderr)
        return 1

    a.out.mkdir(parents=True, exist_ok=True)
    manifest = {
        "data_sha256": data_sha,
        "arm_input_sha256": write_jsonl(a.out / "arm-input.jsonl", arm),
        "scorer_table_sha256": write_jsonl(a.out / "scorer-table.jsonl", table),
        "questions": len(arm),
        "sessions": sum(len(q["sessions"]) for q in arm),
        "turns": sum(len(s["turns"]) for q in arm for s in q["sessions"]),
        "seed": SEED,
    }
    (a.out / "input-manifest.json").write_text(json.dumps(manifest, indent=2, sort_keys=True) + "\n")
    print(json.dumps(manifest, indent=2, sort_keys=True))

    if a.check_manifest:
        committed = json.loads(a.check_manifest.read_text())
        diff = {k: (committed.get(k), v) for k, v in manifest.items() if committed.get(k) != v}
        if diff:
            print(f"G0 FAIL: fresh build differs from {a.check_manifest}: {diff}", file=sys.stderr)
            return 1
        print("G0 OK: fresh build matches the committed manifest", file=sys.stderr)
    return 0


if __name__ == "__main__":
    sys.exit(main())
