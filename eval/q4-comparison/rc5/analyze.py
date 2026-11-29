#!/usr/bin/env python3
"""Frozen analysis of protocol v2 §6. The only code that produces reported numbers for these runs.

  python3 rc5/analyze.py --queries cache/queries-rc4-all.jsonl --arm M0=out/M0.json --arm M0-off=... \
      [--scoped-arm M1s=... ...] --out report.json

Per arm and per query, nDCG@10 is computed with aggregate.ndcg_at_k (a repeated id counted once, at
its first rank, no re-fill). Primary: native top 10, every eligible query of the arm's population in
the denominator, a technical failure (error or missing query) counted as 0. Sensitivities: failures
excluded; document view (top-`fetch` list collapsed to first occurrences, re-filled to 10).
Paired contrasts by query id with identical gold; 95% intervals by cluster bootstrap (LoCoMo:
conversation; LongMemEval: question), 10,000 resamples, seed 42, within dataset; overall = query-
weighted mean of the two datasets (LoCoMo ~80%), resampled jointly. Leave-one-conversation-out for
LoCoMo. A 95% interval that includes 0 is labelled "no difference shown".
"""
from __future__ import annotations

import argparse
import importlib.util
import json
import random
from collections import defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
Q4 = HERE.parent
_spec = importlib.util.spec_from_file_location("aggregate", Q4 / "aggregate.py")
agg = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(agg)

K = 10
SEED = 42
B = 10_000
CONTRASTS = [("M0", "M0-off"), ("M1", "M0"), ("M1", "N-core"), ("N-prod", "N-core"), ("M1", "N-prod"),
             ("M-default", "N-prod")]
SCOPED_CONTRASTS = [("M1s", "N-core-s"), ("M1s", "N-prod-s"), ("N-prod-s", "N-core-s")]


def cluster_of(q: dict) -> str:
    return q["question_id"].split("::")[0] if q["dataset"] == "locomo" else q["question_id"]


def doc_view(results: list[dict]) -> list[str]:
    seen, out = set(), []
    for r in results:
        if r["id"] not in seen:
            seen.add(r["id"])
            out.append(r["id"])
        if len(out) == K:
            break
    return out


def per_query(arm_json: dict, population: dict) -> dict:
    """{qid: {"primary": float, "failed": bool, "doc": float|None}} over the whole population."""
    got = {q["question_id"]: q for q in arm_json["queries"]}
    out = {}
    for qid, q in population.items():
        gold = set(q["gold_chunk_ids"])
        r = got.get(qid)
        if r is None or r.get("error"):
            out[qid] = {"primary": 0.0, "failed": True, "doc": 0.0 if r is None or "results_fetch" not in r else None}
            continue
        ids = [str(x["id"]) for x in r.get("results", [])]
        rec = {"primary": agg.ndcg_at_k(ids, gold, K), "failed": False, "doc": None,
               "distinct_top10": len(set(ids[:K])), "repeats_top10": len(ids[:K]) - len(set(ids[:K]))}
        if "results_fetch" in r:
            rec["doc"] = agg.ndcg_at_k(doc_view(r["results_fetch"]), gold, K)
        out[qid] = rec
    return out


def means(pq: dict, population: dict, key: str, exclude_failed=False) -> dict:
    by = defaultdict(list)
    for qid, v in pq.items():
        if exclude_failed and v["failed"]:
            continue
        val = v[key]
        if val is None:
            continue
        by[population[qid]["dataset"]].append(val)
        by["overall"].append(val)
    return {k: {"mean": round(sum(v) / len(v), 4), "n": len(v)} for k, v in by.items() if v}


def bootstrap_diff(a: dict, b: dict, population: dict) -> dict:
    qids = [q for q in population if q in a and q in b]
    clusters = defaultdict(lambda: defaultdict(list))  # dataset -> cluster -> [diff]
    for q in qids:
        p = population[q]
        clusters[p["dataset"]][cluster_of(p)].append(a[q]["primary"] - b[q]["primary"])
    point = {}
    for ds, cl in clusters.items():
        v = [d for c in cl.values() for d in c]
        point[ds] = sum(v) / len(v)
    allv = [d for cl in clusters.values() for c in cl.values() for d in c]
    point["overall"] = sum(allv) / len(allv)
    rng = random.Random(SEED)
    draws = defaultdict(list)
    keys = {ds: list(cl.keys()) for ds, cl in clusters.items()}
    for _ in range(B):
        tot_s, tot_n = 0.0, 0
        for ds, cl in clusters.items():
            pick = [cl[rng.choice(keys[ds])] for _ in keys[ds]]
            s = sum(sum(c) for c in pick)
            n = sum(len(c) for c in pick)
            draws[ds].append(s / n)
            tot_s += s
            tot_n += n
        draws["overall"].append(tot_s / tot_n)
    out = {}
    for k, v in draws.items():
        v.sort()
        lo, hi = v[int(0.025 * B)], v[int(0.975 * B) - 1]
        out[k] = {"diff": round(point[k], 4), "ci95": [round(lo, 4), round(hi, 4)],
                  "reading": "no difference shown" if lo <= 0 <= hi else ("first arm higher" if lo > 0 else "second arm higher")}
    loco = clusters.get("locomo", {})
    if loco:
        out["locomo_leave_one_conversation_out"] = {
            c: round(sum(d for cc, ds in loco.items() if cc != c for d in ds) /
                     sum(len(ds) for cc, ds in loco.items() if cc != c), 4) for c in sorted(loco)}
    out["n_pairs"] = len(qids)
    return out


def audit_sample(ingest_log: list[dict], points: list[dict], n_locomo: int = 40, n_lme: int = 20,
                 n_boundary: int = 10, seed: int = SEED) -> list[str]:
    """Fact-to-source audit sample of protocol §6, fixed before the run (rule committed with this file).

    `ingest_log`: the per-document lines of M1's ingest.jsonl (with "i", "chunk_id", "dataset", "conv");
    `points`: every M1 record as {"id": <mem0 id>, "chunk_id": ...}. Boundary documents are those within
    two positions of a change of conversation (LoCoMo) or of dataset in ingestion order; `n_boundary` of
    the LoCoMo quota is drawn from records of those documents, the rest from the other documents of the
    same dataset. Records are sorted by mem0 id before drawing, so the sample does not depend on the
    order Qdrant returns them."""
    order = sorted(ingest_log, key=lambda r: r["i"])
    key = [(r["dataset"], r["conv"] if r["dataset"] == "locomo" else "lme") for r in order]
    boundary = set()
    for j in range(1, len(order)):
        if key[j] != key[j - 1]:
            for k in range(max(0, j - 2), min(len(order), j + 2)):
                boundary.add(order[k]["chunk_id"])
    ds_of = {r["chunk_id"]: r["dataset"] for r in order}
    recs = sorted((p for p in points if p["chunk_id"] in ds_of), key=lambda p: str(p["id"]))
    rng = random.Random(seed)

    def draw(pool, n):
        return [p["id"] for p in rng.sample(pool, min(n, len(pool)))]
    loc_b = [p for p in recs if ds_of[p["chunk_id"]] == "locomo" and p["chunk_id"] in boundary]
    loc_o = [p for p in recs if ds_of[p["chunk_id"]] == "locomo" and p["chunk_id"] not in boundary]
    lme = [p for p in recs if ds_of[p["chunk_id"]] == "longmemeval"]
    return draw(loc_b, n_boundary) + draw(loc_o, n_locomo - n_boundary) + draw(lme, n_lme)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--queries", required=True)
    ap.add_argument("--arm", action="append", default=[], help="NAME=path, union-corpus population")
    ap.add_argument("--scoped-arm", action="append", default=[], help="NAME=path, LoCoMo scoped population")
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    qs = [json.loads(l) for l in open(a.queries) if l.strip()]
    pop_all = {q["question_id"]: {**q, "dataset": q["dataset"]} for q in qs if q["gold_chunk_ids"]}
    pop_loc = {k: v for k, v in pop_all.items() if v["dataset"] == "locomo"}
    report = {"seed": SEED, "bootstrap": B, "k": K, "arms": {}, "contrasts": {}, "scoped": {"arms": {}, "contrasts": {}}}
    pq_all, pq_sc = {}, {}
    for spec, pop, store, rep in ((a.arm, pop_all, pq_all, report["arms"]), (a.scoped_arm, pop_loc, pq_sc, report["scoped"]["arms"])):
        for s in spec:
            name, path = s.split("=", 1)
            j = json.load(open(path))
            pq = per_query(j, pop)
            store[name] = pq
            rep[name] = {"source": path, "meta_commit": j.get("meta", {}).get("commit"),
                         "failures": sum(v["failed"] for v in pq.values()),
                         "primary": means(pq, pop, "primary"),
                         "failures_excluded": means(pq, pop, "primary", exclude_failed=True),
                         "document_view": means(pq, pop, "doc"),
                         "mean_distinct_top10": round(sum(v.get("distinct_top10", 0) for v in pq.values()) / len(pq), 3)}
    for x, y in CONTRASTS:
        if x in pq_all and y in pq_all:
            report["contrasts"][f"{x} - {y}"] = bootstrap_diff(pq_all[x], pq_all[y], pop_all)
    for x, y in SCOPED_CONTRASTS:
        if x in pq_sc and y in pq_sc:
            report["scoped"]["contrasts"][f"{x} - {y}"] = bootstrap_diff(pq_sc[x], pq_sc[y], pop_loc)
    Path(a.out).write_text(json.dumps(report, indent=1))
    print(json.dumps({k: v["primary"] for k, v in report["arms"].items()}, indent=1))


if __name__ == "__main__":
    main()
