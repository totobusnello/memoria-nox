"""M1 diagnostics + 60-record audit draw (protocol v2 §6). Read-only on the M1 store.

Usage: python rc5-m1-diagnostics.py <runs dir> <corpus cache dir> <eval/q4-comparison of commit 242ee88>
Run with the venv of the M1 arm (qdrant-client). Writes <runs>/M1-diagnostics.json and M1-audit-sample.json.
The sample is drawn by rc5/analyze.py:audit_sample (rule frozen at 242ee88, seed 42)."""
import json, sys, collections, statistics
sys.path.insert(0, sys.argv[3])
from rc5.analyze import audit_sample
from qdrant_client import QdrantClient
R, DATA = sys.argv[1], sys.argv[2]
docs = {}
for n in ("locomo.jsonl", "longmemeval.jsonl"):
    for l in open(f"{DATA}/{n}"):
        if l.strip():
            d = json.loads(l); docs[d["id"]] = d
log = [json.loads(l) for l in open(f"{R}/M1/ingest.jsonl")]
log = [r for r in log if "chunk_id" in r]
cl = QdrantClient(path=f"{R}/M1/qdrant")
cols = [c.name for c in cl.get_collections().collections]
col = [c for c in cols if "m1" in c.lower() and "s" not in c.lower().replace("rc5","")] or cols
col = col[0]
pts, off = [], None
while True:
    b, off = cl.scroll(col, limit=2048, offset=off, with_payload=True, with_vectors=False)
    pts += b
    if off is None: break
points = [{"id": str(p.id), "chunk_id": (p.payload or {}).get("chunk_id"), "data": (p.payload or {}).get("data"),
           "hash": (p.payload or {}).get("hash")} for p in pts]
out = {"collection": col, "collections": cols, "n_points": len(points)}
per = collections.Counter(p["chunk_id"] for p in points)
# latest log line per chunk_id
last = {}
for r in sorted(log, key=lambda r: r["i"]): last[r["chunk_id"]] = r
out["docs_logged"] = len(last)
zero = [c for c in last if per.get(c, 0) == 0]
out["docs_zero_records_in_store"] = len(zero)
out["docs_zero_by_dataset"] = dict(collections.Counter(last[c]["dataset"] for c in zero))
out["docs_total_by_dataset"] = dict(collections.Counter(r["dataset"] for r in last.values()))
# facts per doc by length
bins = [(0, 200), (200, 500), (500, 1000), (1000, 3000), (3000, 10**9)]
fb = {}
for lo, hi in bins:
    cs = [c for c, r in last.items() if lo <= r["chars"] < hi]
    if cs:
        v = [per.get(c, 0) for c in cs]
        fb[f"{lo}-{hi if hi < 10**9 else 'inf'}"] = {"n_docs": len(cs), "mean_facts": round(statistics.mean(v), 2),
                                                    "zero_share": round(sum(1 for x in v if x == 0) / len(v), 3)}
out["facts_per_doc_by_length"] = fb
# hash duplicates in store
hc = collections.Counter(p["hash"] for p in points if p["hash"])
out["hash_values_shared_by_2plus_points"] = sum(1 for v in hc.values() if v > 1)
out["points_without_chunk_id"] = sum(1 for p in points if not p["chunk_id"])
# LLM errors / truncations
fin = collections.Counter(c.get("finish") for r in log for c in r.get("llm", []))
out["llm_finish_reasons"] = dict(fin)
out["docs_with_llm_errors"] = sum(1 for r in last.values() if r.get("llm_errors"))
out["docs_with_error"] = sum(1 for r in last.values() if r.get("error"))
out["docs_with_truncation"] = sum(1 for r in last.values() if any(c.get("finish") == "length" for c in r.get("llm", [])))
# coverage ceiling
qs = [json.loads(l) for l in open(f"{DATA}/queries-rc4-all.jsonl") if l.strip()]
cov = collections.defaultdict(list)
for q in qs:
    g = q["gold_chunk_ids"]
    g = g if isinstance(g, list) else json.loads(g)
    if g:
        cov[q["dataset"]].append(sum(1 for c in g if per.get(c, 0) > 0) / len(g))
out["gold_coverage_mean"] = {k: round(statistics.mean(v), 4) for k, v in cov.items()}
out["queries_with_no_gold_covered"] = {k: sum(1 for x in v if x == 0) for k, v in cov.items()}
out["queries_fully_covered"] = {k: sum(1 for x in v if x == 1) for k, v in cov.items()}
# audit draw
ids = audit_sample(list(last.values()), points)
byid = {p["id"]: p for p in points}
aud = []
for j, i in enumerate(ids):
    p = byid[i]; d = docs[p["chunk_id"]]
    aud.append({"n": j + 1, "id": i, "chunk_id": p["chunk_id"], "dataset": d["dataset"], "fact": p["data"], "source": d["text"]})
json.dump(aud, open(f"{R}/M1-audit-sample.json", "w"), indent=1)
json.dump(out, open(f"{R}/M1-diagnostics.json", "w"), indent=1)
print(json.dumps(out, indent=1))
