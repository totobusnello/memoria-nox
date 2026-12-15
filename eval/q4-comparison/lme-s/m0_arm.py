#!/usr/bin/env python3
"""M0 / M0-off driver of the LongMemEval_S study (PROTOCOL.md §3, gates G1, G3, G5, G6, G8).

Mem0 2.0.10 with Qdrant local, one collection per question, raw turns (`infer=False`), Gemini
embedder (`gemini-embedding-001`, 3,072-d), no spaCy, `fastembed` for BM25.

  ingest --arm-input arm-input.jsonl --store-key K --store DIR
      One `add(messages=<the session's turns>, user_id=K, metadata={"session_key": key},
      infer=False)` per session, in arm-input order; records outside the store the map
      memory UUID -> (session key, turn index, role, content sha256) from the returned records.
      Checks G1 and G3, closes the client, copies the whole closed Qdrant directory to
      DIR/snapshot-qdrant, writes DIR/ingest-report.json and DIR/question.json.
      Exit 0 = pass; 3 = G3 shortfall (rebuild once); 2 = integrity violation.
  search --store DIR --attempt ATT --arm M0|M0-off [--query TEXT --explain]
      Copies the snapshot into ATT, checks its identity against the ingest (G6), runs ONE
      `search(query, filters={"user_id": K}, top_k=n_memories, threshold=0.0)` with the dense and
      lexical legs instrumented (G8 C); M0-off patches `keyword_search` to return None (mem0's own
      fallback) and records that leg as *off*. Each unit's session is read from the stored payload
      (G5). `--query/--explain` run the BM25 canary (G8 S) instead of the question.
      Exit 0 = valid; 4 = technical failure (retry); 2 = integrity violation.

G9: every provider call (`embed_content` of the SDK) first reserves an upper bound in the ledger
named by LME_LEDGER (ledger.py); a refusal ends the process with exit 2.

The mem0 2.0.10 constructor builds its default OpenAI LLM client even with `infer=False`, and that
client refuses to start without a key: the config passes a placeholder key, and every LLM entry
point is wrapped to abort the run if mem0 ever calls it (it must not, with `infer=False`).
"""
from __future__ import annotations

import argparse
import hashlib
import json
import math
import os
import shutil
import struct
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import ledger as L  # noqa: E402
from build_input import m0_turn_content  # noqa: E402

EXIT_OK, EXIT_INTEGRITY, EXIT_G3, EXIT_TECHNICAL = 0, 2, 3, 4
MODEL, DIM = "gemini-embedding-001", 3072
COLLECTION = "lme"
ALLOWED_PAYLOAD = {"data", "hash", "text_lemmatized", "created_at", "updated_at", "role", "user_id", "session_key"}


class Integrity(Exception):
    pass


def sha256_bytes(b: bytes) -> str:
    return hashlib.sha256(b).hexdigest()


def sha256_text(s: str) -> str:
    return sha256_bytes(s.encode("utf-8"))


def environment_check(work: Path) -> None:
    if os.environ.get("OPENROUTER_API_KEY"):
        raise Integrity("OPENROUTER_API_KEY is set")
    # mem0 opens a Qdrant of its own under MEM0_DIR (default ~/.mem0/migrations_qdrant); two processes
    # sharing it fail with "already accessed by another instance". One per store / attempt.
    os.environ["MEM0_DIR"] = str(work / "mem0-home")
    os.environ["MEM0_TELEMETRY"] = "False"
    os.environ["ANONYMIZED_TELEMETRY"] = "False"


def config(store_qdrant: Path, history: Path) -> dict:
    key = os.environ.get("GOOGLE_API_KEY") or os.environ.get("GEMINI_API_KEY")
    if not key:
        raise Integrity("no GOOGLE_API_KEY / GEMINI_API_KEY in the environment")
    return {
        "vector_store": {"provider": "qdrant", "config": {
            "path": str(store_qdrant), "collection_name": COLLECTION, "on_disk": True, "embedding_model_dims": DIM}},
        "history_db_path": str(history),
        "llm": {"provider": "openai", "config": {"api_key": "unused-infer-false"}},
        "embedder": {"provider": "gemini", "config": {"model": MODEL, "embedding_dims": DIM, "api_key": key}},
    }


class Probe:
    """Records every embedding call and both search legs, without changing what they return."""

    def __init__(self, client):
        self.embeds: list[dict] = []
        self.legs: dict[str, list[dict]] = {"dense": [], "lexical": []}
        self.query_vector = None
        emb = client.embedding_model
        orig_embed = emb.embed
        # G9: the reservation sits on the provider call itself (`embed_content` of google-genai), which
        # every mem0 path reaches, `embed` and `embed_batch` alike.
        ledger = L.from_env()
        models = emb.client.models
        orig_call = models.embed_content

        def reserving_embed_content(*a, **kw):
            contents = kw.get("contents", a[1] if len(a) > 1 else "")
            chars = len(contents) if isinstance(contents, str) else sum(len(str(c)) for c in contents)
            L.guard_embed(ledger, chars, "embed_content")
            return orig_call(*a, **kw)

        models.embed_content = reserving_embed_content

        def embed(text, memory_action=None):
            rec = {"action": memory_action, "chars": len(text) if isinstance(text, str) else None}
            self.embeds.append(rec)
            try:
                v = orig_embed(text, memory_action)
            except Exception as e:
                rec["error"] = f"{type(e).__name__}: {e}"[:300]
                raise
            if memory_action == "search":
                self.query_vector = list(v)
            return v

        emb.embed = embed
        vs = client.vector_store
        orig_search, orig_kw = vs.search, vs.keyword_search

        def search(*a, **kw):
            rec = {}
            self.legs["dense"].append(rec)
            try:
                r = orig_search(*a, **kw)
            except Exception as e:
                rec["error"] = f"{type(e).__name__}: {e}"[:300]
                raise
            rec["rows"] = len(r)
            return r

        def keyword_search(*a, **kw):
            rec = {}
            self.legs["lexical"].append(rec)
            r = orig_kw(*a, **kw)
            rec["rows"] = None if r is None else len(r)
            return r

        vs.search, vs.keyword_search = search, keyword_search

        self.llm_calls = 0

        def forbidden_llm(*a, **kw):
            # mem0 swallows LLM errors, so the call is also counted and checked after the fact.
            self.llm_calls += 1
            raise Integrity("mem0 called its LLM under infer=False")

        llm = getattr(client, "llm", None)
        if llm is not None:
            for name in ("generate_response",):
                if hasattr(llm, name):
                    setattr(llm, name, forbidden_llm)


def new_client(qdrant_dir: Path, history: Path):
    from mem0 import Memory
    return Memory.from_config(config(qdrant_dir, history))


def close_client(client) -> None:
    try:
        client.vector_store.client.close()
    except Exception:
        pass


def effective_config(client) -> dict:
    import importlib.metadata as md
    vs = client.vector_store
    col = vs.client.get_collection(vs.collection_name)
    sparse = col.config.params.sparse_vectors or {}
    try:
        import spacy  # noqa: F401
        has_spacy = True
    except ImportError:
        has_spacy = False
    try:
        import fastembed  # noqa: F401
        has_fastembed = True
    except ImportError:
        has_fastembed = False
    return {
        "mem0ai": md.version("mem0ai"), "qdrant_client": md.version("qdrant-client"),
        "fastembed": md.version("fastembed") if has_fastembed else None, "spacy": has_spacy,
        "embedder_class": type(client.embedding_model).__name__,
        "embedder_model": getattr(client.embedding_model.config, "model", None),
        "embedding_dims": getattr(client.embedding_model.config, "embedding_dims", None),
        "provider_model_version": "not exposed",
        "collection": vs.collection_name, "has_bm25_slot": getattr(vs, "_has_bm25_slot", None),
        "sparse_slots": {k: str(getattr(v, "modifier", None)) for k, v in sparse.items()},
        "python": sys.version.split()[0],
        "pip_freeze_sha256": sha256_text("\n".join(sorted(f"{d.metadata['Name']}=={d.version}" for d in md.distributions()))),
    }


def g1_errors(cfg: dict) -> list[str]:
    errs = []
    if not cfg["fastembed"]:
        errs.append("fastembed missing: BM25 would be silently off")
    if cfg["spacy"]:
        errs.append("spaCy installed: protocol fixes no spaCy")
    if cfg["mem0ai"] != "2.0.10":
        errs.append(f"mem0ai {cfg['mem0ai']} != 2.0.10")
    if cfg["embedder_model"] != MODEL or cfg["embedding_dims"] != DIM:
        errs.append(f"embedder {cfg['embedder_model']} / {cfg['embedding_dims']}")
    if not cfg["has_bm25_slot"] or "bm25" not in cfg["sparse_slots"] or "idf" not in cfg["sparse_slots"]["bm25"].lower():
        errs.append(f"bm25 slot / IDF modifier missing: {cfg['sparse_slots']}")
    return errs


def scroll_all(client) -> list:
    vs = client.vector_store
    points, offset = [], None
    while True:
        batch, offset = vs.client.scroll(vs.collection_name, limit=256, offset=offset, with_payload=True, with_vectors=True)
        points.extend(batch)
        if offset is None:
            return sorted(points, key=lambda p: str(p.id))


def _vec_parts(p):
    v = p.vector if isinstance(p.vector, dict) else {"": p.vector}
    dense = next((x for k, x in v.items() if isinstance(x, list)), None)
    sparse = v.get("bm25")
    return dense, sparse


def identity(client) -> dict:
    pts = scroll_all(client)
    rows = []
    for p in pts:
        dense, sparse = _vec_parts(p)
        rows.append([str(p.id), p.payload,
                              sha256_bytes(struct.pack(f"<{len(dense)}d", *dense)) if dense is not None else None,
                     [list(sparse.indices), list(sparse.values)] if sparse is not None else None])
    vs = client.vector_store
    col = vs.client.get_collection(vs.collection_name)
    return {"points": len(pts), "content": sha256_text(json.dumps(rows, sort_keys=True, default=str)),
            "collection_config": sha256_text(str(col.config.params))}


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
    if store.exists() and any(p.name != "mem0-home" for p in store.iterdir()):
        raise Integrity(f"store dir not empty: {store}")
    store.mkdir(parents=True, exist_ok=True)
    rec = load_record(Path(a.arm_input), a.store_key)
    keys = [s["key"] for s in rec["sessions"]]
    (store / "question.json").write_text(json.dumps(
        {"store_key": rec["store_key"], "query": rec["query"], "order": keys}, ensure_ascii=False, indent=1) + "\n")
    t0 = time.time()
    client = new_client(store / "qdrant", store / "history.db")
    probe = Probe(client)
    cfg = effective_config(client)
    errors = [f"G1: {e}" for e in g1_errors(cfg)]

    expected: dict[str, tuple] = {}
    g3: list[str] = []
    for s in rec["sessions"]:
        msgs = [{"role": t["role"], "content": m0_turn_content(s, t)} for t in s["turns"]]
        res = client.add(messages=msgs, user_id=rec["store_key"], metadata={"session_key": s["key"]}, infer=False)
        got = res.get("results", []) if isinstance(res, dict) else res
        if len(got) != len(msgs):
            g3.append(f"{s['key']}: add() returned {len(got)} records for {len(msgs)} turns")
        for i, (m, r) in enumerate(zip(msgs, got)):
            if r.get("memory") != m["content"] or r.get("role") != m["role"]:
                g3.append(f"{s['key']} turn {i}: returned record does not match the message sent")
            expected[str(r["id"])] = (s["key"], i, m["role"], sha256_text(m["content"]))

    # G3 against the store itself: every point accounted for, payload as sent, one finite 3,072-d
    # dense vector and a non-empty BM25 sparse vector each.
    pts = scroll_all(client)
    if len(pts) != sum(len(s["turns"]) for s in rec["sessions"]):
        g3.append(f"store holds {len(pts)} points for {sum(len(s['turns']) for s in rec['sessions'])} turns")
    for p in pts:
        pid = str(p.id)
        pay = p.payload or {}
        exp = expected.get(pid)
        if exp is None:
            g3.append(f"point {pid} not returned by add()")
            continue
        if (pay.get("session_key"), pay.get("role"), sha256_text(pay.get("data", ""))) != (exp[0], exp[2], exp[3]):
            g3.append(f"point {pid}: payload differs from the turn sent")
        extra = set(pay) - ALLOWED_PAYLOAD
        if extra:
            errors.append(f"G4: point {pid} payload fields outside the allow-list: {sorted(extra)}")
        if pay.get("user_id") != rec["store_key"] or pay.get("session_key") not in set(keys):
            errors.append(f"G4: point {pid} user_id/session_key not of this question")
        dense, sparse = _vec_parts(p)
        if dense is None or len(dense) != DIM or not all(math.isfinite(x) for x in dense):
            g3.append(f"point {pid}: dense vector missing, wrong size or non-finite")
        if sparse is None or len(sparse.indices) == 0:
            g3.append(f"point {pid}: empty BM25 sparse vector")

    if probe.llm_calls:
        errors.append(f"mem0 called its LLM {probe.llm_calls} time(s) under infer=False")
    close_client(client)
    shutil.copytree(store / "qdrant", store / "snapshot-qdrant")
    # Identity is read from a reopened copy of the snapshot, never from the live client: the live
    # client returns the normalised float32 vectors it indexed, a reopened store returns the vectors as
    # stored, so only reopened-vs-reopened compares like with like (G6).
    probe_dir = store / "identity-probe"
    shutil.copytree(store / "snapshot-qdrant", probe_dir / "qdrant")
    reopened = new_client(probe_dir / "qdrant", probe_dir / "history.db")
    ident = identity(reopened)
    close_client(reopened)
    shutil.rmtree(probe_dir)
    (store / "memory-map.json").write_text(json.dumps(
        {k: {"session_key": v[0], "turn": v[1], "role": v[2], "content_sha256": v[3]} for k, v in expected.items()},
        sort_keys=True) + "\n")
    report = {"store_key": rec["store_key"], "config": cfg, "points": len(pts), "sessions": len(keys),
              "identity": ident, "embed_calls": len(probe.embeds),
              "embed_chars": sum(e["chars"] or 0 for e in probe.embeds),
              "embed_errors": [e for e in probe.embeds if "error" in e][:20],
              "errors": errors, "g3": g3, "duration_s": round(time.time() - t0, 2)}
    (store / "ingest-report.json").write_text(json.dumps(report, indent=1, default=str) + "\n")
    if errors:
        print("; ".join(errors[:5]), file=sys.stderr)
        return EXIT_INTEGRITY
    if g3:
        print(f"G3 shortfall: {'; '.join(g3[:5])}", file=sys.stderr)
        return EXIT_G3
    print(json.dumps({"store_key": rec["store_key"], "points": len(pts), "ok": True}))
    return EXIT_OK


# --- search ----------------------------------------------------------------------------------------

def cmd_search(a) -> int:
    store, att = Path(a.store).resolve(), Path(a.attempt).resolve()
    if a.arm not in ("M0", "M0-off"):
        raise Integrity(f"--arm must be M0 or M0-off, got {a.arm}")
    if att.exists() and any(p.name != "mem0-home" for p in att.iterdir()):
        raise Integrity(f"attempt dir not empty: {att}")
    att.mkdir(parents=True, exist_ok=True)
    q = json.loads((store / "question.json").read_text())
    ing = json.loads((store / "ingest-report.json").read_text())
    keys = set(q["order"])
    shutil.copytree(store / "snapshot-qdrant", att / "qdrant")
    client = new_client(att / "qdrant", att / "history.db")
    before = identity(client)
    if before != ing["identity"]:
        raise Integrity(f"G6: store identity at open differs from ingest: {before} vs {ing['identity']}")
    cfg = effective_config(client)
    g1 = g1_errors(cfg)
    if g1:
        raise Integrity(f"G1: {'; '.join(g1)}")
    probe = Probe(client)
    if a.arm == "M0-off":
        client.vector_store.keyword_search = lambda *x, **k: (probe.legs["lexical"].append({"rows": None, "off": True}), None)[1]

    query = a.query if a.query is not None else q["query"]
    n = before["points"]
    wall = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
    err = None
    try:
        res = client.search(query, filters={"user_id": q["store_key"]}, top_k=n, threshold=0.0, explain=bool(a.explain))
        results = res.get("results", []) if isinstance(res, dict) else res
    except Integrity:
        raise
    except Exception as e:
        err, results = f"{type(e).__name__}: {e}"[:300], None

    if probe.llm_calls:
        raise Integrity(f"mem0 called its LLM {probe.llm_calls} time(s) during search")

    def leg_state(runs: list[dict], off: bool = False) -> str:
        if off:
            return "off"
        if not runs:
            return "not_run"
        if any("error" in r or r.get("rows") is None for r in runs):
            return "error"
        return "ok" if any(r["rows"] > 0 for r in runs) else "zero_matches"

    lex = probe.legs["lexical"]
    if a.arm == "M0-off" and not (lex and all(r.get("off") for r in lex)):
        raise Integrity("M0-off: the lexical leg ran unpatched (BM25 was not off)")
    if a.arm == "M0" and any(r.get("off") for r in lex):
        raise Integrity("M0: the lexical leg was patched off")
    legs = {"dense": leg_state(probe.legs["dense"]),
            "lexical": leg_state(lex, off=(a.arm == "M0-off"))}
    if any(e.get("action") == "search" and "error" in e for e in probe.embeds):
        legs["dense"] = "error"

    units, integrity = [], []
    if results is not None:
        vs = client.vector_store
        ids = [str(r["id"]) for r in results]
        payloads = {str(p.id): p.payload for p in vs.client.retrieve(vs.collection_name, ids=ids, with_payload=True)}
        seen = set()
        for i, r in enumerate(results):
            uid = str(r["id"])
            sk = (payloads.get(uid) or {}).get("session_key")
            if sk not in keys:
                integrity.append(f"unit {uid} has no session of this question ({sk})")
            if uid in seen:
                integrity.append(f"unit {uid} repeated")
            if not isinstance(r.get("score"), (int, float)) or not math.isfinite(r["score"]):
                integrity.append(f"unit {uid} non-finite score")
            seen.add(uid)
            u = {"rank": i + 1, "unit_id": uid, "session_key": sk, "score": r.get("score")}
            if a.explain:
                u["score_details"] = r.get("score_details")
            units.append(u)
    close_client(client)
    # G6 after the search, again reopened-vs-reopened: a searched client holds the normalised float32
    # vectors in memory, so the comparison reads the attempt's store back from disk.
    reopened = new_client(att / "qdrant", att / "history-after.db")
    after = identity(reopened)
    close_client(reopened)
    if after != before:
        raise Integrity("G6: ranking state changed by the search")
    technical = err is not None or "error" in legs.values() or legs["dense"] == "not_run" or (
        a.arm == "M0" and legs["lexical"] == "not_run")
    out = {"arm": a.arm, "store_key": q["store_key"], "config": cfg, "wall_clock": wall, "requested_depth": n,
           "returned": len(units), "state": "technical_failure" if technical else "valid", "search_error": err,
           "legs": legs, "leg_runs": probe.legs, "embed_calls": probe.embeds, "query_vector": probe.query_vector,
           "identity": before, "units": [] if technical else units, "integrity": integrity,
           "canary": None if a.query is None else {"query": query, "explain": bool(a.explain),
                                                   "bm25_positive": sum(1 for u in units if ((u.get("score_details") or {}).get("bm25_score") or 0) > 0)}}
    (att / "result.json").write_text(json.dumps(out, default=str) + "\n")
    if integrity:
        print(f"G5: {'; '.join(integrity[:3])}", file=sys.stderr)
        return EXIT_INTEGRITY
    print(json.dumps({"store_key": q["store_key"], "arm": a.arm, "state": out["state"], "returned": len(units), "legs": legs}))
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
    s.add_argument("--arm", required=True)
    s.add_argument("--query")
    s.add_argument("--explain", action="store_true")
    a = ap.parse_args(argv)
    try:
        work = Path(a.store if a.mode == "ingest" else a.attempt).resolve()
        work.mkdir(parents=True, exist_ok=True)
        environment_check(work)
        return cmd_ingest(a) if a.mode == "ingest" else cmd_search(a)
    except Integrity as e:
        print(f"[m0_arm] integrity: {e}", file=sys.stderr)
        return EXIT_INTEGRITY


if __name__ == "__main__":
    sys.exit(main())
