#!/usr/bin/env python3
"""Document drift check of the leg-ablation protocol (PROTOCOL.md §4, last paragraph).

200 chunk texts drawn by seed 42 from the N-3.11.3 stores are re-embedded (nox-mem 3.11.5 embedDocument,
RETRIEVAL_DOCUMENT) and compared by cosine with their stored vectors. Reported, not a gate.

Pool: every chunk of every store, ordered by (store_key, chunk id); numpy default_rng(42).choice(len(pool),
200, replace=False), sorted. Stores are opened read-only and immutable; nothing is written to them.
The output holds numbers only (no chunk text, no host name).
"""
from __future__ import annotations

import argparse
import base64
import glob
import json
import os
import sqlite3
import subprocess
import sys
import tempfile
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
N, SEED, DIM = 200, 42, 3072


def open_ro(db: Path, vec0: str | None = None) -> sqlite3.Connection:
    con = sqlite3.connect(f"file:{db}?mode=ro&immutable=1", uri=True)
    if vec0:
        con.enable_load_extension(True)
        con.load_extension(vec0)
    return con


def store_dbs(stores: Path) -> list[tuple[str, Path]]:
    return sorted((p.name, p / "snapshot.db") for p in stores.iterdir() if (p / "snapshot.db").is_file())


def build_pool(dbs: list[tuple[str, Path]]) -> list[tuple[str, int]]:
    pool: list[tuple[str, int]] = []
    for key, db in dbs:
        con = open_ro(db)
        pool += [(key, r[0]) for r in con.execute("SELECT id FROM chunks ORDER BY id")]
        con.close()
    return sorted(pool)


def draw(pool_len: int, n: int = N, seed: int = SEED) -> list[int]:
    return sorted(int(i) for i in np.random.default_rng(seed).choice(pool_len, n, replace=False))


def cosine(a: np.ndarray, b: np.ndarray) -> float:
    a, b = a.astype(np.float64), b.astype(np.float64)
    return float(a @ b / (np.linalg.norm(a) * np.linalg.norm(b)))


def summarize(cos: list[float]) -> dict:
    if not cos:
        return {"n": 0}
    c = np.array(cos)
    return {"n": len(cos), "min": float(c.min()), "p1": float(np.percentile(c, 1)), "p5": float(np.percentile(c, 5)),
            "median": float(np.median(c)), "mean": float(c.mean()), "max": float(c.max()),
            "below_0.999": int((c < 0.999).sum()), "below_0.99": int((c < 0.99).sum())}


def compare(items: list[dict], stored: dict[int, np.ndarray], new: list[dict]) -> dict:
    """items: draw records (i, store_key, chunk_id); new: embedder output [{i, b64|error}]."""
    by_i = {r["i"]: r for r in new}
    cos, states = [], {}
    for it in items:
        r = by_i.get(it["i"])
        if r is None:
            state = "no_result"
        elif "error" in r:
            state = "embed_error"
        elif r.get("dim") != DIM:
            state = "wrong_dim"
        elif it["i"] not in stored:
            state = "no_stored_vector"
        else:
            v = np.frombuffer(base64.b64decode(r["b64"]), dtype=np.float32)
            if v.shape[0] != DIM or not np.isfinite(v).all():
                state = "invalid_vector"
            else:
                cos.append(cosine(v, stored[it["i"]]))
                continue
        states[state] = states.get(state, 0) + 1
    return {"requested": len(items), "valid": len(cos), "failure_states": states, "cosine": summarize(cos)}


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--stores", required=True, help="directory of N-3.11.3 nox stores (<key>/snapshot.db)")
    ap.add_argument("--pkg", required=True, help="nox-mem 3.11.5 package root")
    ap.add_argument("--out", required=True)
    ap.add_argument("--vec0", default=None)
    ap.add_argument("--node", default="node")
    a = ap.parse_args()
    pkg = Path(a.pkg)
    vec0 = a.vec0 or (glob.glob(str(pkg.parent / "sqlite-vec-*" / "vec0*")) or [None])[0]
    if not vec0:
        print("vec0 extension not found", file=sys.stderr)
        return 2
    dbs = dict(store_dbs(Path(a.stores)))
    pool = build_pool(list(dbs.items()))
    idx = draw(len(pool))
    items, texts, stored = [], [], {}
    cons: dict[str, sqlite3.Connection] = {}
    for i, p in enumerate(idx):
        key, cid = pool[p]
        con = cons.setdefault(key, open_ro(dbs[key], vec0))
        text = con.execute("SELECT chunk_text FROM chunks WHERE id=?", (cid,)).fetchone()[0]
        row = con.execute("SELECT v.embedding FROM vec_chunk_map m JOIN vec_chunks v ON v.rowid=m.vec_rowid WHERE m.chunk_id=?", (cid,)).fetchone()
        items.append({"i": i, "store_key": key, "chunk_id": cid})
        texts.append({"i": i, "store_key": key, "text": text})
        if row is not None and len(row[0]) == DIM * 4:
            stored[i] = np.frombuffer(row[0], dtype=np.float32)
    with tempfile.TemporaryDirectory() as td:
        fin, fout = os.path.join(td, "in.json"), os.path.join(td, "out.json")
        Path(fin).write_text(json.dumps(texts))
        r = subprocess.run([a.node, str(HERE / "drift_embed.mjs"), "--pkg", str(pkg), "--in", fin, "--out", fout])
        new = json.loads(Path(fout).read_text()) if r.returncode == 0 and os.path.exists(fout) else []
        rc = r.returncode
    res = compare(items, stored, new)
    res.update({"pool_chunks": len(pool), "stores": len(dbs), "seed": SEED, "embedder_exit": rc,
                "note": "reported, not a gate (PROTOCOL.md §4)"})
    Path(a.out).write_text(json.dumps(res, indent=1, sort_keys=True) + "\n")
    print(json.dumps(res, sort_keys=True))
    return 0 if res["valid"] == N else 1


if __name__ == "__main__":
    sys.exit(main())
