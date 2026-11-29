#!/usr/bin/env python3
"""Re-analysis for the IP&M revision (IPM-D-26-10125, 2026-11-29): no new run, only existing outputs.

Question. The canonical run (2026-06-15) scored 100 queries per dataset under native embedders and
reported Mem0 ahead of nox-mem on LoCoMo. Its query files and per-query outputs were not retained
(they lived on the run's pod), so that sample cannot be rescored. What can be asked is whether a
100-query sample, by itself, could produce Mem0 ahead under the configuration of the matched-embedder
run (rc4, 2026-06-29), which kept per-query outputs for all 2,482 queries.

Method. Per-query nDCG@10 is computed exactly as `aggregate.py` does (`score_system`): queries with an
error or with no gold are skipped, retrieved ids are `results[*].id`, k = 10. The full-set means are
recomputed and must equal the published ones (the script exits 1 otherwise). Then, per dataset,
SUBSETS random subsets of 100 queries are drawn without replacement (random.Random(SEED).sample) from
the queries scored by both systems, and for each subset the difference of means nox-mem minus Mem0 is
recorded.

It also records corpus and query-set counts for the manuscript's data section, from the cached
corpus and query files.

Inputs are the rc4 outputs listed in eval/q4-comparison/MANIFESTO-LASTRO.json (not versioned: they
are lastro). Their sha256 is checked against the manifest before anything is computed.

  python3 eval/q4-comparison/scripts/revision_reanalysis.py --data-root <clone holding output/ and cache/>
  python3 eval/q4-comparison/scripts/revision_reanalysis.py --data-root <...> --check   # exit 1 if it would change
"""
import argparse
import collections
import hashlib
import importlib.util
import json
import pathlib
import random
import sys

HERE = pathlib.Path(__file__).resolve().parent
Q4 = HERE.parent
ROOT = Q4.parents[1]
OUT = ROOT / "paper" / "publication" / "ipm" / "data" / "revision-reanalysis-2026-11-29.json"

SEED = 42
SUBSETS = 10_000
SUBSET_N = 100
K = 10
# published full-set means (manuscript Section 4.5; technical report Section 6.3.2), 4 decimals
PUBLISHED = {
    ("nox_mem", "locomo"): "0.4952", ("nox_mem", "longmemeval"): "0.5255",
    ("mem0", "locomo"): "0.4407", ("mem0", "longmemeval"): "0.4030",
}


def sha256(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


def load_aggregate():
    spec = importlib.util.spec_from_file_location("aggregate", Q4 / "aggregate.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def per_query(agg, payload):
    """{question_id: (dataset, ndcg@10)} with the same skips and id extraction as score_system."""
    out = {}
    for q in payload.get("queries") or []:
        if q.get("error"):
            continue
        gold = set(q.get("gold_chunk_ids") or [])
        if not gold:
            continue
        retrieved = [str(r.get("id") or "") for r in (q.get("results") or [])]
        out[q["question_id"]] = (q["dataset"], agg.ndcg_at_k(retrieved, gold, K))
    return out


def pct(sorted_vals, p):
    return sorted_vals[min(len(sorted_vals) - 1, int(p * len(sorted_vals)))]


def jsonl(path):
    with open(path) as f:
        return [json.loads(line) for line in f if line.strip()]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--data-root", required=True, type=pathlib.Path,
                    help="repo clone that holds the unversioned eval/q4-comparison/{output,cache}")
    ap.add_argument("--check", action="store_true")
    a = ap.parse_args()
    data = a.data_root.resolve() / "eval" / "q4-comparison"

    manifest = json.loads((Q4 / "MANIFESTO-LASTRO.json").read_text())["artefatos"]
    inputs = {}
    for sysname in ("nox_mem", "mem0"):
        rel = f"eval/q4-comparison/output/rc4/{sysname}.json"
        got = sha256(data / "output" / "rc4" / f"{sysname}.json")
        want = manifest[rel]["sha256"]
        if got != want:
            sys.exit(f"{rel}: sha256 {got} differs from the lastro manifest {want}")
        inputs[rel] = got

    agg = load_aggregate()
    pq = {s: per_query(agg, json.loads((data / "output" / "rc4" / f"{s}.json").read_text()))
          for s in ("nox_mem", "mem0")}

    result = {}
    for ds in ("locomo", "longmemeval"):
        ids = sorted(i for i in pq["nox_mem"] if pq["nox_mem"][i][0] == ds and i in pq["mem0"])
        full = {}
        for s in ("nox_mem", "mem0"):
            mean = sum(pq[s][i][1] for i in ids) / len(ids)
            full[s] = f"{mean:.4f}"
            if full[s] != PUBLISHED[(s, ds)]:
                sys.exit(f"{s}/{ds}: recomputed {full[s]} != published {PUBLISHED[(s, ds)]}; scorer drift")
        rng = random.Random(SEED)
        diffs, mem0_ahead = [], 0
        for _ in range(SUBSETS):
            sub = rng.sample(ids, SUBSET_N)
            dn = sum(pq["nox_mem"][i][1] for i in sub) / SUBSET_N
            dm = sum(pq["mem0"][i][1] for i in sub) / SUBSET_N
            diffs.append(dn - dm)
            mem0_ahead += dm > dn
        diffs.sort()
        result[ds] = {
            "n_scored_both": len(ids),
            "full_set_ndcg10": full,
            "subsets_mem0_ahead": mem0_ahead,
            "subsets_mem0_ahead_pct": f"{100 * mem0_ahead / SUBSETS:.1f}%",
            "diff_nox_minus_mem0_p2_5": f"{pct(diffs, 0.025):.4f}",
            "diff_nox_minus_mem0_median": f"{pct(diffs, 0.5):.4f}",
            "diff_nox_minus_mem0_p97_5": f"{pct(diffs, 0.975):.4f}",
        }

    # corpus and query-set counts for the data section
    cache = data / "cache"
    corpus = {}
    for ds in ("locomo", "longmemeval"):
        rows = jsonl(cache / f"{ds}.jsonl")
        corpus[ds] = {"rows": len(rows), "distinct_ids": len({r["id"] for r in rows}),
                      "sha256": sha256(cache / f"{ds}.jsonl")}
    raw_locomo = json.loads((cache / "raw" / "locomo10.json").read_text())
    raw_lme = json.loads((cache / "raw" / "longmemeval_oracle.json").read_text())
    queries = {}
    for ds in ("locomo", "longmemeval"):
        rows = jsonl(cache / f"queries-{ds}-categorized.jsonl")
        queries[ds] = {"n": len(rows),
                       "native_categories": dict(collections.Counter(r["category_native"] for r in rows))}
    queries["locomo"]["raw_qa"] = sum(len(c["qa"]) for c in raw_locomo)
    queries["locomo"]["conversations"] = len(raw_locomo)
    queries["longmemeval"]["raw_questions"] = len(raw_lme)
    queries["longmemeval"]["split"] = "longmemeval_oracle"

    # the manuscript prints counts with a thousands separator, and the provenance gate matches the
    # printed form verbatim, so the artifact carries that form next to the raw integers
    display = {
        "locomo_corpus_rows": f"{corpus['locomo']['rows']:,}",
        "longmemeval_corpus_rows": f"{corpus['longmemeval']['rows']:,}",
        "longmemeval_distinct_ids": f"{corpus['longmemeval']['distinct_ids']:,}",
        "locomo_raw_qa": f"{queries['locomo']['raw_qa']:,}",
        "locomo_queries": f"{queries['locomo']['n']:,}",
        "subsets": f"{SUBSETS:,}",
    }

    out = {
        "display": display,
        "what": "IP&M revision re-analysis of existing outputs; no new run",
        "script": "eval/q4-comparison/scripts/revision_reanalysis.py",
        "seed": SEED, "subsets": SUBSETS, "subset_n": SUBSET_N, "k": K,
        "inputs_sha256": inputs,
        "matched_run_subsampling": result,
        "corpus": corpus,
        "queries": queries,
        "not_shown": ("the canonical run's own 100-query samples are not retained; this does not "
                      "separate sample from configuration in that run"),
    }
    new = json.dumps(out, indent=1, ensure_ascii=False, sort_keys=True) + "\n"
    if a.check:
        if not OUT.exists() or OUT.read_text() != new:
            sys.exit(f"{OUT.relative_to(ROOT)} is stale; rerun without --check")
        print("ok")
        return
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(new)
    print(f"wrote {OUT.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
