"""Front B: every metric of steps 0-4 from the two engines' run files.
Usage: python3 -I fb_analyze.py <db> <ruler.jsonl> <resolve.json> <out-3116.json> <out-prod.json> <diag-out-k10.json>
                                <emb-3116.json> <emb-prod.json> <key-census.json> <private.json> <agg.json>
                                [<out-salience.json> [<out-prod-sal.json> [<out-mech.json>]]]
Opens the DB read-only and immutable. The query text is used in memory only (evidence windows). <private.json> (ids,
per-query values) stays on the research host; <agg.json> carries counts, means, medians and query_ids only."""
import collections, json, math, os, re, sqlite3, statistics, sys, unicodedata

(db, ruler_p, resolve_p, o3116_p, oprod_p, diag_p, e3116_p, eprod_p, census_p, priv_out, agg_out) = sys.argv[1:12]
osal_p = sys.argv[12] if len(sys.argv) > 12 else None
oprodsal_p = sys.argv[13] if len(sys.argv) > 13 else None
omech_p = sys.argv[14] if len(sys.argv) > 14 else None
if not os.path.isfile(db):
    sys.exit(f"no such file: {db}")
con = sqlite3.connect(f"file:{db}?mode=ro&immutable=1", uri=True)
_text = {}


def text_of(cid):
    if cid not in _text:
        row = con.execute("SELECT chunk_text FROM chunks WHERE id=?", (cid,)).fetchone()
        _text[cid] = row[0] if row else ""
    return _text[cid]


PREFIX = 160
SEP = "\n\n"
W = 800
STEP = 50
STOP = set("""que com para por uma uns umas dos das nos nas como qual quais quando onde foi era ser sao esta este
estes estas isso isto essa esse esses essas ele ela eles elas seu sua seus suas mais mas nao sim sobre entre ate pelo
pela pelos pelas num numa aos tem ter teve tinha fez feito fazer quem porque the and for with what which when where how
was were are from that this has have had does did not you your our its""".split())


def norm(s):  # identical to resolve-gold-anchors.py
    s = unicodedata.normalize("NFKD", s or "")
    s = "".join(c for c in s if not unicodedata.combining(c))
    return re.sub(r"\s+", " ", s).strip().lower()


def norm_map(s):  # identical to the diagnostic's analyze.py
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


_nm = {}


def nmap(cid):
    if cid not in _nm:
        _nm[cid] = norm_map(text_of(cid))
    return _nm[cid]


def anchor_span(cid, anchor):  # the diagnostic's anchor_span, on cached maps
    t = text_of(cid)
    nt, idx = nmap(cid)
    if nt != norm(t):
        return None
    full = norm(anchor)
    needle = full[:PREFIX]
    p = nt.find(needle)
    if p < 0:
        return None
    if nt.startswith(full, p):
        return idx[p], idx[p + len(full) - 1] + 1, "full"
    return idx[p], idx[p + len(needle) - 1] + 1, "prefix_only"


def u16(s, cp):  # code-point offset -> UTF-16 offset
    return len(s[:cp].encode("utf-16-le", "surrogatepass")) // 2


# ---------------------------------------------------------------- ruler, gold entries, anchors
rows_r = [json.loads(l) for l in open(ruler_p, encoding="utf-8") if l.strip()]
rule = {r["query_id"]: r for r in rows_r}
resolve = json.load(open(resolve_p))["entries"]
FATAL = {"unresolved", "ambiguous"}
res_iter = iter(resolve)
entries = []
for r in rows_r:
    for g in r.get("gold", []):
        e = next(res_iter)
        assert e["query_id"] == r["query_id"] and e["source_file"] == g["source_file"]
        if r["status"] in ("accepted", "accepted_marginal") and e["state"] not in FATAL:
            entries.append({"query_id": r["query_id"], "ids": e["resolved_ids"], "anchor": g["anchor"]})
qids = sorted({e["query_id"] for e in entries})
marginal = {q: rule[q]["status"] == "accepted_marginal" for q in qids}
strict_q = [q for q in qids if not marginal[q]]
gold = {q: set(i for e in entries if e["query_id"] == q for i in e["ids"]) for q in qids}
ents_of = {q: [e for e in entries if e["query_id"] == q] for q in qids}
span = {}  # (entry index, id) -> (a0, a1) code points
anchor_how = collections.Counter()
for ei, e in enumerate(entries):
    for cid in e["ids"]:
        s = anchor_span(cid, e["anchor"])
        if s:
            span[(ei, cid)] = (s[0], s[1])
            anchor_how[s[2]] += 1
        else:
            anchor_how["not_found"] += 1
eidx = {id(e): i for i, e in enumerate(entries)}

# query terms for the evidence window (query text in memory only)
qterms = {}
for q in qids:
    toks = re.findall(r"[0-9a-z]+", norm(rule[q]["query"]))
    qterms[q] = {t for t in toks if len(t) >= 3 and t not in STOP}

_win = {}


def window(q, cid):
    """[w0, w1) in code points of the chunk: the W-wide window with most distinct query terms, earliest on ties."""
    key = (q, cid)
    if key in _win:
        return _win[key]
    t = text_of(cid)
    L = len(t)
    if L <= W:
        _win[key] = (0, L)
        return _win[key]
    nt, idx = nmap(cid)
    occ = []  # (raw start, raw end, term)
    for m in re.finditer(r"[0-9a-z]+", nt):
        if m.group(0) in qterms[q]:
            occ.append((idx[m.start()], idx[m.end() - 1] + 1, m.group(0)))
    starts = list(range(0, L - W + 1, STEP))
    if starts[-1] != L - W:
        starts.append(L - W)
    best, best_s = -1, 0
    for s in starts:
        sc = len({term for a, b, term in occ if a >= s and b <= s + W})
        if sc > best:
            best, best_s = sc, s
    _win[key] = (best_s, best_s + W)
    return _win[key]


# ---------------------------------------------------------------- metrics on one list
def dcg(rels):
    return sum(x / math.log2(i + 2) for i, x in enumerate(rels))


def ndcg_recall(q, ids):
    top = ids[:10]
    want = gold[q]
    rels = [1 if i in want else 0 for i in top]
    ideal = [1] * min(len(want), 10)
    return dcg(rels) / dcg(ideal), sum(rels) / min(len(want), 10), (rels.index(1) + 1 if 1 in rels else 0)


def delivered_entries(q, ids, mode, budget=None, mcp=None):
    """Set of entry indices of query q whose anchor is delivered by renderer `mode` over the list `ids`.
    mode: in_list | full | window | mcp (mcp = per-result delivered UTF-16 lengths from the engine run)."""
    out = set()
    pos, segs = 0, []
    for i, cid in enumerate(ids):
        if mode == "window":
            w0, w1 = window(q, cid)
        else:
            w0, w1 = 0, len(text_of(cid))
        segs.append((pos, w0, w1))
        pos += (w1 - w0) + len(SEP)
    for e in ents_of[q]:
        ei = eidx[id(e)]
        for i, cid in enumerate(ids):
            if cid not in e["ids"] or (ei, cid) not in span:
                continue
            a0, a1 = span[(ei, cid)]
            if mode == "in_list":
                ok = True
            elif mode == "mcp":
                t = text_of(cid)
                ok = u16(t, a1) <= mcp[i]
            else:
                start, w0, w1 = segs[i]
                ok = a0 >= w0 and a1 <= w1 and start + (a1 - w0) <= budget
            if ok:
                out.add(ei)
                break
    return out


def pct(xs, p):
    xs = sorted(xs)
    if not xs:
        return None
    i = (len(xs) - 1) * p
    lo, hi = int(i), min(int(i) + 1, len(xs) - 1)
    return round(xs[lo] + (xs[hi] - xs[lo]) * (i - lo), 1)


def load(p):
    o = json.load(open(p))
    by = collections.defaultdict(dict)
    for r in o["runs"]:
        by[r["cell"]][r["query_id"]] = r
    return o, by


o3, R3 = load(o3116_p)
op, RP = load(oprod_p)


def cell_metrics(by, cell, ref=None):
    runs = by[cell]
    m = {"n": len(runs)}
    nd = {q: ndcg_recall(q, runs[q]["ids"]) for q in qids}
    m["ndcg10_strict"] = round(statistics.mean(nd[q][0] for q in strict_q), 4)
    m["ndcg10_with_marginal"] = round(statistics.mean(nd[q][0] for q in qids), 4)
    m["recall10_strict"] = round(statistics.mean(nd[q][1] for q in strict_q), 4)
    m["mrr_with_marginal"] = round(statistics.mean((1 / nd[q][2] if nd[q][2] else 0) for q in qids), 4)
    m["zero_hit_queries"] = [q for q in qids if nd[q][2] == 0]
    hit = {q: bool(delivered_entries(q, runs[q]["ids"][:10], "full", 4000)) for q in qids}
    m["hit_delivered_4k_strict"] = sum(hit[q] for q in strict_q)
    m["hit_delivered_4k_with_marginal"] = sum(hit.values())
    lat = [runs[q]["latency_ms"] for q in qids]
    m["latency_p50_ms"], m["latency_p95_ms"] = pct(lat, 0.5), pct(lat, 0.95)
    m["errors"] = sum(1 for q in qids if runs[q]["error"])
    m["seam_calls_not_1"] = [q for q in qids if runs[q]["seam_calls"] != 1]
    # legs that did not run (trace, 3.11.6 only)
    legs = collections.Counter()
    for q in qids:
        tr = runs[q].get("trace")
        if not tr:
            continue
        for f in tr["fts"]:
            if f["states"] != ["ran"]:
                legs["fts:" + "+".join(f["states"] or ["none"])] += 1
        d = tr["dense"]
        if d is None or d["states"] != ["ran"]:
            legs["dense:" + ("+".join(d["states"]) if d else "none")] += 1
        if d and d.get("kClamp"):
            legs["dense:k_clamped"] += 1
    m["legs_not_ran"] = dict(legs)
    if ref is not None:
        rnd = {q: ndcg_recall(q, by[ref][q]["ids"])[0] for q in strict_q}
        rhit = {q: bool(delivered_entries(q, by[ref][q]["ids"][:10], "full", 4000)) for q in qids}
        m["vs_" + ref] = {
            "ndcg_wins": sum(1 for q in strict_q if nd[q][0] > rnd[q] + 1e-9),
            "ndcg_losses": sum(1 for q in strict_q if nd[q][0] < rnd[q] - 1e-9),
            "ndcg_ties": sum(1 for q in strict_q if abs(nd[q][0] - rnd[q]) <= 1e-9),
            "hit_gained_qids": [q for q in qids if hit[q] and not rhit[q]],
            "hit_lost_qids": [q for q in qids if rhit[q] and not hit[q]],
            "top10_ordered_identical": sum(1 for q in qids if runs[q]["ids"][:10] == by[ref][q]["ids"][:10]),
        }
    return m, nd, hit


agg = {"anchors_located": dict(anchor_how), "n_queries": len(qids), "n_strict": len(strict_q),
       "n_gold_entries": len(entries)}
priv = {"per_query": collections.defaultdict(dict)}

# ---------------------------------------------------------------- step 0: parity, reproduction, vectors, recheck
e3, ep = json.load(open(e3116_p)), json.load(open(eprod_p))
vec = {"queries": len(e3), "bit_identical": 0, "max_abs_diff": 0.0}
for q, v in e3.items():
    w = ep[q]
    d = max(abs(a - b) for a, b in zip(v, w))
    vec["max_abs_diff"] = max(vec["max_abs_diff"], d)
    vec["bit_identical"] += int(v == w)
agg["step0_vectors_engine_vs_engine"] = vec


def compare(byA, cA, byB, cB):
    same, diffs = 0, []
    for q in qids:
        a, b = byA[cA][q]["ids"][:10], byB[cB][q]["ids"][:10]
        if a == b:
            same += 1
            continue
        first = next((i + 1 for i, (x, y) in enumerate(zip(a, b)) if x != y), min(len(a), len(b)) + 1)
        diffs.append({"query_id": q, "set_overlap10": len(set(a) & set(b)), "first_divergent_rank": first,
                      "ndcg_A": round(ndcg_recall(q, a)[0], 4), "ndcg_B": round(ndcg_recall(q, b)[0], 4)})
    return {"identical_ordered_top10": same, "of": len(qids), "differences": diffs}


par = {}
# the 3.11.6 cells at limit 20/40 with default switches are the grid's F=20 cells (prefix, FTS 20, k 60)
for cp, c3 in (("P60", "P60"), ("P60_L5", "P60_L5"), ("P60_L20", "Gp_F20_L20"), ("P60_L40", "Gp_F20_L40")):
    if cp in RP and c3 in R3:
        par[cp] = compare(RP, cp, R3, c3)
agg["step0_parity_prod_vs_3116"] = par
mP, _, _ = cell_metrics(RP, "P60")
m3, _, _ = cell_metrics(R3, "P60")
agg["step0_metrics_prod_P60"] = mP
agg["step0_metrics_3116_P60"] = m3
diag = {r["query_id"]: r for r in json.load(open(diag_p))["rows"]}
agg["step0_reproduction_prod_frozen_vs_diagnostic"] = {
    "identical_ordered_top10": sum(1 for q in qids if RP["P60"][q]["ids"][:10] == diag[q]["ranked"][:10]),
    "of": len(qids),
    "differing_qids": [q for q in qids if RP["P60"][q]["ids"][:10] != diag[q]["ranked"][:10]]}
for name, o, by in (("3116", o3, R3), ("prod", op, RP)):
    c0 = o["cells"][0]["name"]
    rc = {r["query_id"]: r["ids"] for r in o["recheck"]}
    agg[f"recheck_{name}"] = {
        "cell": c0, "recheck_identical": sum(1 for q in qids if rc[q] == by[c0][q]["ids"]),
        "warmup_identical": sum(1 for q, ids in zip([r["query_id"] for r in rows_r if r["query_id"] in qids], o["warmup"])
                                if ids == by[c0][q]["ids"]),
        "of": len(qids), "searches": len(o["runs"]), "errors": sum(1 for r in o["runs"] if r["error"]),
        "seam_calls": o["seam_calls"], "seam_misses": o["seam_misses"],
        "mcp_rebuild_mismatches": sum(1 for r in o["runs"] if not r["mcp_rebuild_equal"]), "wall_s": o["wall_s"]}

# ---------------------------------------------------------------- step 1: fusion-key census
agg["step1_corpus"] = json.load(open(census_p))
s1 = {"queries_with_collision": [], "collisions_total": 0, "collisions_same_leg": 0, "collisions_cross_leg_only": 0,
      "queries_with_same_leg_collision": [], "collisions_whose_key_is_in_final_top10": 0, "gold_absorbed": []}
for q in qids:
    tr = R3["P60"][q]["trace"]
    final10 = set(R3["P60"][q]["ids"][:10])
    n = 0
    for k in tr["keys"]:
        if len(k["ids"]) < 2:
            continue
        n += 1
        s1["collisions_total"] += 1
        lists = collections.Counter(c[0] for c in k["c"])
        if any(v >= 2 for v in lists.values()):
            s1["collisions_same_leg"] += 1
            if q not in s1["queries_with_same_leg_collision"]:
                s1["queries_with_same_leg_collision"].append(q)
        else:
            s1["collisions_cross_leg_only"] += 1
        if k["rep"] in final10:
            s1["collisions_whose_key_is_in_final_top10"] += 1
        for g in gold[q]:
            if g in k["ids"] and k["rep"] != g:
                s1["gold_absorbed"].append(q)  # one entry per absorbed gold id
    if n:
        s1["queries_with_collision"].append(q)
eff = {"top1_differs": [], "top5_ordered_differs": [], "top10_ordered_differs": [], "top10_set_differs": [],
       "lists_differ_without_collision": []}
for q in qids:
    a, b = R3["P60"][q]["ids"], R3["I60"][q]["ids"]
    if a[:1] != b[:1]: eff["top1_differs"].append(q)
    if a[:5] != b[:5]: eff["top5_ordered_differs"].append(q)
    if a[:10] != b[:10]: eff["top10_ordered_differs"].append(q)
    if set(a[:10]) != set(b[:10]): eff["top10_set_differs"].append(q)
    if a[:10] != b[:10] and q not in s1["queries_with_collision"]: eff["lists_differ_without_collision"].append(q)
s1["effect_prefix_vs_id_k60_limit10"] = eff
s1["n_queries_with_collision"] = len(s1["queries_with_collision"])
s1["n_gold_ids_absorbed"] = len(s1["gold_absorbed"])
s1["gold_absorbed_qids"] = sorted(set(s1["gold_absorbed"]))
s1["collision_sizes_hist"] = dict(sorted(collections.Counter(
    min(len(k["ids"]), 5) for q in qids for k in R3["P60"][q]["trace"]["keys"] if len(k["ids"]) >= 2).items()))
s1["fused_keys_per_query_median"] = statistics.median(len(R3["P60"][q]["trace"]["keys"]) for q in qids)
agg["step1_queries"] = s1

# ---------------------------------------------------------------- step 2: factorial
s2 = {}
for c in ("P60", "P10", "I60", "I10", "D"):
    s2[c], nd, hit = cell_metrics(R3, c, ref=None if c == "P60" else "P60")
    for q in qids:
        priv["per_query"][q][c] = {"ndcg": round(nd[q][0], 4), "recall": nd[q][1], "hit4k": hit[q]}
key_mean = {"prefix": (s2["P60"]["ndcg10_strict"] + s2["P10"]["ndcg10_strict"]) / 2,
            "id": (s2["I60"]["ndcg10_strict"] + s2["I10"]["ndcg10_strict"]) / 2}
best_key = "id" if key_mean["id"] - key_mean["prefix"] >= 0.0005 else "prefix"
agg["step2"] = {"cells": s2, "key_main_effect_strict_ndcg": {k: round(v, 4) for k, v in key_mean.items()},
                "best_key": best_key}

# ---------------------------------------------------------------- step 3: delivery
s3 = {}
step3_cells = ["P60_L5", "P60"]
if best_key == "id":
    step3_cells += ["I60_L5", "I60"]
def delivery_row(by, c, tag):
    row = {}
    for mode, budget in (("in_list", None), ("mcp", 24000), ("full", 4000), ("full", 24000), ("window", 4000), ("window", 24000)):
        label = mode if budget is None else f"{mode}_{budget // 1000}k"
        ents, hitq = 0, {}
        for q in qids:
            r = by[c][q]
            d = delivered_entries(q, r["ids"], mode, budget, r["mcp_delivered_utf16"])
            ents += len(d)
            hitq[q] = bool(d)
        row[label] = {"entries_delivered": ents, "of_entries": len(entries),
                      "queries_hit_strict": sum(hitq[q] for q in strict_q),
                      "queries_hit_with_marginal": sum(hitq.values())}
        for q in qids:
            priv["per_query"][q].setdefault("step3", {}).setdefault(tag, {})[label] = hitq[q]
    rlen = [by[c][q]["mcp_text_len"] for q in qids]
    row["mcp_rendered_chars_median"] = statistics.median(rlen)
    row["mcp_rendered_chars_p90"] = pct(rlen, 0.9)
    row["results_returned_median"] = statistics.median(len(by[c][q]["ids"]) for q in qids)
    row["mcp_results_cut"] = sum(1 for q in qids for d, n in zip(by[c][q]["mcp_delivered_utf16"], by[c][q]["lens_utf16"]) if d < n)
    return row


for c in step3_cells:
    s3[c] = delivery_row(R3, c, c)
# window vs full, query level, at the same budget (default cells)
recov = {}
for c in step3_cells:
    for b in ("4k", "24k"):
        w = {q for q in qids if priv["per_query"][q]["step3"][c][f"window_{b}"]}
        f = {q for q in qids if priv["per_query"][q]["step3"][c][f"full_{b}"]}
        recov[f"{c}_{b}"] = {"window_only": sorted(w - f), "full_only": sorted(f - w)}
s3["window_vs_full_query_level"] = recov
wl = [window(q, cid)[1] - window(q, cid)[0] for q in qids for cid in R3["P60"][q]["ids"]]
s3["window_len_median_P60"] = statistics.median(wl)
agg["step3"] = s3

# ---------------------------------------------------------------- step 4: pool depth
s4 = {}
kp = "p" if best_key == "prefix" else "i"
base = "P60" if best_key == "prefix" else "I60"
for F in (20, 40, 80):
    for Lc in (10, 20, 40):
        c = base if (F, Lc) == (20, 10) else f"G{kp}_F{F}_L{Lc}"
        m, nd, hit = cell_metrics(R3, c, ref=base if c != base else None)
        if c != base:
            m["latency_p95_vs_base"] = round(m["latency_p95_ms"] / s2[base]["latency_p95_ms"] - 1, 3) if base in s2 else None
        m["fts_into_fusion"] = min(F, 2 * Lc)
        m["dense_into_fusion"] = 4 * Lc
        s4[f"F{F}_L{Lc}"] = {"cell": c, **m}
        for q in qids:
            priv["per_query"][q][c] = {"ndcg": round(nd[q][0], 4), "recall": nd[q][1], "hit4k": hit[q]}
s4_conf = {}
for c in (f"{base}_noL3",):
    if c in R3:
        m, _, _ = cell_metrics(R3, c, ref=base)
        s4_conf[c] = m
agg["step4"] = {"key": best_key, "grid": s4, "l3_confound": s4_conf}
# other key's grid, for the JSON only
other = {}
okp, obase = ("i", "I60") if kp == "p" else ("p", "P60")
for F in (20, 40, 80):
    for Lc in (10, 20, 40):
        c = obase if (F, Lc) == (20, 10) else f"G{okp}_F{F}_L{Lc}"
        if c in R3:
            m, _, _ = cell_metrics(R3, c, ref=obase if c != obase else None)
            other[f"F{F}_L{Lc}"] = {"cell": c, **m}
agg["step4_other_key"] = {"key": "id" if kp == "p" else "prefix", "grid": other}
for c in (f"{obase}_noL3",):
    if c in R3:
        agg["step4_other_key"]["l3_confound"] = cell_metrics(R3, c, ref=obase)[0]

# ---------------------------------------------------------------- parity is poor: what E-prod can run, for both engines
prod = {"cells": {}, "delivery": {}}
for cp, c3 in (("P60", "P60"), ("P60_L5", "P60_L5"), ("P60_L20", "Gp_F20_L20"), ("P60_L40", "Gp_F20_L40")):
    mp_, _, _ = cell_metrics(RP, cp, ref=None if cp == "P60" else "P60")
    m3_, _, _ = cell_metrics(R3, c3, ref=None if c3 == "P60" else "P60")
    prod["cells"][cp] = {"prod": mp_, "3116": m3_, "3116_cell": c3}
for c in ("P60_L5", "P60"):
    prod["delivery"][c] = {"prod": delivery_row(RP, c, "prod_" + c), "3116": s3[c]}
agg["prod_and_3116_on_prod_cells"] = prod

# ---------------------------------------------------------------- add-on arm: salience active (production) vs shadow
if osal_p:
    osal, RS = load(osal_p)
    sal = {"modes_seen": {c: sorted({str(RS[c][q].get("salience_mode")) for q in qids}) for c in RS}}
    sal["P60_equal_to_main_run"] = sum(1 for q in qids if RS["P60"][q]["ids"] == R3["P60"][q]["ids"])
    sal["P60_L5_equal_to_main_run"] = sum(1 for q in qids if RS["P60_L5"][q]["ids"] == R3["P60_L5"][q]["ids"])
    for c, ref in (("P60", None), ("S60", "P60"), ("P60_L5", None), ("S60_L5", "P60_L5")):
        m, nd, hit = cell_metrics(RS, c, ref=ref)
        a_, b_ = (RS[c], RS[ref]) if ref else (None, None)
        if ref:
            m["top1_differs"] = sum(1 for q in qids if RS[c][q]["ids"][:1] != RS[ref][q]["ids"][:1])
            m["top10_set_differs"] = sum(1 for q in qids if set(RS[c][q]["ids"][:10]) != set(RS[ref][q]["ids"][:10]))
            m["top10_ordered_differs"] = len(qids) - m["vs_" + ref]["top10_ordered_identical"]
        mcp_e, mcp_q = 0, {}
        for q in qids:
            d = delivered_entries(q, RS[c][q]["ids"], "mcp", 24000, RS[c][q]["mcp_delivered_utf16"])
            mcp_e += len(d); mcp_q[q] = bool(d)
        m["mcp_24k_entries_delivered"] = mcp_e
        m["mcp_24k_queries_hit_strict"] = sum(mcp_q[q] for q in strict_q)
        m["mcp_24k_queries_hit_with_marginal"] = sum(mcp_q.values())
        sal[c] = m
        for q in qids:
            priv["per_query"][q]["sal_" + c] = {"ndcg": round(nd[q][0], 4), "hit4k": hit[q], "mcp24k": mcp_q[q]}
    rc = {r["query_id"]: r["ids"] for r in osal["recheck"]}
    sal["run"] = {"searches": len(osal["runs"]), "errors": sum(1 for r in osal["runs"] if r["error"]),
                  "seam_misses": osal["seam_misses"], "recheck_identical": sum(1 for q in qids if rc[q] == RS["P60"][q]["ids"]),
                  "mcp_rebuild_mismatches": sum(1 for r in osal["runs"] if not r["mcp_rebuild_equal"]), "wall_s": osal["wall_s"]}
    if oprodsal_p:  # the same arm on the production engine; shadow lists are compared across engines
        ops, RPS = load(oprodsal_p)
        psal = {"modes_seen": {c: sorted({str(RPS[c][q].get("salience_mode")) for q in qids}) for c in RPS}}
        psal["shadow_identical_prod_vs_3116"] = {c: sum(1 for q in qids if RPS[c][q]["ids"] == RS[c][q]["ids"]) for c in RPS}
        for c, ref in (("S60", "P60"), ("S60_L5", "P60_L5")):
            both = {c: RPS[c], ref: RP[ref]}
            m, _, _ = cell_metrics(both, c, ref=ref)
            m["top10_ordered_differs"] = len(qids) - m["vs_" + ref]["top10_ordered_identical"]
            m["top10_set_differs"] = sum(1 for q in qids if set(RPS[c][q]["ids"][:10]) != set(RP[ref][q]["ids"][:10]))
            m["top1_differs"] = sum(1 for q in qids if RPS[c][q]["ids"][:1] != RP[ref][q]["ids"][:1])
            mcp_e, mcp_q = 0, {}
            for q in qids:
                d = delivered_entries(q, RPS[c][q]["ids"], "mcp", 24000, RPS[c][q]["mcp_delivered_utf16"])
                mcp_e += len(d); mcp_q[q] = bool(d)
            m["mcp_24k_entries_delivered"] = mcp_e
            m["mcp_24k_queries_hit_strict"] = sum(mcp_q[q] for q in strict_q)
            psal[c] = m
        for c in ("P60", "P60_L5"):
            mcp_e = sum(len(delivered_entries(q, RP[c][q]["ids"], "mcp", 24000, RP[c][q]["mcp_delivered_utf16"])) for q in qids)
            psal[c + "_mcp_24k_entries_delivered"] = mcp_e
        psal["run"] = {"searches": len(ops["runs"]), "errors": sum(1 for r in ops["runs"] if r["error"]),
                       "seam_misses": ops["seam_misses"],
                       "mcp_rebuild_mismatches": sum(1 for r in ops["runs"] if not r["mcp_rebuild_equal"])}
        sal["prod_engine"] = psal
    agg["salience_arm"] = sal

# ---------------------------------------------------------------- mechanism check (post hoc): FTS depth with salience shadow
if omech_p:
    omech, RM = load(omech_p)
    mech = {"P60_equal_to_main_run": sum(1 for q in qids if RM["P60"][q]["ids"] == R3["P60"][q]["ids"]),
            "modes_seen": {c: sorted({str(RM[c][q].get("salience_mode")) for q in qids}) for c in RM},
            "run": {"searches": len(omech["runs"]), "errors": sum(1 for r in omech["runs"] if r["error"]),
                    "seam_misses": omech["seam_misses"]}}
    shadow_ref = agg["salience_arm"]["S60"] if "salience_arm" in agg else None
    for c in ("S_F40_L10", "S_F80_L10", "S_F20_L20"):
        both = {c: RM[c], "S60": RS["S60"], "P60": R3["P60"]} if osal_p else {c: RM[c], "P60": R3["P60"]}
        m, _, _ = cell_metrics(both, c, ref="S60" if osal_p else "P60")
        m["vs_P60_d_ndcg"] = round(m["ndcg10_strict"] - s2["P60"]["ndcg10_strict"], 4)
        mech[c] = m
    agg["mechanism_check"] = mech


# ---------------------------------------------------------------- step 5: the screening rule fixed in the definitions
def screen(m, base_m):
    d_nd = m["ndcg10_strict"] - base_m["ndcg10_strict"]
    d_hit = m["hit_delivered_4k_strict"] - base_m["hit_delivered_4k_strict"]
    d_rec = m["recall10_strict"] - base_m["recall10_strict"]
    p95 = m["latency_p95_ms"] / base_m["latency_p95_ms"] - 1 if base_m["latency_p95_ms"] else None
    gain = d_nd >= 0.02 or d_hit >= 2
    guard = d_hit >= -1 and d_rec >= -0.01 and (p95 is None or p95 <= 0.20)
    if gain and guard:
        verdict = "merits_confirmation"
    elif d_nd <= 0 and d_hit <= 0:
        verdict = "looks_dead"
    else:
        verdict = "inconclusive"
    return {"d_ndcg10_strict": round(d_nd, 4), "d_hit_delivered_4k_strict": d_hit, "d_recall10_strict": round(d_rec, 4),
            "p95_latency_vs_base": None if p95 is None else round(p95, 3), "verdict": verdict}


# every challenger at output 10 against the default cell P60 of the same run (the rule as fixed)
s5 = {"ranking_vs_P60": {}, "delivery_window": {}, "outside_the_rule": {}}
for c in ("P10", "I60", "I10", "D"):
    s5["ranking_vs_P60"][c] = screen(s2[c], s2["P60"])
for grid in (agg["step4"], agg["step4_other_key"]):
    for k, m in grid["grid"].items():
        if m["cell"] not in ("P60", "I60"):
            s5["ranking_vs_P60"][m["cell"]] = screen(m, s2["P60"])
for c in ("P60_noL3", "I60_noL3"):
    if c in R3:
        s5["ranking_vs_P60"][c] = screen(cell_metrics(R3, c)[0], s2["P60"])
for c in step3_cells:
    for b in ("4k", "24k"):
        rv = s3["window_vs_full_query_level"][f"{c}_{b}"]
        rec_, lost_ = len(rv["window_only"]), len(rv["full_only"])
        s5["delivery_window"][f"{c}_{b}"] = {"recovered_queries": rec_, "lost_queries": lost_,
                                              "verdict": "merits_confirmation" if rec_ >= 2 and lost_ == 0 else
                                              ("looks_dead" if rec_ <= lost_ else "inconclusive")}
# outside the rule (post hoc): the salience arm (added after the rule was fixed) and the MCP's limit 5 -> 10
if "salience_arm" in agg:
    sa = agg["salience_arm"]
    s5["outside_the_rule"]["salience_shadow_L10_3116"] = screen(sa["S60"], sa["P60"])
    s5["outside_the_rule"]["salience_shadow_L5_3116"] = screen(sa["S60_L5"], sa["P60_L5"])
    if "prod_engine" in sa:
        mP5 = cell_metrics(RP, "P60_L5")[0]
        s5["outside_the_rule"]["salience_shadow_L10_prod"] = screen(sa["prod_engine"]["S60"], mP)
        s5["outside_the_rule"]["salience_shadow_L5_prod"] = screen(sa["prod_engine"]["S60_L5"], mP5)


def gl(tagA, tagB, label):
    A = {q: priv["per_query"][q]["step3"][tagA][label] for q in qids}
    B = {q: priv["per_query"][q]["step3"][tagB][label] for q in qids}
    return {"A_strict": sum(A[q] for q in strict_q), "B_strict": sum(B[q] for q in strict_q),
            "gained_strict": sum(1 for q in strict_q if B[q] and not A[q]),
            "lost_strict": sum(1 for q in strict_q if A[q] and not B[q])}


s5["outside_the_rule"]["mcp_limit_5_to_10"] = {
    "3116": {lab: gl("P60_L5", "P60", lab) for lab in ("mcp_24k", "full_4k")},
    "prod": {lab: gl("prod_P60_L5", "prod_P60", lab) for lab in ("mcp_24k", "full_4k")}}
if "salience_arm" in agg:
    def glsal(a, b, key):
        A = {q: priv["per_query"][q]["sal_" + a][key] for q in qids}
        B = {q: priv["per_query"][q]["sal_" + b][key] for q in qids}
        return {"active_strict": sum(A[q] for q in strict_q), "shadow_strict": sum(B[q] for q in strict_q),
                "gained_strict": sum(1 for q in strict_q if B[q] and not A[q]),
                "lost_strict": sum(1 for q in strict_q if A[q] and not B[q])}
    s5["outside_the_rule"]["salience_mcp24k_3116"] = {"L10": glsal("P60", "S60", "mcp24k"), "L5": glsal("P60_L5", "S60_L5", "mcp24k")}
agg["step5_screen"] = s5

json.dump(priv, open(priv_out, "w"), indent=1, default=list)
json.dump(agg, open(agg_out, "w"), indent=1, default=list)
print(json.dumps({"best_key": best_key, "parity_P60": par.get("P60", {}).get("identical_ordered_top10"),
                  "ndcg_P60_3116": s2["P60"]["ndcg10_strict"], "ndcg_P60_prod": mP["ndcg10_strict"]}))
