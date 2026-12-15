"""B and C store inputs of the BEAM confirmation study (PROTOCOL.md §2 canonical stream, §3 arms, §4 origin
coordinates). Pure functions plus a writer.

  write_store(root, conv_key, stream, arm_store, seed) -> dict
      root/stores/<store key>/ws/corpus/<file key>.md and root/stores/<store key>/store.json
      (store key, arm store, file order). Nothing in the store carries a message id, an `index`, a
      question type, a time anchor, a conversation id, a split or a gold id.
  scorer_table(...) -> dict
      Kept OUTSIDE the stores (root/scorer/<store key>.json): message position -> (message id, role,
      eligible content and its length, redaction count), file layouts (message -> offset of its eligible
      content in the file's eligible text, §12 Amendment 1) and the gold of every question. Only the scorer
      reads it; it holds BEAM text and never enters git.
  query_inputs(...) -> list[dict]
      The search side: one opaque question key and the question text; nothing else.
"""
from __future__ import annotations

import hashlib
import json
from pathlib import Path

import beam_core as bc


def sha256(b: bytes | str) -> str:
    if isinstance(b, str):
        b = b.encode("utf-8")
    return hashlib.sha256(b).hexdigest()


def store_key(seed: str, conv_key: str, arm_store: str) -> str:
    return bc.opaque_key(seed, "store", conv_key, arm_store)


def build_store(stream: bc.Stream, arm_store: str, seed: str, conv_key: str) -> dict:
    """In-memory store input: {store_key, arm_store, files: [{key, text, layout}]}."""
    sk = store_key(seed, conv_key, arm_store)
    return {"store_key": sk, "arm_store": arm_store, "files": bc.files_for(stream, arm_store, seed, sk)}


def ingest_bytes(store: dict) -> bytes:
    """Everything the ingest receives, serialized: file names in order and their bytes. G0 (b) compares
    this across perturbations of the non-ingested fields."""
    parts = [json.dumps({"store_key": store["store_key"], "order": [f["key"] for f in store["files"]]}, sort_keys=True)]
    for f in store["files"]:
        parts.append(f"corpus/{f['key']}.md\x00{f['text']}")
    return "\x1e".join(parts).encode("utf-8")


def write_store(root: Path, store: dict) -> Path:
    d = Path(root) / "stores" / store["store_key"]
    corpus = d / "ws" / "corpus"
    if d.exists():
        raise FileExistsError(f"store dir exists: {d}")
    corpus.mkdir(parents=True)
    for f in store["files"]:
        (corpus / f"{f['key']}.md").write_text(f["text"], encoding="utf-8", newline="")
    meta = {"store_key": store["store_key"], "arm_store": store["arm_store"], "order": [f["key"] for f in store["files"]],
            "ingest_sha256": sha256(ingest_bytes(store))}
    (d / "store.json").write_text(json.dumps(meta, indent=1, sort_keys=True) + "\n")
    return d


def scorer_table(stream: bc.Stream, store: dict, questions: list[dict]) -> dict:
    """questions: [{qkey, qid, split, type, gold_pos}] (eligible ones)."""
    msgs = [{"pos": m.pos, "msg_id": m.msg_id, "role": m.role, "length": len(m.content), "content": m.content,
             "content_sha256": sha256(m.content), "redactions": m.redactions} for m in stream.messages]
    files = [{"key": f["key"], "text_sha256": sha256(f["text"]), "text_length": len(f["text"]),
              "eligible_text_sha256": sha256(f["eligible_text"]), "layout": f["layout"]}
             for f in store["files"]]
    t = {"store_key": store["store_key"], "arm_store": store["arm_store"], "messages": msgs, "files": files,
         "questions": questions}
    t["sha256"] = sha256(json.dumps(t, sort_keys=True))
    return t


def eligible_file_text(table: dict, f: dict) -> str:
    """Rebuilds a file's eligible text (the layout over the redacted contents) from the scorer table and
    checks it against the recorded sha256 and offsets."""
    by_pos = {m["pos"]: m for m in table["messages"]}
    parts, off = [], 0
    for l in f["layout"]:
        m = by_pos[l["pos"]]
        if l["start"] != off + len(m["role"]) + 2 or l["length"] != len(m["content"]):
            raise ValueError(f"layout of file {f['key']} does not match the table")
        ln = f"{m['role']}: {m['content']}"
        parts.append(ln)
        off += len(ln) + 1
    text = "\n".join(parts) + "\n"
    if sha256(text) != f["eligible_text_sha256"]:
        raise ValueError(f"eligible text of file {f['key']} does not match its sha256")
    return text


def query_inputs(questions: list[dict], texts: dict[str, str]) -> list[dict]:
    """The only thing a search receives besides the opaque store: question key and text."""
    return [{"qkey": q["qkey"], "query": texts[q["qid"]]} for q in questions]


def qkey(seed: str, qid: str) -> str:
    return bc.opaque_key(seed, "question", qid)
