"""resolved-map.json for run-gold-eval-v3.mjs: query_id -> union of resolved ids of its gold entries,
for status accepted / accepted_marginal, fatal states excluded.
Usage: python3 -I build_map.py <ruler.jsonl> <resolve.json> <out.json>"""
import json, sys

ruler, resolve_p, out = sys.argv[1:4]
rows = [json.loads(l) for l in open(ruler, encoding="utf-8") if l.strip()]
status = {r["query_id"]: r["status"] for r in rows}
FATAL = {"unresolved", "ambiguous"}
m = {}
for e in json.load(open(resolve_p))["entries"]:
    if status.get(e["query_id"]) not in ("accepted", "accepted_marginal") or e["state"] in FATAL:
        continue
    ids = m.setdefault(str(e["query_id"]), [])
    for i in e["resolved_ids"]:
        if i not in ids:
            ids.append(i)
json.dump(m, open(out, "w"))
print(f"{len(m)} queries, {sum(len(v) for v in m.values())} gold ids -> {out}")
