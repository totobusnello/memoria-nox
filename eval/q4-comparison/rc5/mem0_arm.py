#!/usr/bin/env python3
"""Mem0 arms of protocol v2 (paper/publication/ipm/protocol-mem0-default-2026-11-29.md).

A dedicated module, so that the rc4 adapter (adapters/mem0.py) is left as it was. Arms:

  M0      Qdrant, infer=False, BM25 on      (search on the M0 store)
  M0-off  the same store as M0, BM25 off    (search only; keyword_search patched to return None)
  M1      Qdrant, infer=True, BM25 on, Gemini embedder
  M1s     as M1, one user_id per LoCoMo conversation, LoCoMo only (scoped sensitivity)
  Mdefault  Mem0 as documented: OpenAI embedder, threshold 0.1, [nlp] + fastembed, infer=True

Two subcommands, run in separate processes (as rc4 needed for mem0's thread leak):

  ingest --arm A --store DIR --docs smoke|full     writes DIR/ingest.jsonl (one line per document)
  search --arm A --store DIR --queries FILE --out FILE [--bm25 on|off]

`ingest` never runs against a store that already holds records (no silent re-ingest); `search`
never calls add(). Every output carries the effective configuration read back from the live
objects, the commit sha, and the installed package versions. Credentials are never written.

Data (unversioned corpus and query files) are read from DATA_ROOT/eval/q4-comparison/cache, where
DATA_ROOT defaults to this checkout; set it to the clone that holds the cache.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import random
import subprocess
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
Q4 = HERE.parent
ROOT = Q4.parents[1]
DATA = Path(os.environ.get("DATA_ROOT", str(ROOT))).resolve() / "eval" / "q4-comparison" / "cache"

ARMS = {"M0", "M0-off", "M1", "M1s", "Mdefault"}
INGEST_ARM = {"M0": "M0", "M0-off": "M0", "M1": "M1", "M1s": "M1s", "Mdefault": "Mdefault"}
GLOBAL_USER = "q4-eval"
GEMINI_MODEL = "gemini-embedding-001"
GEMINI_DIM = 3072

# list prices, USD per token (checked 2026-11-29), used only by the running spend cap
PRICE = {"in": 0.25e-6, "cached": 0.025e-6, "out": 2.00e-6,
         "emb_gemini": 0.15e-6, "emb_openai": 0.02e-6}
CHARS_PER_TOKEN = 4.0


def doc_cost(rec: dict, arm: str) -> float:
    llm = sum((x["in"] - x["in_cached"]) * PRICE["in"] + x["in_cached"] * PRICE["cached"] + x["out"] * PRICE["out"]
              for x in rec.get("llm", []))
    emb_price = PRICE["emb_openai"] if INGEST_ARM[arm] == "Mdefault" else PRICE["emb_gemini"]
    return llm + rec.get("emb_chars", 0) / CHARS_PER_TOKEN * emb_price


class SpendCap:
    """Running spend cap shared by arms running in parallel: each arm writes its own total to
    RC5_SPEND_DIR/<arm>.total; before each document the sum of all totals is compared to
    RC5_SPEND_CAP_USD. Without both variables there is no cap (smoke and tests only)."""

    def __init__(self, arm: str, start: float = 0.0):
        self.dir = os.environ.get("RC5_SPEND_DIR")
        cap = os.environ.get("RC5_SPEND_CAP_USD")
        self.cap = float(cap) if cap else None
        self.arm, self.total = arm, start
        if self.dir:
            Path(self.dir).mkdir(parents=True, exist_ok=True)

    def add(self, usd: float):
        self.total += usd
        if self.dir:
            tmp = Path(self.dir) / f".{self.arm}.tmp"
            tmp.write_text(f"{self.total:.6f}\n")
            tmp.replace(Path(self.dir) / f"{self.arm}.total")

    def exceeded(self) -> tuple[bool, float]:
        if not (self.dir and self.cap):
            return False, self.total
        tot = 0.0
        for f in Path(self.dir).glob("*.total"):
            try:
                tot += float(f.read_text().strip() or 0)
            except ValueError:
                pass
        return tot >= self.cap, tot


# ---------------------------------------------------------------- provenance

def git_sha() -> str:
    sha = subprocess.run(["git", "-C", str(ROOT), "rev-parse", "HEAD"], capture_output=True, text=True).stdout.strip()
    dirty = subprocess.run(["git", "-C", str(ROOT), "status", "--porcelain", "--", "eval/q4-comparison/rc5"],
                           capture_output=True, text=True).stdout.strip()
    return sha + ("+dirty" if dirty else "")


def pip_freeze() -> list[str]:
    """Installed distributions of this interpreter (uv venvs have no pip, so `pip freeze` would be empty)."""
    import importlib.metadata as md
    pkgs = sorted({f"{d.metadata['Name']}=={d.version}" for d in md.distributions() if d.metadata["Name"]})
    if not pkgs:
        raise RuntimeError("no installed distributions found: refusing to record an empty environment")
    return pkgs


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


# ---------------------------------------------------------------- data

def load_corpus() -> list[dict]:
    docs = []
    for name in ("locomo.jsonl", "longmemeval.jsonl"):
        with open(DATA / name) as f:
            docs.extend(json.loads(line) for line in f if line.strip())
    return docs


def smoke_selection(docs: list[dict]) -> list[dict]:
    """Protocol §5: a 100-document prefix, then 30 contiguous LoCoMo turns from two conversations,
    then 20 LongMemEval sessions, 15 seeded at random and the 5 longest last."""
    loc = [d for d in docs if d["dataset"] == "locomo"]
    lme = [d for d in docs if d["dataset"] == "longmemeval"]
    prefix = loc[:100]
    used = {d["id"] for d in prefix}
    blocks = []
    for conv in ("conv-30", "conv-41"):
        turns = [d for d in loc if d["conversation_id"] == conv and d["id"] not in used]
        blocks.extend(turns[40:55])
    longest = sorted(lme, key=lambda d: len(d["text"]), reverse=True)[:5]
    longest_ids = {d["id"] for d in longest}
    rng = random.Random(42)
    typical = rng.sample([d for d in lme if d["id"] not in longest_ids], 15)
    return prefix + blocks + typical + longest


# ---------------------------------------------------------------- mem0 config

def build_config(arm: str, store: Path) -> dict:
    ingest_arm = INGEST_ARM[arm]
    qdrant = {"provider": "qdrant", "config": {
        "path": str(store / "qdrant"), "collection_name": f"rc5-{ingest_arm.lower()}", "on_disk": True}}
    cfg: dict = {"vector_store": qdrant, "history_db_path": str(store / "history.db")}
    if ingest_arm != "Mdefault":
        api_key = os.environ.get("GOOGLE_API_KEY") or os.environ.get("GEMINI_API_KEY")
        cfg["embedder"] = {"provider": "gemini", "config": {
            "model": GEMINI_MODEL, "embedding_dims": GEMINI_DIM, **({"api_key": api_key} if api_key else {})}}
        qdrant["config"]["embedding_model_dims"] = GEMINI_DIM
    # mem0's default LLM is openai/gpt-5-mini; with no "llm" section mem0 2.0.10 (and 2.2.1) does not
    # recognise gpt-5-mini as a reasoning model, sends temperature=0.1, gets HTTP 400 and returns []
    # without raising (found in the smoke, 2026-11-29). MEM0_REASONING_FLAG=1 sets the documented
    # config option is_reasoning_model=True and nothing else (protocol amendment, owner's decision).
    if os.environ.get("MEM0_REASONING_FLAG") == "1":
        cfg["llm"] = {"provider": "openai", "config": {"model": "gpt-5-mini", "is_reasoning_model": True}}
    return cfg


def new_client(arm: str, store: Path):
    if os.environ.get("OPENROUTER_API_KEY"):
        sys.exit("OPENROUTER_API_KEY is set; mem0's OpenAI LLM would route through OpenRouter (protocol §3)")
    os.environ.setdefault("MEM0_TELEMETRY", "False")
    os.environ.setdefault("ANONYMIZED_TELEMETRY", "False")
    from mem0 import Memory
    return Memory.from_config(build_config(arm, store))


class Meter:
    """Counts every OpenAI chat call and every embedding call that mem0 makes, without changing them."""

    def __init__(self, client):
        self.reset()
        llm_client = getattr(getattr(client, "llm", None), "client", None)
        if llm_client is not None:
            create = llm_client.chat.completions.create

            def counted_create(*a, **kw):
                t = time.time()
                try:
                    r = create(*a, **kw)
                except Exception as e:  # mem0 swallows these; record before it does
                    self.llm_errors.append(f"{type(e).__name__}: {e}"[:300])
                    raise
                u = getattr(r, "usage", None)
                d = getattr(u, "prompt_tokens_details", None)
                c = getattr(u, "completion_tokens_details", None)
                self.llm.append({
                    "model": getattr(r, "model", None),
                    "in": getattr(u, "prompt_tokens", 0) or 0,
                    "in_cached": getattr(d, "cached_tokens", 0) or 0 if d else 0,
                    "out": getattr(u, "completion_tokens", 0) or 0,
                    "out_reasoning": getattr(c, "reasoning_tokens", 0) or 0 if c else 0,
                    "s": round(time.time() - t, 3),
                    "finish": getattr(r.choices[0], "finish_reason", None) if getattr(r, "choices", None) else None,
                })
                return r

            llm_client.chat.completions.create = counted_create
        emb = client.embedding_model
        for name in ("embed", "embed_batch"):
            orig = getattr(emb, name, None)
            if orig is None:
                continue

            def counted(texts, *a, _orig=orig, **kw):
                items = texts if isinstance(texts, list) else [texts]
                self.emb_chars += sum(len(t) for t in items if isinstance(t, str))
                self.emb_calls += 1
                return _orig(texts, *a, **kw)

            setattr(emb, name, counted)

    def reset(self):
        self.llm, self.llm_errors, self.emb_chars, self.emb_calls = [], [], 0, 0


def effective_config(client, arm: str) -> dict:
    vs = client.vector_store
    info = {"arm": arm, "vector_store_class": type(vs).__name__,
            "collection": getattr(vs, "collection_name", None),
            "has_bm25_slot": getattr(vs, "_has_bm25_slot", None),
            "embedder_class": type(client.embedding_model).__name__,
            "embedder_model": getattr(client.embedding_model.config, "model", None),
            "embedding_dims": getattr(client.embedding_model.config, "embedding_dims", None),
            "llm_class": type(getattr(client, "llm", None)).__name__,
            "llm_model": getattr(getattr(getattr(client, "llm", None), "config", None), "model", None),
            "llm_is_reasoning_model": getattr(getattr(getattr(client, "llm", None), "config", None), "is_reasoning_model", None)}
    try:
        import spacy  # noqa: F401
        info["spacy"] = True
    except ImportError:
        info["spacy"] = False
    try:
        import fastembed  # noqa: F401
        info["fastembed"] = True
    except ImportError:
        info["fastembed"] = False
    try:
        col = vs.client.get_collection(vs.collection_name)
        sparse = col.config.params.sparse_vectors or {}
        info["qdrant_sparse_slots"] = sorted(sparse.keys())
        info["qdrant_points"] = vs.client.count(vs.collection_name).count
    except Exception as e:
        info["qdrant_error"] = f"{type(e).__name__}: {e}"[:200]
    return info


def user_for(arm: str, doc_or_query_conv: str) -> str:
    return f"{GLOBAL_USER}:{doc_or_query_conv}" if INGEST_ARM[arm] == "M1s" else GLOBAL_USER


# ---------------------------------------------------------------- ingest

def cmd_ingest(a):
    arm, store = a.arm, Path(a.store).resolve()
    if arm == "M0-off":
        sys.exit("M0-off has no store of its own: it searches the M0 store with BM25 off")
    store.mkdir(parents=True, exist_ok=True)
    log_path = store / "ingest.jsonl"
    prior: list[dict] = []
    if log_path.exists() and log_path.stat().st_size:
        if not a.resume:
            sys.exit(f"{log_path} exists: refusing to ingest twice into one store (use --resume after a crash)")
        lines = [json.loads(l) for l in open(log_path) if l.strip()]
        prior = [l for l in lines[1:] if "i" in l]
        if lines[0]["meta"]["commit"].split("+")[0] != git_sha().split("+")[0]:
            sys.exit("--resume with a different commit than the one that started the store")
    elif a.resume:
        sys.exit("--resume without an existing ingest.jsonl")
    client = new_client(arm, store)
    cfg = effective_config(client, arm)
    if cfg.get("qdrant_points") and not a.resume:
        sys.exit(f"store already holds {cfg['qdrant_points']} records: refusing to ingest")
    infer = INGEST_ARM[arm] in ("M1", "M1s", "Mdefault")
    docs = load_corpus()
    docs = smoke_selection(docs) if a.docs == "smoke" else docs
    if INGEST_ARM[arm] == "M1s":
        docs = [d for d in docs if d["dataset"] == "locomo"]
    if a.limit:
        docs = docs[: a.limit]
    meter = Meter(client)
    cap = SpendCap(arm, start=sum(doc_cost(r, arm) for r in prior))
    done = {r["i"] for r in prior}
    head = {"meta": {"arm": arm, "docs": a.docs, "n_docs": len(docs), "infer": infer, "commit": git_sha(),
                     "started_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
                     "effective_config": cfg, "corpus_sha256": {n: sha256(DATA / n) for n in ("locomo.jsonl", "longmemeval.jsonl")},
                     "pip_freeze": pip_freeze()}}
    with open(log_path, "a" if prior else "w") as log:
        if prior:
            log.write(json.dumps({"resume": {"at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
                                             "after_i": max(done), "points_at_resume": cfg.get("qdrant_points"),
                                             "commit": git_sha()}}) + "\n")
        else:
            log.write(json.dumps(head) + "\n")
        resumed_check = bool(prior)
        for i, d in enumerate(docs, 1):
            if i in done:
                continue
            if resumed_check:
                # the document being written when the process died may already have records: skip it, logged
                resumed_check = False
                n = _count_chunk(client, d["id"])
                if n:
                    log.write(json.dumps({"i": i, "chunk_id": d["id"], "dataset": d["dataset"], "conv": d["conversation_id"],
                                          "chars": len(d["text"]), "records": n, "error": None,
                                          "note": "written before the crash; not re-added", "llm": [], "llm_errors": [],
                                          "emb_chars": 0, "emb_calls": 0, "s": 0}) + "\n")
                    continue
            over, spent = cap.exceeded()
            if over:
                log.write(json.dumps({"stopped": {"reason": "spend cap", "spent_usd": round(spent, 4),
                                                  "cap_usd": cap.cap, "before_i": i}}) + "\n")
                log.flush()
                print(f"[{arm}] STOP: spend cap reached ({spent:.2f} >= {cap.cap}) before document {i}", flush=True)
                sys.exit(3)
            meter.reset()
            t = time.time()
            rec = {"i": i, "chunk_id": d["id"], "dataset": d["dataset"], "conv": d["conversation_id"],
                   "chars": len(d["text"])}
            try:
                res = client.add(messages=[{"role": "user", "content": d["text"]}],
                                 user_id=user_for(arm, d["conversation_id"]),
                                 metadata={"chunk_id": d["id"], "dataset": d["dataset"], "source": d["conversation_id"]},
                                 infer=infer)
                rows = res.get("results", []) if isinstance(res, dict) else (res or [])
                rec["records"] = len(rows)
                rec["error"] = None
            except Exception as e:
                rec["records"] = 0
                rec["error"] = f"{type(e).__name__}: {e}"[:300]
            rec.update({"s": round(time.time() - t, 3), "llm": meter.llm, "llm_errors": meter.llm_errors,
                        "emb_chars": meter.emb_chars, "emb_calls": meter.emb_calls})
            rec["usd"] = round(doc_cost(rec, arm), 6)
            cap.add(rec["usd"])
            log.write(json.dumps(rec) + "\n")
            log.flush()
            if i % 50 == 0 or i == len(docs):
                print(f"[{arm}] {i}/{len(docs)} spent {cap.total:.2f} USD", flush=True)
    end = effective_config(client, arm)
    with open(store / "ingest-end.json", "w") as f:
        json.dump({"effective_config": end, "finished_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())}, f, indent=1)
    print(json.dumps(end))


def _count_chunk(client, chunk_id: str) -> int:
    from qdrant_client import models
    vs = client.vector_store
    flt = models.Filter(must=[models.FieldCondition(key="chunk_id", match=models.MatchValue(value=chunk_id))])
    return vs.client.count(vs.collection_name, count_filter=flt, exact=True).count


# ---------------------------------------------------------------- search

def _map(raw, explain: bool) -> list[dict]:
    items = raw.get("results", []) if isinstance(raw, dict) else raw
    out = []
    for it in items:
        cid = (it.get("metadata") or {}).get("chunk_id")
        if cid is None:  # protocol §5 gate 5: no fallback to a mem0 UUID
            raise RuntimeError(f"result without chunk_id (mem0 id {it.get('id')})")
        r = {"id": cid, "score": it.get("score")}
        if explain and "score_details" in it:
            r["score_details"] = it["score_details"]
        out.append(r)
    return out


def store_ids_digest(client) -> tuple[int, str]:
    """Count and sha256 of the sorted point ids of the collection (gate 3: nothing written by search)."""
    vs = client.vector_store
    ids, offset = [], None
    while True:
        pts, offset = vs.client.scroll(vs.collection_name, limit=2048, offset=offset, with_payload=False,
                                       with_vectors=False)
        ids.extend(str(p.id) for p in pts)
        if offset is None:
            break
    ids.sort()
    return len(ids), hashlib.sha256("\n".join(ids).encode()).hexdigest()


def disable_bm25(client):
    vs = client.vector_store
    vs.keyword_search = lambda *a, **kw: None  # mem0's own fallback when BM25 is unavailable


def cmd_search(a):
    arm, store = a.arm, Path(a.store).resolve()
    client = new_client(arm, store)
    if a.bm25 == "off" or arm == "M0-off":
        disable_bm25(client)
    cfg = effective_config(client, arm)
    cfg["bm25_requested"] = "off" if (a.bm25 == "off" or arm == "M0-off") else "on"
    if not cfg.get("qdrant_points"):
        sys.exit("store is empty: search refuses to run (and never ingests)")
    threshold = 0.1 if arm == "Mdefault" else 0.0
    queries = [json.loads(l) for l in open(a.queries) if l.strip()]
    if a.scope == "conversation" and arm not in ("M0", "M0-off"):
        sys.exit("--scope conversation is defined for the search-only arms M0 and M0-off (M1s is scoped at write time)")
    if INGEST_ARM[arm] == "M1s" or a.scope == "conversation":
        queries = [q for q in queries if q["dataset"] == "locomo"]
    if a.limit:
        queries = queries[: a.limit]
    ids_before = store_ids_digest(client)
    add_calls = []
    orig_add = client.add
    client.add = lambda *x, **y: add_calls.append(1) or orig_add(*x, **y)
    out_q = []
    for q in queries:
        conv = q["question_id"].split("::")[0] if q["dataset"] == "locomo" else q["question_id"]
        user = user_for(arm, conv)
        # scoped sensitivity: Qdrant applies the payload filter to the dense and the BM25 leg before ranking
        flt = {"user_id": user, "source": conv} if a.scope == "conversation" else {"user_id": user}
        t = time.time()
        rec = {"dataset": q["dataset"], "category": q.get("category_name"), "question_id": q["question_id"],
               "query": q["question"], "gold_chunk_ids": q["gold_chunk_ids"], "k": a.k, "error": None}
        try:
            # primary: the arm's native top_k (Mdefault keeps mem0's default 20, cut to k at scoring);
            # mem0's top_k changes its internal candidate pool, so the k-list is never a cut of a deeper call
            primary_top_k = 20 if arm == "Mdefault" else a.k
            raw = client.search(q["question"], top_k=primary_top_k, filters=flt,
                                threshold=threshold, explain=a.explain)
            rec["results"] = _map(raw, a.explain)[: a.k]
            if a.scope == "conversation":
                bad = [r["id"] for r in rec["results"] if not r["id"].startswith(conv + "::")]
                if bad:
                    raise RuntimeError(f"result outside the conversation: {bad[:3]}")
            if a.fetch > primary_top_k:  # document-view sensitivity: a separate, deeper call
                raw_deep = client.search(q["question"], top_k=a.fetch, filters=flt,
                                         threshold=threshold)
                rec["results_fetch"] = _map(raw_deep, False)
        except Exception as e:
            rec["results"], rec["error"] = [], f"{type(e).__name__}: {e}"[:300]
        rec["latency_ms"] = round((time.time() - t) * 1000, 1)
        out_q.append(rec)
    ids_after = store_ids_digest(client)
    if add_calls or ids_after != ids_before:
        sys.exit(f"search process changed the store: add() x{len(add_calls)}, ids {ids_before} -> {ids_after}")
    cfg["store_ids"] = {"count": ids_before[0], "sha256": ids_before[1], "unchanged": True}
    cfg["threshold"] = threshold
    cfg["scope"] = a.scope
    meta = {"system": "mem0", "arm": arm, "n_queries": len(out_q), "k": a.k, "fetch": a.fetch, "commit": git_sha(),
            "started_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), "effective_config": cfg,
            "queries_file": str(a.queries), "queries_sha256": sha256(Path(a.queries)), "pip_freeze": pip_freeze(),
            "n_errors": sum(1 for r in out_q if r["error"])}
    Path(a.out).parent.mkdir(parents=True, exist_ok=True)
    with open(a.out, "w") as f:
        json.dump({"meta": meta, "queries": out_q}, f)
    print(json.dumps({k: meta[k] for k in ("arm", "n_queries", "n_errors")}))


def main():
    p = argparse.ArgumentParser()
    sub = p.add_subparsers(dest="cmd", required=True)
    i = sub.add_parser("ingest")
    i.add_argument("--arm", required=True, choices=sorted(ARMS))
    i.add_argument("--store", required=True)
    i.add_argument("--docs", choices=["smoke", "full"], required=True)
    i.add_argument("--limit", type=int, default=0)
    i.add_argument("--resume", action="store_true", help="continue a store whose ingest process died")
    s = sub.add_parser("search")
    s.add_argument("--arm", required=True, choices=sorted(ARMS))
    s.add_argument("--store", required=True)
    s.add_argument("--queries", required=True)
    s.add_argument("--out", required=True)
    s.add_argument("--bm25", choices=["on", "off"], default="on")
    s.add_argument("--k", type=int, default=10)
    s.add_argument("--fetch", type=int, default=50)
    s.add_argument("--explain", action="store_true")
    s.add_argument("--limit", type=int, default=0)
    s.add_argument("--scope", choices=["union", "conversation"], default="union")
    a = p.parse_args()
    {"ingest": cmd_ingest, "search": cmd_search}[a.cmd](a)


if __name__ == "__main__":
    main()
