"""Part B: classify every scorable ruler query from the harness outputs.
Usage: python3 -I analyze.py <db> <ruler.jsonl> <resolve.json> <out-k10.json> <out-k100.json> <census.tsv>
                              <private-per-entry.json> <agg.json>
Private per-entry output (anchors' positions, ranks) stays on the research host; the aggregate JSON carries only
counts, medians, kinds and query_ids."""
import json, os, re, sqlite3, statistics, sys, unicodedata

(db, ruler, resolve_p, k10_p, k100_p, census_p, priv_out, agg_out) = sys.argv[1:9]
BUDGET = 4000
SEP = "\n\n"
PREFIX = 160  # same as resolve-gold-anchors.py

if not os.path.isfile(db):
    sys.exit(f"no such file: {db}")
con = sqlite3.connect(f"file:{db}?mode=ro&immutable=1", uri=True)
text_of = lambda cid: (con.execute("SELECT chunk_text FROM chunks WHERE id=?", (cid,)).fetchone() or [None])[0]

census = {}
with open(census_p) as f:
    next(f)
    for ln in f:
        cid, kind, sec, n, items, items_all, paras = ln.rstrip("\n").split("\t")
        census[int(cid)] = {"kind": kind, "len": int(n), "items": int(items)}


def norm(s):  # identical to resolve-gold-anchors.py
    s = unicodedata.normalize("NFKD", s or "")
    s = "".join(c for c in s if not unicodedata.combining(c))
    return re.sub(r"\s+", " ", s).strip().lower()


def norm_map(s):
    """norm() with a map from each output char to its raw index."""
    out, idx = [], []
    for i, ch in enumerate(s or ""):
        for c in unicodedata.normalize("NFKD", ch):
            if unicodedata.combining(c):
                continue
            if c.isspace() or re.match(r"\s", c):
                if out and out[-1] != " ":
                    out.append(" "); idx.append(i)
                continue
            for lc in c.lower():
                out.append(lc); idx.append(i)
    while out and out[-1] == " ":
        out.pop(); idx.pop()
    return "".join(out), idx


def anchor_span(chunk_text, anchor):
    nt, idx = norm_map(chunk_text)
    if nt != norm(chunk_text):
        return None, None, "norm_mismatch"
    full = norm(anchor)
    needle = full[:PREFIX]
    p = nt.find(needle)
    if p < 0:
        return None, None, "not_found"
    if nt.startswith(full, p):
        return idx[p], idx[p + len(full) - 1] + 1, "full"
    return idx[p], idx[p + len(needle) - 1] + 1, "prefix_only"


rules = {}
rows_r = [json.loads(l) for l in open(ruler, encoding="utf-8") if l.strip()]
for r in rows_r:
    rules[r["query_id"]] = r
resolve = json.load(open(resolve_p))["entries"]
k10 = {r["query_id"]: r for r in json.load(open(k10_p))["rows"]}
k100 = {r["query_id"]: r for r in json.load(open(k100_p))["rows"]}

# gold entries in ruler order, matched to resolver entries in the same order
res_iter = iter(resolve)
entries = []
for r in rows_r:
    for g in r.get("gold", []):
        e = next(res_iter)
        assert e["query_id"] == r["query_id"] and e["source_file"] == g["source_file"]
        if r["status"] in ("accepted", "accepted_marginal"):
            entries.append({"query_id": r["query_id"], "marginal": r["status"] == "accepted_marginal",
                            "category": r.get("category"), "state": e["state"],
                            "ids": e["resolved_ids"], "anchor": g["anchor"]})

dcg = lambda rels: sum(x / __import__("math").log2(i + 2) for i, x in enumerate(rels))

per_entry, per_query = [], []
qids = sorted({e["query_id"] for e in entries})
for qid in qids:
    ents = [e for e in entries if e["query_id"] == qid]
    want = set(i for e in ents for i in e["ids"])
    r10, r100 = k10.get(qid), k100.get(qid)
    if not want or r10 is None or r10.get("error") or r10.get("skipped"):
        per_query.append({"query_id": qid, "skipped": True}); continue
    ranked10 = r10["ranked"][:10]
    ranked100 = r100["ranked"] if r100 and not r100.get("error") else []
    texts = [text_of(i) or "" for i in ranked10]
    starts, pos = [], 0
    for t in texts:
        starts.append(pos); pos += len(t) + len(SEP)
    rendered_len = max(0, pos - len(SEP))
    fit_full = sum(1 for s, t in zip(starts, texts) if s + len(t) <= BUDGET)
    rels = [1 if i in want else 0 for i in ranked10]
    ideal = [1] * min(len(want), 10)
    ndcg = round(dcg(rels) / dcg(ideal), 4) if ideal else None
    q_out = {"delivered": False, "in_top10": False, "chunk_start_in_budget": False}
    for e in ents:
        r10_pos = [ranked10.index(i) for i in e["ids"] if i in ranked10]
        r100_pos = [ranked100.index(i) for i in e["ids"] if i in ranked100]
        best10 = min(r10_pos) if r10_pos else None
        best100 = min(r100_pos) if r100_pos else None
        gid = ranked10[best10] if best10 is not None else (ranked100[best100] if best100 is not None else e["ids"][0])
        gt = text_of(gid) or ""
        a0, a1, how = anchor_span(gt, e["anchor"])
        c = census.get(gid, {})
        rec = {"query_id": qid, "marginal": e["marginal"], "category": e["category"], "state": e["state"],
               "gold_id": gid, "kind": c.get("kind"), "chunk_len": len(gt), "items": c.get("items"),
               "multi_item": (c.get("items") or 1) >= 3,
               "anchor_len": (a1 - a0) if a0 is not None else len(e["anchor"]), "anchor_match": how,
               "anchor_offset_in_chunk": a0,
               "rank10": best10 + 1 if best10 is not None else None,
               "rank100": best100 + 1 if best100 is not None else None}
        rec["anchor_share"] = round(rec["anchor_len"] / rec["chunk_len"], 4) if rec["chunk_len"] else None
        if best10 is not None:
            s = starts[best10]
            rec["chunk_start_in_context"] = s
            rec["anchor_end_in_context"] = s + a1 if a1 is not None else None
            rec["delivered"] = a1 is not None and s + a1 <= BUDGET
            rec["chunk_start_in_budget"] = s < BUDGET
            rec["outcome"] = "hit_delivered" if rec["delivered"] else "budget_failure"
            q_out["in_top10"] = True
            q_out["delivered"] |= rec["delivered"]
            q_out["chunk_start_in_budget"] |= rec["chunk_start_in_budget"]
        else:
            rec["delivered"] = False
            rec["outcome"] = "ranking_beyond_10" if best100 is not None else "ranking_absent_from_deep"
        per_entry.append(rec)
    if q_out["delivered"]:
        outcome = "hit_delivered"
    elif q_out["in_top10"]:
        outcome = "budget_failure"
    else:
        ranks = [x["rank100"] for x in per_entry if x["query_id"] == qid and x["rank100"]]
        outcome = "ranking_beyond_10" if ranks else "ranking_absent_from_deep"
    top10_same = ranked100[:10] == ranked10
    top10_kinds = [census.get(i, {}).get("kind") for i in ranked10]
    top10_multi = [(census.get(i, {}).get("items") or 1) >= 3 for i in ranked10]
    per_query.append({"query_id": qid, "marginal": rules[qid]["status"] == "accepted_marginal",
                      "category": rules[qid].get("category"), "ndcg10": ndcg,
                      "harness_ndcg10": r10.get("ndcg"), "outcome": outcome,
                      "chunk_start_in_budget": q_out["chunk_start_in_budget"],
                      "n_results": len(ranked10), "rendered_len": rendered_len, "fit_full_in_budget": fit_full,
                      "top10_lens": [len(t) for t in texts], "top10_kinds": top10_kinds,
                      "top10_multi": top10_multi, "k100_top10_equals_k10": top10_same,
                      "any_gold_multi": any(x["multi_item"] for x in per_entry if x["query_id"] == qid)})

json.dump({"entries": per_entry, "queries": per_query}, open(priv_out, "w"), indent=1)


def med(xs):
    xs = [x for x in xs if x is not None]
    return round(statistics.median(xs), 4) if xs else None


def p90(xs):
    xs = sorted(x for x in xs if x is not None)
    if not xs:
        return None
    i = (len(xs) - 1) * 0.9
    lo, hi = int(i), min(int(i) + 1, len(xs) - 1)
    return round(xs[lo] + (xs[hi] - xs[lo]) * (i - lo), 1)


OUTCOMES = ["hit_delivered", "budget_failure", "ranking_beyond_10", "ranking_absent_from_deep"]
qs = [q for q in per_query if not q.get("skipped")]
strict = [q for q in qs if not q["marginal"]]
agg = {"n_queries_scored": len(qs), "n_strict": len(strict),
       "skipped_query_ids": [q["query_id"] for q in per_query if q.get("skipped")],
       "ndcg10_strict": round(sum(q["ndcg10"] for q in strict) / len(strict), 4),
       "ndcg10_with_marginal": round(sum(q["ndcg10"] for q in qs) / len(qs), 4),
       "ndcg_recomputed_equals_harness": all(abs((q["ndcg10"] or 0) - (q["harness_ndcg10"] or 0)) < 1e-4 for q in qs),
       "query_outcomes_strict": {o: sum(1 for q in strict if q["outcome"] == o) for o in OUTCOMES},
       "query_outcomes_all": {o: sum(1 for q in qs if q["outcome"] == o) for o in OUTCOMES},
       "query_ids_by_outcome": {o: [q["query_id"] for q in qs if q["outcome"] == o] for o in OUTCOMES},
       "sens_budget_failures_if_chunk_start_suffices": sum(
           1 for q in qs if q["outcome"] in ("hit_delivered", "budget_failure") and not q["chunk_start_in_budget"]),
       "k100_top10_equals_k10_share": round(sum(q["k100_top10_equals_k10"] for q in qs) / len(qs), 4),
       "context": {"rendered_len_median": med([q["rendered_len"] for q in qs]),
                   "rendered_len_p90": p90([q["rendered_len"] for q in qs]),
                   "results_fully_inside_4000_median": med([q["fit_full_in_budget"] for q in qs]),
                   "results_fully_inside_4000_min": min(q["fit_full_in_budget"] for q in qs),
                   "results_fully_inside_4000_max": max(q["fit_full_in_budget"] for q in qs),
                   "top10_chunk_len_median": med([l for q in qs for l in q["top10_lens"]]),
                   "top10_chunk_len_p90": p90([l for q in qs for l in q["top10_lens"]]),
                   "top10_multi_item_share": round(sum(m for q in qs for m in q["top10_multi"]) /
                                                   sum(len(q["top10_multi"]) for q in qs), 4)}}

ents = [e for e in per_entry]
agg["n_gold_entries"] = len(ents)
agg["anchor_match"] = {h: sum(1 for e in ents if e["anchor_match"] == h)
                       for h in ("full", "prefix_only", "not_found", "norm_mismatch")}


def entry_table(groups):
    out = {}
    for name, sub in groups:
        if not sub:
            continue
        out[name] = {"entries": len(sub), **{o: sum(1 for e in sub if e["outcome"] == o) for o in OUTCOMES},
                     "rank100_median_found": med([e["rank100"] for e in sub]),
                     "chunk_len_median": med([e["chunk_len"] for e in sub]),
                     "anchor_len_median": med([e["anchor_len"] for e in sub]),
                     "anchor_share_median": med([e["anchor_share"] for e in sub]),
                     "multi_item_entries": sum(1 for e in sub if e["multi_item"])}
    return out


kinds = sorted({e["kind"] for e in ents}, key=str)
agg["by_gold_kind"] = entry_table([(k, [e for e in ents if e["kind"] == k]) for k in kinds])
agg["by_gold_multi_item"] = entry_table([("multi_item (items>=3)", [e for e in ents if e["multi_item"]]),
                                         ("single (items<3)", [e for e in ents if not e["multi_item"]])])
agg["by_gold_chunk_len"] = entry_table([
    ("chunk_len<=1000", [e for e in ents if e["chunk_len"] <= 1000]),
    ("1001-2000", [e for e in ents if 1000 < e["chunk_len"] <= 2000]),
    ("2001-4000", [e for e in ents if 2000 < e["chunk_len"] <= 4000]),
    (">4000", [e for e in ents if e["chunk_len"] > 4000])])
agg["by_entry_outcome"] = {o: {"entries": sum(1 for e in ents if e["outcome"] == o),
                               "chunk_len_median": med([e["chunk_len"] for e in ents if e["outcome"] == o]),
                               "anchor_len_median": med([e["anchor_len"] for e in ents if e["outcome"] == o]),
                               "anchor_share_median": med([e["anchor_share"] for e in ents if e["outcome"] == o]),
                               "multi_item_share": (round(sum(e["multi_item"] for e in ents if e["outcome"] == o) /
                                                          max(1, sum(1 for e in ents if e["outcome"] == o)), 4))}
                           for o in OUTCOMES}
agg["by_query_any_gold_multi"] = {
    name: {"queries": len(sub), **{o: sum(1 for q in sub if q["outcome"] == o) for o in OUTCOMES},
           "ndcg10_mean": round(sum(q["ndcg10"] for q in sub) / len(sub), 4) if sub else None}
    for name, sub in (("any gold chunk multi-item", [q for q in qs if q["any_gold_multi"]]),
                      ("no gold chunk multi-item", [q for q in qs if not q["any_gold_multi"]]))}
json.dump(agg, open(agg_out, "w"), indent=1)
print(json.dumps({k: agg[k] for k in ("n_queries_scored", "n_strict", "ndcg10_strict", "ndcg10_with_marginal",
                                      "ndcg_recomputed_equals_harness", "query_outcomes_all", "anchor_match")}))
