"""Part B, descriptive extras (added after the first pass, labelled as such in the audit):
who fills the 4,000-character budget, top-10 composition by kind, and agreement between the limit=10 list and the
first ten of the limit=100 list.
Usage: python3 -I analyze_extra.py <private-per-entry.json> <out-k10.json> <out-k100.json> <census.tsv> <agg-extra.json>"""
import collections, json, statistics, sys

priv_p, k10_p, k100_p, census_p, out = sys.argv[1:6]
priv = json.load(open(priv_p))
k10 = {r["query_id"]: r for r in json.load(open(k10_p))["rows"]}
k100 = {r["query_id"]: r for r in json.load(open(k100_p))["rows"]}
census = {}
with open(census_p) as f:
    next(f)
    for ln in f:
        cid, kind, sec, n, items, *_ = ln.rstrip("\n").split("\t")
        census[int(cid)] = (kind, int(n), int(items) >= 3)
med = lambda xs: round(statistics.median(xs), 1) if xs else None
qs = [q for q in priv["queries"] if not q.get("skipped")]
ents = priv["entries"]
res = {}

# 1. budget failures: what sits above the gold
bf = []
for q in qs:
    if q["outcome"] != "budget_failure":
        continue
    e = [x for x in ents if x["query_id"] == q["query_id"] and x["rank10"]]
    best = min(e, key=lambda x: x["rank10"])
    above = k10[q["query_id"]]["ranked"][:best["rank10"] - 1]
    bf.append({"query_id": q["query_id"], "gold_rank10": best["rank10"], "gold_kind": best["kind"],
               "gold_multi": best["multi_item"], "chars_before_gold": best["chunk_start_in_context"],
               "anchor_offset_in_chunk": best["anchor_offset_in_chunk"],
               "n_above": len(above), "above_multi": sum(census[i][2] for i in above),
               "above_len_median": med([census[i][1] for i in above]),
               "above_kinds": dict(collections.Counter(census[i][0] for i in above))})
res["budget_failures"] = bf
allabove = collections.Counter()
for b in bf:
    allabove.update(b["above_kinds"])
res["budget_failures_summary"] = {
    "n": len(bf), "gold_rank10_median": med([b["gold_rank10"] for b in bf]),
    "chars_before_gold_median": med([b["chars_before_gold"] for b in bf]),
    "chunks_above_total": sum(b["n_above"] for b in bf),
    "chunks_above_multi_item": sum(b["above_multi"] for b in bf),
    "chunks_above_len_median": med([census[i][1] for b in bf
                                    for i in k10[b["query_id"]]["ranked"][:b["gold_rank10"] - 1]]),
    "chunks_above_by_kind": dict(allabove.most_common()),
    "gold_anchor_past_4000_because_inside_chunk": sum(
        1 for b in bf if b["chars_before_gold"] < 4000)}

# 2. top-10 composition (limit=10 run), all scored queries
slots = [(census[i][0], census[i][1], census[i][2], pos) for q in qs
         for pos, i in enumerate(k10[q["query_id"]]["ranked"][:10])]
comp = {}
for kind in sorted({s[0] for s in slots}):
    sub = [s for s in slots if s[0] == kind]
    comp[kind] = {"slots": len(sub), "share_of_slots": round(len(sub) / len(slots), 4),
                  "len_median": med([s[1] for s in sub]), "multi_item_share": round(sum(s[2] for s in sub) / len(sub), 4)}
res["top10_composition"] = {"slots": len(slots), "by_kind": comp}
# characters of the first 4,000 by kind
first4k = collections.Counter()
for q in qs:
    pos = 0
    for i in k10[q["query_id"]]["ranked"][:10]:
        if pos >= 4000:
            break
        take = min(census[i][1], 4000 - pos)
        first4k[census[i][0]] += take
        pos += census[i][1] + 2
tot = sum(first4k.values())
res["first_4000_chars_by_kind"] = {k: round(v / tot, 4) for k, v in first4k.most_common()}

# 3. limit=10 list against the first ten of the limit=100 list
ov = []
for q in qs:
    a = k10[q["query_id"]]["ranked"][:10]
    b = k100[q["query_id"]]["ranked"][:10]
    ov.append(len(set(a) & set(b)) / max(1, len(a)))
res["k10_vs_k100_top10_overlap"] = {"mean": round(sum(ov) / len(ov), 4), "median": med(ov),
                                     "min": min(ov), "max": max(ov)}
beyond = [x for x in ents if x["outcome"] == "ranking_beyond_10"]
res["ranking_beyond_10_entries"] = {
    "n": len(beyond), "rank100_values": sorted(x["rank100"] for x in beyond),
    "rank100_le_10": sum(1 for x in beyond if x["rank100"] <= 10),
    "query_ids": sorted({x["query_id"] for x in beyond})}
# gold found in the first ten of limit=100 versus the limit=10 list (entry level)
res["gold_entries_in_top10"] = {
    "limit10": sum(1 for x in ents if x["rank10"]),
    "limit100_first10": sum(1 for x in ents if x["rank100"] and x["rank100"] <= 10),
    "limit100_any": sum(1 for x in ents if x["rank100"]), "entries": len(ents)}
json.dump(res, open(out, "w"), indent=1)
print(json.dumps(res["budget_failures_summary"]))
print(json.dumps(res["k10_vs_k100_top10_overlap"]), json.dumps(res["ranking_beyond_10_entries"]),
      json.dumps(res["gold_entries_in_top10"]))
print(json.dumps(res["first_4000_chars_by_kind"]))
