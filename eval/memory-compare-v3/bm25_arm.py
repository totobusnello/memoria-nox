#!/usr/bin/env python3
"""Arm B of protocol v3: plain BM25, descriptive. rank-bm25 BM25Okapi at its defaults (k1 1.5, b 0.75, epsilon
0.25). The library has no tokenizer: lower case and runs of word characters, no stemming, no stopword list.
A result is a turn that shares at least one token with the query; ties go to the earlier turn. No network.

  ingest --store DIR --docs FILE --out FILE      FILE: [document string per turn]
  search --store DIR --queries FILE --out FILE"""
import argparse
import json
import re
import time
from importlib import metadata
from pathlib import Path

from rank_bm25 import BM25Okapi

import common
import journal


def tokens(text: str) -> list:
    return re.findall(r"\w+", text.lower())


def rank(docs: list, query: str) -> tuple:
    """([(turn, score)] best first, at most TOP_K; the index)."""
    corpus = [tokens(d) for d in docs]
    index = BM25Okapi(corpus)
    wanted = tokens(query)
    scores = index.get_scores(wanted)
    hits = [i for i, doc in enumerate(corpus) if set(wanted) & set(doc)]
    return [(i, float(scores[i])) for i in sorted(hits, key=lambda i: (-scores[i], i))[: common.TOP_K]], index


def config() -> dict:
    index = BM25Okapi([["x"]])
    return {"arm": "B", "library": f"rank-bm25 {metadata.version('rank-bm25')}", "class": "BM25Okapi", "k1": index.k1,
            "b": index.b, "epsilon": index.epsilon, "tokenizer": r"lower case, \w+", "stemming": None,
            "stopwords": None, "top_k": common.TOP_K}


def main():
    p = argparse.ArgumentParser()
    p.add_argument("cmd", choices=["ingest", "search"])
    for name in ("store", "out"):
        p.add_argument(f"--{name}", required=True, type=Path)
    p.add_argument("--docs", type=Path)
    p.add_argument("--queries", type=Path)
    a = p.parse_args()
    if a.cmd == "ingest":  # nothing is paid for, so a resumed ingestion simply starts over
        docs = json.loads(a.docs.read_text())
        a.store.mkdir(parents=True, exist_ok=True)
        journal.write_atomic(a.store / "docs.json", json.dumps(docs))
        out = {"arm": "B", "turns": len(docs), "per_turn": [{"turn": i} for i in range(len(docs))],
               "store": {"records": len(docs), "turns_with_record": len(docs)}, "config": config()}
    else:
        docs = json.loads((a.store / "docs.json").read_text())
        queries = []
        for q in json.loads(a.queries.read_text()):
            start = time.time()  # the index is built at each search: its time is included
            results = [{"turns": [i], "score": s, "legs": {"lexical": s}} for i, s in rank(docs, q["query"])[0]]
            queries.append({"qkey": q["qkey"], "attempts": 1, "error": None, "results": results,
                            "ms": round((time.time() - start) * 1000, 1)})
        out = {"arm": "B", "queries": queries, "config": config()}
    journal.write_atomic(a.out, json.dumps(out))


if __name__ == "__main__":
    main()
