#!/usr/bin/env python3
"""N-core driver of the LongMemEval_S study (PROTOCOL.md §3, gates G1, G3, G4, G5, G6, G8).

N-core is the harness adapter `eval/q4-comparison/adapters/nox_mem.py` in `hybrid` mode, the code
behind the published nox-mem numbers, run here one database per question.

  ingest --arm-input arm-input.jsonl --store-key K --store DIR
      Ingests the question's sessions through the adapter's own `setup()` / `_ingest_corpus_hybrid`
      (dimension probe, per-chunk embedding of `chunk.text[:2000]`, insert, vec0), with the adapter's
      LongMemEval loader replaced by the arm input: one chunk per session, id = session key, text =
      `session_text`. The `oracle` loader is never read. Checks G1, G3 and G4 on the store, closes
      the adapter's connection, checkpoints the WAL, copies the database with the SQLite backup API
      to DIR/snapshot.db, writes DIR/ingest-report.json and DIR/question.json.
      Exit 0 = pass; 3 = G3 shortfall (rebuild once); 2 = integrity violation.
  search --store DIR --attempt ATT
      Copies the snapshot into ATT, opens it as the adapter's connection without calling `setup()`
      (which would resume ingestion), checks its identity against the ingest (G6), runs ONE
      `search(question, k=n_sessions)` with `NOX_TOP_K_EXPAND=n_sessions`, the FTS and dense legs
      instrumented where their SQL and the query embedding run (G8 C). Each unit's session is read
      from the row in the attempt's store (G5).
      Exit 0 = valid; 4 = technical failure (retry); 2 = integrity violation.

G9: every provider call (`embed_content` of the SDK) first reserves an upper bound in the ledger
named by LME_LEDGER (ledger.py); a refusal ends the process with exit 2.

Declared, as built: the adapter clamps `NOX_TOP_K_EXPAND` to [10, 500]; it embeds the first 2,000
characters of a session; a failed document embedding skips that session (caught by G3 here); the FTS
and dense legs each swallow their errors (caught by the instrumentation here).
"""
from __future__ import annotations

import argparse
import hashlib
import importlib.metadata as md
import json
import math
import os
import platform
import shutil
import sqlite3
import struct
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
Q4 = HERE.parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(Q4))

import ledger as L  # noqa: E402
from build_input import session_text  # noqa: E402

EXIT_OK, EXIT_INTEGRITY, EXIT_G3, EXIT_TECHNICAL = 0, 2, 3, 4
DIM = 3072
ALLOWED_ENV = {"NOX_DB_PATH", "OPENCLAW_WORKSPACE", "NOX_TOP_K_EXPAND", "NOX_EVAL_MODE", "NOX_HYBRID_DB_PATH"}
REQUIRED_UNSET = {"NOX_QUERY_EXPANSION", "NOX_HYBRID_FTS_QUERY", "NOX_FTS_OR_FALLBACK",
                  "NOX_EMBEDDING_PROVIDER", "NOX_EMBED_PROVIDER"}
CHUNK_COLUMNS = ["id", "dataset", "conv_id", "day", "text"]
DB_NAME = "ncore.db"


class Integrity(Exception):
    pass


def sha256_bytes(b: bytes) -> str:
    return hashlib.sha256(b).hexdigest()


def sha256_file(p: Path) -> str:
    return sha256_bytes(p.read_bytes())


def environment_check() -> dict:
    """Any NOX_* outside the allow-list aborts (the adapter reads several: rewrite, KG, RRF k,
    ingest limit, generic task type, eval DB path); the required-unset ones are named apart."""
    bad = sorted(k for k in os.environ if k.startswith("NOX_") and k not in ALLOWED_ENV)
    unset = [k for k in bad if k in REQUIRED_UNSET]
    if unset:
        raise Integrity(f"required unset but set: {unset}")
    if bad:
        raise Integrity(f"NOX_* variables outside the allow-list: {bad}")
    return {k: os.environ[k] for k in sorted(ALLOWED_ENV) if k in os.environ}


def adapter():
    from adapters import nox_mem as A
    return A


def effective_config(A) -> dict:
    con = sqlite3.connect(":memory:")
    A._load_sqlite_vec_ext(con)
    vec_version = con.execute("SELECT vec_version()").fetchone()[0]
    con.close()
    dists = sorted(f"{d.metadata['Name']}=={d.version}" for d in md.distributions())
    return {
        "adapter_sha256": sha256_file(Path(A.__file__)),
        "corpus_loader_sha256": sha256_file(Q4 / "lib" / "corpus_loader.py"),
        "driver_sha256": sha256_file(Path(__file__)),
        "embed_model": A._GEMINI_EMBED_MODEL,
        "rrf_k": A._rrf_k(),
        "query_rewrite": A._query_rewrite_enabled(),
        "kg_retrieval": A._kg_retrieval_enabled(),
        "generic_tasktype": A._generic_tasktype(),
        "mode": A._get_mode(),
        "python": platform.python_version(),
        "sqlite": sqlite3.sqlite_version,
        "sqlite_vec": vec_version,
        "google_generativeai": md.version("google-generativeai"),
        "pip_freeze_sha256": sha256_bytes("\n".join(dists).encode()),
        "pip_freeze": dists,
        "env": {k: os.environ[k] for k in sorted(ALLOWED_ENV) if k in os.environ},
    }


def g1_errors(cfg: dict) -> list[str]:
    errs = []
    if cfg["mode"] != "hybrid":
        errs.append(f"adapter mode {cfg['mode']}, expected hybrid")
    if cfg["query_rewrite"] or cfg["kg_retrieval"] or cfg["generic_tasktype"]:
        errs.append("query rewrite, KG retrieval or generic task type is on")
    if cfg["rrf_k"] != 60:
        errs.append(f"RRF k {cfg['rrf_k']}, expected 60")
    if cfg["embed_model"] != "models/gemini-embedding-001":
        errs.append(f"embed model {cfg['embed_model']}")
    return errs


class Embeds:
    """Wraps the adapter's two embedding entry points: every provider call is recorded (characters
    sent, error, dimension), and the query vector is kept (G6)."""

    def __init__(self, A):
        self.calls: list[dict] = []
        self.query_vector = None
        doc, query = A._embed_text, A._embed_query
        # G9: the reservation sits on the SDK's `embed_content`, the provider call every adapter path
        # reaches (the adapter's own helpers resolve `genai.embed_content` at call time).
        import google.generativeai as G
        ledger, orig_call = L.from_env(), G.embed_content

        def reserving_embed_content(*a, **kw):
            content = kw.get("content", a[1] if len(a) > 1 else "")
            L.guard_embed(ledger, len(content) if isinstance(content, str) else len(json.dumps(content)), "embed_content")
            return orig_call(*a, **kw)

        G.embed_content = reserving_embed_content

        def wrap(fn, kind):
            def inner(genai, text):
                rec = {"kind": kind, "chars": len(text), "t": round(time.time(), 3)}
                self.calls.append(rec)
                try:
                    v = fn(genai, text)
                except Exception as e:
                    rec["error"] = f"{type(e).__name__}: {e}"[:300]
                    raise
                rec["dim"] = len(v)
                if kind == "query":
                    self.query_vector = list(v)
                return v
            return inner

        A._embed_text = wrap(doc, "document")
        A._embed_query = wrap(query, "query")


class LegConn:
    """Delegating connection: records each execution of the FTS leg's and dense leg's SQL (rows or
    error), which the adapter would otherwise swallow."""

    def __init__(self, con: sqlite3.Connection):
        self._con = con
        self.legs: dict[str, list[dict]] = {"fts": [], "dense": []}

    def __getattr__(self, name):
        return getattr(self._con, name)

    def execute(self, sql, params=()):
        leg = "fts" if "eval_chunks_fts MATCH" in sql else "dense" if "embedding MATCH" in sql else None
        if leg is None:
            return self._con.execute(sql, params)
        rec = {"k_fetch": params[-1] if params else None}
        self.legs[leg].append(rec)
        try:
            rows = self._con.execute(sql, params).fetchall()
        except Exception as e:
            rec["error"] = f"{type(e).__name__}: {e}"[:300]
            raise
        rec["rows"] = len(rows)
        if leg == "fts":
            rec["match"] = params[0]
        return _Rows(rows)


class _Rows:
    def __init__(self, rows):
        self._rows = rows

    def fetchall(self):
        return self._rows


def open_store(path: Path, A) -> sqlite3.Connection:
    con = sqlite3.connect(str(path))
    A._load_sqlite_vec_ext(con)
    return con


def identity(con: sqlite3.Connection) -> dict:
    """Logical identity: chunk rows, the id -> rowid map, meta, every vector's bytes, the FTS5 shadow
    tables and its integrity-check (G6)."""
    h = {}
    h["chunks"] = sha256_bytes(json.dumps(
        con.execute(f"SELECT rowid, {', '.join(CHUNK_COLUMNS)} FROM eval_chunks ORDER BY rowid").fetchall(),
        ensure_ascii=False).encode())
    h["rowids"] = sha256_bytes(json.dumps(
        con.execute("SELECT chunk_id, rowid FROM eval_chunk_rowids ORDER BY chunk_id").fetchall()).encode())
    h["meta"] = sha256_bytes(json.dumps(
        con.execute("SELECT key, value FROM eval_meta ORDER BY key").fetchall()).encode())
    vh = hashlib.sha256()
    nvec = 0
    for rowid, blob in con.execute("SELECT rowid, embedding FROM eval_vecs ORDER BY rowid"):
        vh.update(struct.pack("<q", rowid) + bytes(blob))
        nvec += 1
    h["vectors"] = vh.hexdigest()
    for t in ("data", "idx", "docsize", "config"):
        h[f"fts_{t}"] = sha256_bytes(json.dumps(
            [[x.hex() if isinstance(x, bytes) else x for x in r]
             for r in con.execute(f"SELECT * FROM eval_chunks_fts_{t} ORDER BY 1")]).encode())
    try:
        con.execute("INSERT INTO eval_chunks_fts(eval_chunks_fts) VALUES('integrity-check')")
        h["fts_integrity"] = "ok"
    except sqlite3.DatabaseError as e:
        h["fts_integrity"] = f"failed: {e}"
    h["rows"] = con.execute("SELECT COUNT(*) FROM eval_chunks").fetchone()[0]
    h["vector_rows"] = nvec
    return h


def load_record(arm_input: Path, store_key: str) -> dict:
    with open(arm_input, encoding="utf-8") as f:
        for line in f:
            rec = json.loads(line)
            if rec["store_key"] == store_key:
                return rec
    raise Integrity(f"store key {store_key} not in {arm_input}")


# --- ingest ----------------------------------------------------------------------------------------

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

    db = store / DB_NAME
    os.environ["NOX_EVAL_MODE"] = "hybrid"
    os.environ["NOX_HYBRID_DB_PATH"] = str(db)
    env = environment_check()
    A = adapter()
    from lib import corpus_loader as CL

    loader_calls = []

    def arm_input_loader(split="oracle", **kw):
        loader_calls.append(split)
        for k in keys:
            yield CL.ChunkRecord(id=k, text=texts[k], dataset="longmemeval", conversation_id=rec["store_key"], day=0)

    def refuse_locomo(**kw):
        raise Integrity("the adapter asked for the LoCoMo corpus")

    CL.load_longmemeval_corpus = arm_input_loader
    CL.load_locomo_corpus = refuse_locomo
    emb = Embeds(A)
    cfg = effective_config(A)
    errors = [f"G1: {e}" for e in g1_errors(cfg)]
    t0 = time.time()
    A.setup(datasets=["longmemeval"])
    opened = Path(A._hybrid_con.execute("PRAGMA database_list").fetchone()[2]).resolve()
    if opened != db.resolve():
        errors.append(f"G1: adapter opened {opened}, not {db}")
    if loader_calls != ["oracle"]:
        errors.append(f"adapter called the loader {loader_calls}")
    A.teardown()

    con = open_store(db, A)
    g3: list[str] = []
    rows = con.execute(f"SELECT rowid, {', '.join(CHUNK_COLUMNS)} FROM eval_chunks ORDER BY rowid").fetchall()
    by_id = {r[1]: r for r in rows}
    missing = [k for k in keys if k not in by_id]
    if missing:
        g3.append(f"{len(missing)} session(s) without a row: {missing[:5]}")
    for rowid, cid, dataset, conv, day, text in rows:
        if cid not in texts:
            errors.append(f"G4: row {rowid} id {cid} is not a session of this question")
            continue
        if (dataset, conv, day) != ("longmemeval", rec["store_key"], 0):
            errors.append(f"G4: row {rowid} carries ({dataset}, {conv}, {day})")
        if text != texts[cid]:
            g3.append(f"{cid}: stored text differs from the arm input")
    rowmap = dict(con.execute("SELECT chunk_id, rowid FROM eval_chunk_rowids").fetchall())
    for cid, r in by_id.items():
        if rowmap.get(cid) != r[0]:
            g3.append(f"{cid}: id -> rowid map missing or wrong")
    if set(rowmap) - set(by_id):
        g3.append(f"rowid map holds ids without a row: {sorted(set(rowmap) - set(by_id))[:5]}")
    vecs = {rid: bytes(b) for rid, b in con.execute("SELECT rowid, embedding FROM eval_vecs")}
    for cid, r in by_id.items():
        b = vecs.get(r[0])
        if b is None or len(b) != 4 * DIM:
            g3.append(f"{cid}: vector missing or not {DIM}-d")
            continue
        if not all(math.isfinite(x) for x in struct.unpack(f"{DIM}f", b)):
            g3.append(f"{cid}: non-finite vector")
    if set(vecs) - {r[0] for r in rows}:
        g3.append("vectors without a row")
    meta = dict(con.execute("SELECT key, value FROM eval_meta").fetchall())
    if meta != {"embed_dim": str(DIM)}:
        errors.append(f"G4/G1: eval_meta is {meta}")
    tables = sorted(r[0] for r in con.execute("SELECT name FROM sqlite_master WHERE type='table'"))
    con.execute("PRAGMA wal_checkpoint(TRUNCATE)")
    snap = sqlite3.connect(str(store / "snapshot.db"))
    con.backup(snap)
    snap.execute("PRAGMA journal_mode=DELETE")  # the copy must not carry the WAL flag (no -wal beside it)
    snap.close()
    con.close()
    # Identity is read from a throwaway copy, so the snapshot itself is never opened for writing
    # (the FTS5 integrity-check is issued as an INSERT).
    probe = store / "identity-probe.db"
    shutil.copyfile(store / "snapshot.db", probe)
    sc = open_store(probe, A)
    ident = identity(sc)
    sc.close()
    probe.unlink()
    if ident["fts_integrity"] != "ok":
        errors.append(f"G6: FTS integrity-check {ident['fts_integrity']}")

    doc_calls = [c for c in emb.calls if c["kind"] == "document"]
    report = {"store_key": rec["store_key"], "config": cfg, "env": env, "sessions": len(keys), "rows": len(rows),
              "tables": tables, "identity": ident, "embed_calls": len(doc_calls),
              "embed_chars": sum(c["chars"] for c in doc_calls),
              "embed_dims": sorted({c.get("dim") for c in doc_calls if "dim" in c}),
              "embed_errors": [c for c in doc_calls if "error" in c][:20],
              "chars_cut": sum(max(0, len(t) - 2000) for t in texts.values()),
              "errors": errors, "g3": g3, "duration_s": round(time.time() - t0, 2)}
    (store / "ingest-report.json").write_text(json.dumps(report, indent=1, default=str) + "\n")
    if errors:
        print("; ".join(errors[:5]), file=sys.stderr)
        return EXIT_INTEGRITY
    if g3:
        print(f"G3 shortfall: {'; '.join(g3[:5])}", file=sys.stderr)
        return EXIT_G3
    print(json.dumps({"store_key": rec["store_key"], "rows": len(rows), "ok": True}))
    return EXIT_OK


# --- search ----------------------------------------------------------------------------------------

def leg_state(runs: list[dict]) -> str:
    if not runs:
        return "not_run"
    if any("error" in r for r in runs):
        return "error"
    return "ok" if any(r["rows"] > 0 for r in runs) else "zero_matches"


def is_technical(err: str | None, legs: dict[str, str]) -> bool:
    """A call error, or a required leg (both are) in *error* or never run (G8 C)."""
    return err is not None or any(v in ("error", "not_run") for v in legs.values())


def cmd_search(a) -> int:
    store, att = Path(a.store).resolve(), Path(a.attempt).resolve()
    if att.exists() and any(att.iterdir()):
        raise Integrity(f"attempt dir not empty: {att}")
    for suffix in ("-wal", "-shm", "-journal"):
        if (store / f"snapshot.db{suffix}").exists():
            raise Integrity(f"snapshot has a {suffix} file beside it")
    att.mkdir(parents=True, exist_ok=True)
    q = json.loads((store / "question.json").read_text())
    ing = json.loads((store / "ingest-report.json").read_text())
    keys, n = set(q["order"]), q["n_sessions"]
    db = att / DB_NAME
    shutil.copyfile(store / "snapshot.db", db)

    os.environ["NOX_EVAL_MODE"] = "hybrid"
    os.environ["NOX_HYBRID_DB_PATH"] = str(db)
    os.environ["NOX_TOP_K_EXPAND"] = str(n)
    env = environment_check()
    A = adapter()
    cfg = effective_config(A)
    g1 = g1_errors(cfg)
    if g1:
        raise Integrity(f"G1: {'; '.join(g1)}")
    k_fetch = A._top_k_expand()

    con = open_store(db, A)
    before = identity(con)
    con.close()
    if before != ing["identity"]:
        raise Integrity(f"G6: store identity at open differs from ingest: {before} vs {ing['identity']}")

    # The adapter's connection, opened as its own setup() would (A._open_db), without setup()'s ingest.
    raw = A._open_db(A._hybrid_db_file())
    opened = Path(raw.execute("PRAGMA database_list").fetchone()[2]).resolve()
    if opened != db.resolve():
        raise Integrity(f"adapter opened {opened}, not {db}")
    lc = LegConn(raw)
    A._hybrid_con, A._hybrid_db_path = lc, db
    emb = Embeds(A)
    fused: list[int] = []
    single = A._hybrid_single_pass

    def counted_pass(query, kf, genai):
        s = single(query, kf, genai)
        fused.append(len(s))
        return s

    A._hybrid_single_pass = counted_pass
    query = q["query"]
    wall = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
    err = None
    try:
        results = A.search(query, k=n)
    except Exception as e:
        err, results = f"{type(e).__name__}: {e}"[:300], None
    A.teardown()

    legs = {"fts": leg_state(lc.legs["fts"]), "dense": leg_state(lc.legs["dense"])}
    if any(c["kind"] == "query" and "error" in c for c in emb.calls):
        legs["dense"] = "error"
    if any(c["kind"] == "document" for c in emb.calls):
        raise Integrity("the search embedded a document")

    after_con = open_store(db, A)
    units, integrity = [], []
    if results is not None:
        if fused and len(results) != min(n, fused[0]):
            integrity.append(f"adapter returned {len(results)} of min({n}, {fused[0]}) fused candidates: an origin was dropped")
        seen = set()
        for i, r in enumerate(results):
            row = after_con.execute("SELECT rowid, id, conv_id FROM eval_chunks WHERE id = ?", (r["id"],)).fetchone()
            if row is None:
                integrity.append(f"unit {r['id']} has no row in the store")
                continue
            rowid, sk, conv = row
            if sk not in keys or conv != q["store_key"]:
                integrity.append(f"row {rowid} is not a session of this question")
            if rowid in seen:
                integrity.append(f"row {rowid} repeated")
            if not isinstance(r.get("score"), (int, float)) or not math.isfinite(r["score"]):
                integrity.append(f"row {rowid} non-finite score")
            seen.add(rowid)
            units.append({"rank": i + 1, "unit_id": str(rowid), "session_key": sk, "score": r["score"]})
    after = identity(after_con)
    after_con.close()
    if after != before:
        raise Integrity("G6: ranking state changed by the search")
    technical = is_technical(err, legs)
    out = {"arm": "N-core", "store_key": q["store_key"], "config": cfg, "env": env, "wall_clock": wall,
           "requested_depth": n, "k_fetch": k_fetch, "fused_candidates": fused, "returned": len(units),
           "state": "technical_failure" if technical else "valid", "search_error": err,
           "legs": legs, "leg_runs": lc.legs, "embed_calls": emb.calls, "query_vector": emb.query_vector,
           "identity": before, "units": [] if technical else units, "integrity": integrity}
    (att / "result.json").write_text(json.dumps(out, default=str) + "\n")
    if integrity:
        print(f"G5: {'; '.join(integrity[:3])}", file=sys.stderr)
        return EXIT_INTEGRITY
    print(json.dumps({"store_key": q["store_key"], "arm": "N-core", "state": out["state"], "returned": len(units),
                      "legs": legs}))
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
        environment_check()
        return cmd_ingest(a) if a.mode == "ingest" else cmd_search(a)
    except Integrity as e:
        print(f"[ncore_arm] integrity: {e}", file=sys.stderr)
        return EXIT_INTEGRITY


if __name__ == "__main__":
    sys.exit(main())
