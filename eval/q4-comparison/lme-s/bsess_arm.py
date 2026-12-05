#!/usr/bin/env python3
"""B-sess driver of the LongMemEval_S study (PROTOCOL.md §3, gates G3, G4, G5, G6, G8).

Plain lexical search over whole sessions: Python `sqlite3` FTS5, `tokenize='unicode61
remove_diacritics 2'`, one in-memory table per question, no model call.

  ingest --arm-input arm-input.jsonl --store-key K --store DIR
      Builds the table in memory (one row per session: key, `session_text`), checks G3 and G4, and
      copies it with the SQLite backup API to DIR/snapshot.db while its connection is open, before
      any search. Writes DIR/ingest-report.json and DIR/question.json.
      Exit 0 = pass; 3 = G3 shortfall (rebuild once); 2 = integrity violation.
  search --store DIR --attempt ATT
      Loads the snapshot into a fresh in-memory database, checks its identity against the ingest
      (G6), runs the one FTS query and ranks: matching sessions by `bm25()` ascending, ties by session
      key; then every non-matching session in ascending key order (score 0.0, `matched: false`). Each
      unit's session is read from its row (G5).
      Exit 0 = valid; 4 = technical failure (retry); 2 = integrity violation.

Query: the distinct lower-cased tokens of the question matched by `[^\\W_]{2,}` (Unicode), in order of
first occurrence, each double-quoted, joined by `OR`. A question with no such token runs no query and
every session follows in key order (recorded as `no_tokens`).
"""
from __future__ import annotations

import argparse
import hashlib
import json
import math
import platform
import re
import sqlite3
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from build_input import session_text  # noqa: E402

EXIT_OK, EXIT_INTEGRITY, EXIT_G3, EXIT_TECHNICAL = 0, 2, 3, 4
TOKEN = re.compile(r"[^\W_]{2,}")
SCHEMA = "CREATE VIRTUAL TABLE s USING fts5(key UNINDEXED, text, tokenize='unicode61 remove_diacritics 2')"


class Integrity(Exception):
    pass


def sha256_bytes(b: bytes) -> str:
    return hashlib.sha256(b).hexdigest()


def fts_query(question: str) -> str | None:
    seen: list[str] = []
    for t in TOKEN.findall(question):
        t = t.lower()
        if t not in seen:
            seen.append(t)
    return " OR ".join(f'"{t}"' for t in seen) if seen else None


def config() -> dict:
    return {"python": platform.python_version(), "sqlite": sqlite3.sqlite_version,
            "driver_sha256": sha256_bytes(Path(__file__).read_bytes()), "schema": SCHEMA}


def identity(con: sqlite3.Connection) -> dict:
    """Rows (rowid, key, text), the FTS5 shadow tables and its integrity-check (G6)."""
    h = {"rows_sha256": sha256_bytes(json.dumps(
        con.execute("SELECT rowid, key, text FROM s ORDER BY rowid").fetchall(), ensure_ascii=False).encode())}
    for t in ("data", "idx", "docsize", "config", "content"):
        h[f"fts_{t}"] = sha256_bytes(json.dumps(
            [[x.hex() if isinstance(x, bytes) else x for x in r]
             for r in con.execute(f"SELECT * FROM s_{t} ORDER BY 1")], ensure_ascii=False).encode())
    try:
        con.execute("INSERT INTO s(s) VALUES('integrity-check')")
        h["fts_integrity"] = "ok"
    except sqlite3.DatabaseError as e:
        h["fts_integrity"] = f"failed: {e}"
    h["rows"] = con.execute("SELECT COUNT(*) FROM s").fetchone()[0]
    return h


def load_record(arm_input: Path, store_key: str) -> dict:
    with open(arm_input, encoding="utf-8") as f:
        for line in f:
            rec = json.loads(line)
            if rec["store_key"] == store_key:
                return rec
    raise Integrity(f"store key {store_key} not in {arm_input}")


def cmd_ingest(a) -> int:
    store = Path(a.store).resolve()
    if store.exists() and any(store.iterdir()):
        raise Integrity(f"store dir not empty: {store}")
    store.mkdir(parents=True, exist_ok=True)
    rec = load_record(Path(a.arm_input), a.store_key)
    keys = [s["key"] for s in rec["sessions"]]
    texts = {s["key"]: session_text(s) for s in rec["sessions"]}
    (store / "question.json").write_text(json.dumps(
        {"store_key": rec["store_key"], "query": rec["query"], "n_sessions": len(keys), "order": keys},
        ensure_ascii=False, indent=1) + "\n")
    t0 = time.time()
    con = sqlite3.connect(":memory:")
    con.execute(SCHEMA)
    con.executemany("INSERT INTO s(key, text) VALUES (?, ?)", [(k, texts[k]) for k in keys])
    con.commit()
    errors, g3 = [], []
    rows = con.execute("SELECT rowid, key, text FROM s ORDER BY rowid").fetchall()
    got = {k: t for _, k, t in rows}
    if len(rows) != len(keys) or set(got) != set(keys):
        g3.append(f"store holds {len(rows)} rows for {len(keys)} sessions")
    for k in keys:
        if k in got and got[k] != texts[k]:
            g3.append(f"{k}: stored text differs from the arm input")
    if set(got) - set(keys):
        errors.append(f"G4: rows of sessions not of this question: {sorted(set(got) - set(keys))[:5]}")
    snap = sqlite3.connect(str(store / "snapshot.db"))
    con.backup(snap)
    snap.close()
    ident = identity(con)
    con.close()
    if ident["fts_integrity"] != "ok":
        errors.append(f"G6: FTS integrity-check {ident['fts_integrity']}")
    report = {"store_key": rec["store_key"], "config": config(), "sessions": len(keys), "rows": len(rows),
              "identity": ident, "errors": errors, "g3": g3, "duration_s": round(time.time() - t0, 3)}
    (store / "ingest-report.json").write_text(json.dumps(report, indent=1) + "\n")
    if errors:
        print("; ".join(errors[:5]), file=sys.stderr)
        return EXIT_INTEGRITY
    if g3:
        print(f"G3 shortfall: {'; '.join(g3[:5])}", file=sys.stderr)
        return EXIT_G3
    print(json.dumps({"store_key": rec["store_key"], "rows": len(rows), "ok": True}))
    return EXIT_OK


def cmd_search(a) -> int:
    store, att = Path(a.store).resolve(), Path(a.attempt).resolve()
    if att.exists() and any(att.iterdir()):
        raise Integrity(f"attempt dir not empty: {att}")
    att.mkdir(parents=True, exist_ok=True)
    q = json.loads((store / "question.json").read_text())
    ing = json.loads((store / "ingest-report.json").read_text())
    keys = set(q["order"])
    con = sqlite3.connect(":memory:")
    src = sqlite3.connect(f"file:{store / 'snapshot.db'}?mode=ro&immutable=1", uri=True)
    src.backup(con)
    src.close()
    before = identity(con)
    con.rollback()
    if before != ing["identity"]:
        raise Integrity(f"G6: store identity at open differs from ingest: {before} vs {ing['identity']}")

    query = q["query"]
    match = fts_query(query)
    wall = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
    leg: dict = {"match": match}
    hits: list[tuple] = []
    if match is None:
        leg["no_tokens"] = True
        leg["rows"] = 0
    else:
        try:
            hits = con.execute("SELECT rowid, key, bm25(s) AS b FROM s WHERE s MATCH ? ORDER BY b ASC, key ASC",
                               (match,)).fetchall()
            leg["rows"] = len(hits)
        except sqlite3.Error as e:
            leg["error"] = f"{type(e).__name__}: {e}"[:300]
    state = "error" if "error" in leg else ("ok" if leg["rows"] > 0 else "zero_matches")

    units, integrity = [], []
    if state != "error":
        matched = {r[0] for r in hits}
        rest = con.execute("SELECT rowid, key FROM s ORDER BY key ASC").fetchall()
        ranked = [(rid, k, b, True) for rid, k, b in hits] + [(rid, k, 0.0, False) for rid, k in rest if rid not in matched]
        seen = set()
        for i, (rid, k, b, m) in enumerate(ranked):
            if k not in keys:
                integrity.append(f"row {rid} is not a session of this question")
            if rid in seen:
                integrity.append(f"row {rid} repeated")
            if not math.isfinite(b):
                integrity.append(f"row {rid} non-finite score")
            seen.add(rid)
            units.append({"rank": i + 1, "unit_id": str(rid), "session_key": k, "score": b, "matched": m})
        if len(units) != len(keys):
            integrity.append(f"{len(units)} units for {len(keys)} sessions")
    after = identity(con)
    con.close()
    if after != before:
        raise Integrity("G6: ranking state changed by the search")
    technical = state == "error"
    out = {"arm": "B-sess", "store_key": q["store_key"], "config": config(), "wall_clock": wall,
           "requested_depth": len(keys), "returned": len(units), "state": "technical_failure" if technical else "valid",
           "legs": {"fts": state}, "leg_runs": {"fts": [leg]}, "query_vector": "not_applicable",
           "identity": before, "units": [] if technical else units, "integrity": integrity}
    (att / "result.json").write_text(json.dumps(out, ensure_ascii=False) + "\n")
    if integrity:
        print(f"G5: {'; '.join(integrity[:3])}", file=sys.stderr)
        return EXIT_INTEGRITY
    print(json.dumps({"store_key": q["store_key"], "arm": "B-sess", "state": out["state"], "returned": len(units),
                      "legs": out["legs"]}))
    return EXIT_TECHNICAL if technical else EXIT_OK


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    sub = ap.add_subparsers(dest="mode", required=True)
    i = sub.add_parser("ingest")
    i.add_argument("--arm-input", required=True)
    i.add_argument("--store-key", required=True)
    i.add_argument("--store", required=True)
    s = sub.add_parser("search")
    s.add_argument("--store", required=True)
    s.add_argument("--attempt", required=True)
    a = ap.parse_args(argv)
    try:
        return cmd_ingest(a) if a.mode == "ingest" else cmd_search(a)
    except Integrity as e:
        print(f"[bsess_arm] integrity: {e}", file=sys.stderr)
        return EXIT_INTEGRITY


if __name__ == "__main__":
    sys.exit(main())
