#!/usr/bin/env python3
"""Post-hoc additions to protocol v2 (protocol §12.3, 2026-12-02), asked for by two reviewing voices.

1. Exploratory contrasts M0 − N-prod and M0 − N-core, with the frozen analysis code of
   `eval/q4-comparison/rc5/analyze.py` (same population, cluster bootstrap, seed and resamples).
2. nDCG@10 by question category for the protocol v2 union arms (the observation under protocol §10
   promised the effect of run-clock dating "by question category"; the category labels are the
   harness's, as in Table 10).
3. nox-mem's ingest provider spend, estimated exactly as the run's spend ledger estimates Mem0's
   embedding spend (`mem0_arm.py: doc_cost`, characters / 4 x US$0.15 per million tokens): the
   N-prod package embeds each chunk's `chunk_text` once (`dist/ingest.js` calls
   `embedDocument(row.chunk_text)`), and no other model is called on that path.

  python3 paper/measurement/rc5-posthoc.py <queries-rc4-all.jsonl> <runs dir> <out.json>

<runs dir> holds the per-query outputs backed up from the research host (rc5-search/, nprod/,
Ncore-union.json). The N-prod character count was read on 2026-12-02 from the N-prod store on the
research host (`SELECT COUNT(*), SUM(LENGTH(chunk_text)) FROM chunks`), store sha256 below.
"""
import collections
import hashlib
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "eval/q4-comparison"))
from rc5.analyze import bootstrap_diff, means, per_query  # noqa: E402

PRICE_EMB_GEMINI, CHARS_PER_TOKEN = 0.15e-6, 4.0  # as in rc5/mem0_arm.py
NPROD_STORE = {"chunks": 10536, "chars_embedded": 14135911, "vectors": 10536,
               "store_sha256": "710520ebcbac9d040dcc73965d861dce97ecd2d83c9b05cbc71346504a9374f1",
               "read": "2026-12-02"}
M0_EMB_CHARS = 14139763  # sum of emb_chars over the 6,830 documents of runs/M0/ingest.jsonl, read 2026-12-02

qpath, runs, out = Path(sys.argv[1]), Path(sys.argv[2]), Path(sys.argv[3])
qs = [json.loads(l) for l in qpath.open() if l.strip()]
pop = {q["question_id"]: q for q in qs if q["gold_chunk_ids"]}
files = {"M0": runs / "rc5-search/M0.json", "M1": runs / "rc5-search/M1.json",
         "M-default": runs / "rc5-search/Mdefault.json", "N-core": runs / "Ncore-union.json",
         "N-prod": runs / "nprod/Nprod.json"}
pq = {a: per_query(json.loads(p.read_text()), pop) for a, p in files.items()}
report = {"what": "protocol v2 post-hoc additions (§12.3), exploratory", "queries_sha256":
          hashlib.sha256(qpath.read_bytes()).hexdigest(),
          "inputs_sha256": {a: hashlib.sha256(p.read_bytes()).hexdigest() for a, p in files.items()},
          "contrasts_exploratory": {}, "by_category": {}, "ingest_spend_estimate": {}}
for x, y in (("M0", "N-prod"), ("M0", "N-core")):
    report["contrasts_exploratory"][f"{x} - {y}"] = bootstrap_diff(pq[x], pq[y], pop)

# LoCoMo buckets from the native label with the corrected map (ledger D30, as in
# recompute-sep-categories.py); the query file's category_name for LoCoMo uses the old, permuted map.
DECLARED_MAP = {1: "multi-hop", 2: "temporal", 3: "open-domain", 4: "single-hop", 5: "adversarial"}
def bucket(q):
    return DECLARED_MAP[int(q["category_native"])] if q["dataset"] == "locomo" else q.get("category_name")
cats = collections.Counter(bucket(q) for q in pop.values())
for arm, d in pq.items():
    report["by_category"][arm] = {}
    for c in sorted(cats):
        ids = [k for k, q in pop.items() if bucket(q) == c]
        report["by_category"][arm][c] = {"n": len(ids), "ndcg10": round(sum(d[k]["primary"] for k in ids) / len(ids), 4)}

for name, chars in (("N-prod", NPROD_STORE["chars_embedded"]), ("M0", M0_EMB_CHARS)):
    report["ingest_spend_estimate"][name] = {"chars_embedded": chars,
                                             "usd": round(chars / CHARS_PER_TOKEN * PRICE_EMB_GEMINI, 4)}
report["ingest_spend_estimate"]["N-prod_store"] = NPROD_STORE
# gate: N-core is the rc4 nox-mem output, so its buckets must reproduce Table 10's nox-mem column
TABLE10_NOX = {"single-hop": 0.5922, "multi-hop": 0.3641, "temporal": 0.5502, "adversarial": 0.4370,
               "open-domain": 0.2592}
bad = {c: report["by_category"]["N-core"][c]["ndcg10"] for c, v in TABLE10_NOX.items()
       if report["by_category"]["N-core"][c]["ndcg10"] != v}
if bad:
    sys.exit(f"N-core does not reproduce Table 10: {bad}")
report["gate_table10_reproduced"] = True
out.write_text(json.dumps(report, indent=1) + "\n")
c = report["contrasts_exploratory"]
print("M0 - N-prod", c["M0 - N-prod"]["overall"], "| M0 - N-core", c["M0 - N-core"]["overall"])
print("spend", {k: v.get("usd") for k, v in report["ingest_spend_estimate"].items()})
for arm in pq:
    print(arm, {k: v["ndcg10"] for k, v in report["by_category"][arm].items()})
