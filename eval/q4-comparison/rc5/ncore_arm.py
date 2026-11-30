#!/usr/bin/env python3
"""N-core arm of protocol v2: the harness `hybrid` adapter (the code behind the published nox-mem
numbers) on a COPY of the rc4 store, in two scopes.

  python rc5/ncore_arm.py --db <copy of cache/rc4-nox-hybrid.db> --queries FILE --out FILE \
      --scope union|conversation [--limit N] [--check-metric 5]

union        adapters.nox_mem.search() unchanged (rc4 configuration: NOX_EVAL_MODE=hybrid, no query
             rewrite, no KG). Gate: reproduces the rc4 output.
conversation LoCoMo queries only. Both legs restricted to the query's conversation before ranking:
             FTS5 with `c.conv_id = ?`; the dense leg by exhaustive distance over that conversation's
             vectors, with the metric vec0 uses for its KNN (L2), so the restricted list is the exact
             KNN within the conversation. RRF and everything after it are the adapter's own code.

The adapter's setup() is never called (it would resume ingestion); the connection is opened here on
the copy, which must not be the file listed in MANIFESTO-LASTRO.json.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import struct
import subprocess
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
Q4 = HERE.parent
ROOT = Q4.parents[1]
sys.path.insert(0, str(Q4))
os.environ["NOX_EVAL_MODE"] = "hybrid"
for v in ("NOX_QUERY_REWRITE", "NOX_RETRIEVAL_KG", "NOX_TOP_K_EXPAND", "NOX_RRF_K"):
    os.environ.pop(v, None)

from adapters import nox_mem as A  # noqa: E402

_conv: str | None = None


def scoped_single_pass(query: str, k_fetch: int, genai) -> dict[str, float]:
    con = A._hybrid_con
    fts_rows = []
    try:
        fts_rows = con.execute(
            """SELECT c.id, bm25(eval_chunks_fts) AS score FROM eval_chunks c
               JOIN eval_chunks_fts f ON f.rowid = c.rowid
               WHERE eval_chunks_fts MATCH ? AND c.conv_id = ? ORDER BY score LIMIT ?""",
            (A._fts5_escape(query), _conv, k_fetch)).fetchall()
    except Exception:
        pass
    q_vec = A._embed_query(genai, query)
    q_bytes = struct.pack(f"{len(q_vec)}f", *q_vec)
    dense_rows = con.execute(
        """SELECT r.chunk_id, vec_distance_l2(v.embedding, ?) AS d FROM eval_vecs v
           JOIN eval_chunk_rowids r ON r.rowid = v.rowid JOIN eval_chunks c ON c.id = r.chunk_id
           WHERE c.conv_id = ? ORDER BY d LIMIT ?""", (q_bytes, _conv, k_fetch)).fetchall()
    scores: dict[str, float] = {}
    for rank, (cid, _) in enumerate(fts_rows, 1):
        scores[cid] = scores.get(cid, 0.0) + A._rrf_score(rank)
    for rank, (cid, _) in enumerate(dense_rows, 1):
        scores[cid] = scores.get(cid, 0.0) + A._rrf_score(rank)
    return scores


def check_metric(n: int, queries: list[dict], genai) -> dict:
    """Exhaustive L2 over all vectors must give the same top 30 as vec0's KNN (proves the metric)."""
    con, same = A._hybrid_con, 0
    for q in queries[:n]:
        b = struct.pack("3072f", *A._embed_query(genai, q["question"]))
        knn = [r[0] for r in con.execute("SELECT rowid FROM eval_vecs WHERE embedding MATCH ? AND k = 30 ORDER BY distance", (b,))]
        ex = [r[0] for r in con.execute("SELECT rowid FROM eval_vecs ORDER BY vec_distance_l2(embedding, ?) LIMIT 30", (b,))]
        same += knn == ex
    return {"queries": n, "identical_top30": same}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--db", required=True)
    ap.add_argument("--queries", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--scope", choices=["union", "conversation"], required=True)
    ap.add_argument("--limit", type=int, default=0)
    ap.add_argument("--check-metric", type=int, default=0)
    a = ap.parse_args()
    global _conv
    db = Path(a.db).resolve()
    if db == (Q4 / "cache" / "rc4-nox-hybrid.db").resolve():
        sys.exit("refusing to open the rc4 store itself: pass a copy")
    A._hybrid_db_path = db
    A._hybrid_con = A._open_db(db)
    A._load_sqlite_vec_ext(A._hybrid_con)
    genai = A._get_genai()
    qs = [json.loads(l) for l in open(a.queries) if l.strip()]
    if a.scope == "conversation":
        qs = [q for q in qs if q["dataset"] == "locomo"]
        A._hybrid_single_pass = scoped_single_pass
    if a.limit:
        qs = qs[: a.limit]
    metric = check_metric(a.check_metric, qs, genai) if a.check_metric else None
    out = []
    for q in qs:
        _conv = q["question_id"].split("::")[0] if a.scope == "conversation" else None
        t = time.time()
        rec = {"dataset": q["dataset"], "category": q.get("category_name"), "question_id": q["question_id"],
               "query": q["question"], "gold_chunk_ids": q["gold_chunk_ids"], "k": 10, "error": None}
        try:
            res = A.search(q["question"], 10)
            if a.scope == "conversation":
                bad = [r["id"] for r in res if not r["id"].startswith(_conv + "::")]
                if bad:
                    raise RuntimeError(f"result outside the conversation: {bad[:3]}")
            rec["results"] = [{"id": r["id"], "score": r["score"]} for r in res]
        except Exception as e:
            rec["results"], rec["error"] = [], f"{type(e).__name__}: {e}"[:300]
        rec["latency_ms"] = round((time.time() - t) * 1000, 1)
        out.append(rec)
    sha = subprocess.run(["git", "-C", str(ROOT), "rev-parse", "HEAD"], capture_output=True, text=True).stdout.strip()
    dirty = subprocess.run(["git", "-C", str(ROOT), "status", "--porcelain", "--", "eval/q4-comparison/rc5",
                            "eval/q4-comparison/adapters/nox_mem.py"], capture_output=True, text=True).stdout.strip()
    meta = {"system": "nox-mem", "arm": "N-core" if a.scope == "union" else "N-core-s", "scope": a.scope,
            "commit": sha + ("+dirty" if dirty else ""), "db": str(db),
            "db_sha256": hashlib.sha256(db.read_bytes()).hexdigest(), "n_queries": len(out),
            "n_errors": sum(1 for r in out if r["error"]), "metric_check": metric,
            "queries_sha256": hashlib.sha256(Path(a.queries).read_bytes()).hexdigest(),
            "started_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())}
    Path(a.out).parent.mkdir(parents=True, exist_ok=True)
    Path(a.out).write_text(json.dumps({"meta": meta, "queries": out}))
    print(json.dumps({k: meta[k] for k in ("arm", "n_queries", "n_errors", "metric_check")}))


if __name__ == "__main__":
    main()
