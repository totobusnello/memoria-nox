#!/usr/bin/env python3
"""Mem0 arms of protocol v3: M0 (infer=False, Gemini embedder) and MN (as documented). One store per history,
one process per step.

  ingest --arm M0|MN --store DIR --turns FILE --out FILE [--budget USD --chars-per-token X]
  search --arm M0|MN --store DIR --queries FILE --out FILE [--budget USD --chars-per-token X]
  config --arm M0|MN --store DIR --out FILE

With --journal, `ingest` can be resumed after a crash: every finished turn is journaled and not paid for again.
--calls logs every provider request as it happens.

`ingest` receives the turns only; `search` never calls add()."""
import argparse
import inspect
import json
import logging
import os
import shutil
import sys
import time
from importlib import metadata
from pathlib import Path

import common
import journal
from meter import Meter

# mem0's default LLM (gpt-5-mini) was shut down by OpenAI on 2026-12-11; the owner chose gpt-5.4-mini (2026-12-29),
# pinned to its snapshot. mem0 2.2.1 does not recognise it as a reasoning model and would send temperature and
# max_tokens; this documented option is the only thing set on the LLM (as in protocol v2).
MN_LLM = {"provider": "openai", "config": {"model": "gpt-5.4-mini-2026-03-17", "is_reasoning_model": True}}


def build_config(arm: str, store: Path) -> dict:
    qdrant = {"path": str(store / "qdrant"), "collection_name": f"v3-{arm.lower()}", "on_disk": True}
    cfg = {"vector_store": {"provider": "qdrant", "config": qdrant}, "history_db_path": str(store / "history.db")}
    if arm == "M0":
        qdrant["embedding_model_dims"] = 3072
        cfg["embedder"] = {"provider": "gemini", "config": {
            "model": "gemini-embedding-001", "embedding_dims": 3072, "api_key": os.environ["GEMINI_API_KEY"]}}
    else:
        cfg["llm"] = MN_LLM
    return cfg


class Warnings(logging.Handler):
    """Counts mem0 warnings by logger and level; the messages (which may quote text) stay in the process log."""

    def __init__(self):
        super().__init__(logging.WARNING)
        self.count = {}

    def emit(self, record):
        if record.name.startswith("mem0"):
            key = f"{record.name}:{record.levelname}"
            self.count[key] = self.count.get(key, 0) + 1


def points(vs) -> list:
    out, offset = [], None
    while True:
        batch, offset = vs.client.scroll(vs.collection_name, limit=1024, offset=offset, with_payload=True)
        out += batch
        if offset is None:
            return out


def effective_config(m, arm: str) -> dict:
    vs = m.vector_store
    llm = getattr(m.llm, "config", None)
    sig = inspect.signature(m.search).parameters
    entities = f"{vs.collection_name}_entities"
    info = vs.client.get_collection(vs.collection_name)
    return {
        "arm": arm, "infer": arm == "MN", "top_k": common.TOP_K,
        "threshold": sig["threshold"].default, "rerank": sig["rerank"].default,
        "message_roles": ["user", "assistant"] if arm == "MN" else ["user"],
        "llm_model": getattr(llm, "model", None) if arm == "MN" else None,
        "llm_is_reasoning_model": getattr(llm, "is_reasoning_model", None) if arm == "MN" else None,
        "embedder_class": type(m.embedding_model).__name__, "embedder_model": m.embedding_model.config.model,
        "embedding_dims": m.embedding_model.config.embedding_dims,
        "vector_store": type(vs).__name__, "distance": str(info.config.params.vectors.distance),
        "sparse_slots": sorted((info.config.params.sparse_vectors or {}).keys()),
        "entity_records": vs.client.count(entities).count if vs.client.collection_exists(entities) else 0,
        "versions": {p: metadata.version(p) for p in
                     ("mem0ai", "qdrant-client", "openai", "google-genai", "spacy", "fastembed", "en_core_web_sm")},
    }


def new_memory(arm, store):
    if os.environ.get("OPENROUTER_API_KEY"):
        sys.exit("OPENROUTER_API_KEY is set: mem0 would route the LLM through OpenRouter")
    from mem0 import Memory
    warnings = Warnings()
    logging.getLogger().addHandler(warnings)
    return Memory.from_config(build_config(arm, store)), warnings


def resume(m, done: dict, n_turns: int) -> dict:
    """Reconcile a journal with the store after a crash. A journaled turn whose memories are gone is redone; the
    records of every turn still to be done (the one in flight) are deleted, so no turn is stored twice."""
    stored = points(m.vector_store)
    ids = {str(p.id) for p in stored}
    done = {i: r for i, r in done.items() if all(e["id"] in ids for e in r["events"] if e["event"] == "ADD")}
    for p in stored:
        turn = p.payload.get("turn")
        if turn not in done and turn is not None and 0 <= turn < n_turns:
            m.delete(str(p.id))
    return done


def cmd_ingest(a, meter):
    store = Path(a.store)
    done = {r["turn"]: r for r in journal.read(a.journal)} if a.journal else {}
    if store.exists() and not a.journal:
        sys.exit(f"{store} exists: refusing to ingest twice")
    if store.exists() and not done:
        shutil.rmtree(store)  # nothing finished in it
    elif done and not store.exists():
        sys.exit("the journal has turns but the store is gone")
    store.mkdir(parents=True, exist_ok=True)
    turns = json.loads(Path(a.turns).read_text())
    m, warnings = new_memory(a.arm, store)
    if done:
        done = resume(m, done, len(turns))
    meter.take()
    per_turn, stopped = [], False
    spent = 0.0  # of this process; the driver passes what is left of the cap
    over = lambda extra: a.budget is not None and spent + sum(common.call_cost(c, a.chars_per_token)
                                                             for c in extra) >= a.budget
    for i, turn in enumerate(turns):
        if i in done:
            per_turn.append(done[i])
            continue
        if over([]):
            stopped = True
            break
        msgs = common.messages(turn) if a.arm == "MN" else [{"role": "user", "content": common.document(turn)}]
        t = time.time()
        rec = {"turn": i, "attempts": 0, "calls": [], "events": [], "error": None}
        calls = []
        for _ in range(1 + common.RETRIES):
            if rec["attempts"] and over(rec["calls"]):
                stopped = True
                break
            rec["attempts"] += 1
            rec["error"] = None
            try:
                res = m.add(msgs, user_id=common.USER_ID, metadata={"turn": i}, infer=a.arm == "MN")
                rec["events"] = [{"id": r.get("id"), "event": r.get("event")} for r in res.get("results", [])]
            except Exception as e:
                rec["error"] = type(e).__name__
            calls = meter.take()
            rec["calls"] += calls
            # mem0 swallows provider failures: retry only when nothing was written and a call failed
            failed = rec["error"] or any(not 200 <= (c["status"] or 0) < 300 for c in calls)
            if rec["events"] or not failed:
                break
        spent += sum(common.call_cost(c, a.chars_per_token) for c in rec["calls"])
        if stopped:
            break  # cut by the budget in the middle of its retries: not finished, so not journaled
        # failed for good: an exception, or nothing written and the last call of the last attempt failed
        rec["failed"] = bool(rec["error"] or (not rec["events"] and calls
                                              and not 200 <= (calls[-1]["status"] or 0) < 300))
        rec["ms"] = round((time.time() - t) * 1000, 1)
        per_turn.append(rec)
        if a.journal:
            journal.append(a.journal, rec)
    if stopped and a.journal:
        sys.exit(journal.BUDGET_EXIT)
    stored = points(m.vector_store)
    out = {"arm": a.arm, "turns": len(turns), "stopped_on_budget": stopped, "per_turn": per_turn,
           "store": {"records": len(stored), "turns_with_record": len({p.payload.get("turn") for p in stored})},
           "config": effective_config(m, a.arm), "warnings": warnings.count, "other_hosts": meter.other_hosts}
    journal.write_atomic(a.out, json.dumps(out))


def cmd_search(a, meter):
    store = Path(a.store)
    m, warnings = new_memory(a.arm, store)
    before = sorted(str(p.id) for p in points(m.vector_store))
    if not before:
        sys.exit("store is empty")
    meter.take()
    out_q, spent = [], 0.0
    cost = lambda calls: sum(common.call_cost(c, a.chars_per_token) for c in calls)
    for q in json.loads(Path(a.queries).read_text()):
        rec = {"qkey": q["qkey"], "attempts": 0, "error": None, "results": []}
        t = time.time()
        for _ in range(1 + common.RETRIES):
            if a.budget is not None and spent + cost(meter.calls) >= a.budget:
                sys.exit(journal.BUDGET_EXIT)
            rec["attempts"] += 1
            rec["error"] = None
            try:
                res = m.search(q["query"], top_k=common.TOP_K, filters={"user_id": common.USER_ID}, explain=True)
                rec["results"] = [{"id": r["id"], "turns": [r["metadata"]["turn"]], "score": r.get("score"), "legs": {
                    "dense": r["score_details"]["semantic_score"], "lexical": r["score_details"]["bm25_score"],
                    "entity": r["score_details"]["entity_boost"]}} for r in res["results"]]
            except Exception as e:
                rec["error"] = type(e).__name__
            if rec["results"]:
                break
        rec["ms"] = round((time.time() - t) * 1000, 1)
        rec["calls"] = meter.take()
        spent += cost(rec["calls"])
        rec["ranked_turns"] = common.ranked_turns(rec["results"])
        out_q.append(rec)
    if sorted(str(p.id) for p in points(m.vector_store)) != before:
        sys.exit("search changed the store")
    journal.write_atomic(a.out, json.dumps({"arm": a.arm, "queries": out_q, "config": effective_config(m, a.arm),
                                            "warnings": warnings.count, "other_hosts": meter.other_hosts}))


def cmd_config(a, meter):
    """The effective configuration of an empty store, read before anything is ingested. No provider request."""
    store = Path(a.store)
    store.mkdir(parents=True, exist_ok=True)
    m, _ = new_memory(a.arm, store)
    journal.write_atomic(a.out, json.dumps({"config": effective_config(m, a.arm)}))


def main():
    p = argparse.ArgumentParser()
    p.add_argument("cmd", choices=["ingest", "search", "config"])
    p.add_argument("--arm", required=True, choices=["M0", "MN"])
    p.add_argument("--store", required=True)
    p.add_argument("--turns")
    p.add_argument("--queries")
    p.add_argument("--out", required=True)
    p.add_argument("--budget", type=float)
    p.add_argument("--journal")
    p.add_argument("--calls")
    p.add_argument("--chars-per-token", type=float, default=4.0)
    a = p.parse_args()
    meter = Meter(a.calls).install()
    {"ingest": cmd_ingest, "search": cmd_search, "config": cmd_config}[a.cmd](a, meter)


if __name__ == "__main__":
    main()
