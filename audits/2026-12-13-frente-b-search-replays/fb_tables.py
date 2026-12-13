"""Front B: the report's markdown tables, straight from agg.json (aggregates only; no ids, no text).
Usage: python3 -I fb_tables.py <agg.json> > tables.md"""
import json, sys

a = json.load(open(sys.argv[1]))
f4 = lambda x: f"{x:.4f}"
sg = lambda x: f"{x:+.4f}"
pc = lambda x: "—" if x is None else f"{x:+.0%}"


def wl(m):
    v = next((v for k, v in m.items() if k.startswith("vs_")), None)
    return f"{v['ndcg_wins']} / {v['ndcg_losses']}" if v else "base"


print("### Step 0: engine parity\n")
print("| cell | identical ordered top-10, prod vs 3.11.6 | top-10 set overlap, median of the rest | nDCG@10 strict prod / 3.11.6 | recall@10 prod / 3.11.6 | hit delivered 4k prod / 3.11.6 |")
print("|---|---|---|---|---|---|")
pr = a["prod_and_3116_on_prod_cells"]["cells"]
for c, v in a["step0_parity_prod_vs_3116"].items():
    ov = sorted(d["set_overlap10"] for d in v["differences"])
    med = ov[len(ov) // 2] if ov else "—"
    p, t = pr[c]["prod"], pr[c]["3116"]
    print(f"| `{c}` | {v['identical_ordered_top10']} / {v['of']} | {med} | {f4(p['ndcg10_strict'])} / {f4(t['ndcg10_strict'])} | "
          f"{f4(p['recall10_strict'])} / {f4(t['recall10_strict'])} | {p['hit_delivered_4k_strict']} / {t['hit_delivered_4k_strict']} |")
ps = a["salience_arm"]["prod_engine"]["shadow_identical_prod_vs_3116"]
print(f"| salience `shadow`, limit 10 / 5 | {ps['S60']} / 57 and {ps['S60_L5']} / 57 | | | | |")

print("\n### Step 1: fusion-key collisions in the fused lists (3.11.6, P60, limit 10)\n")
s1 = a["step1_queries"]
e = s1["effect_prefix_vs_id_k60_limit10"]
print("| measure | value |")
print("|---|---|")
for k, v in (("queries with at least one collision", f"{s1['n_queries_with_collision']} / 57"),
             ("collisions (fused keys fed by 2+ chunk ids)", s1["collisions_total"]),
             ("… summing 2+ contributions from the same leg", s1["collisions_same_leg"]),
             ("… across legs only", s1["collisions_cross_leg_only"]),
             ("… whose key is in the final top 10", s1["collisions_whose_key_is_in_final_top10"]),
             ("gold ids absorbed into another chunk's key", f"{s1['n_gold_ids_absorbed']} (in {len(s1['gold_absorbed_qids'])} query)"),
             ("prefix vs id (k 60): top-1 differs", len(e["top1_differs"])),
             ("… ordered top-5 differs", len(e["top5_ordered_differs"])),
             ("… ordered top-10 differs", len(e["top10_ordered_differs"])),
             ("… top-10 set differs", len(e["top10_set_differs"])),
             ("… lists differ without a collision (check, must be 0)", len(e["lists_differ_without_collision"]))):
    print(f"| {k} | {v} |")

print("\n### Step 2: key × RRF k (3.11.6, output 10)\n")
print("| cell | key | RRF k | nDCG@10 strict | Δ vs P60 | with marginal | recall@10 | zero-hit | hit delivered 4k (56) | wins / losses vs P60 | hit gained / lost | identical top-10 vs P60 | p95 ms |")
print("|---|---|---|---|---|---|---|---|---|---|---|---|---|")
meta = {"P60": ("prefix", 60), "P10": ("prefix", 10), "I60": ("id", 60), "I10": ("id", 10), "D": ("id, W_FTS = 0", 60)}
base = a["step2"]["cells"]["P60"]
for c, m in a["step2"]["cells"].items():
    v = m.get("vs_P60")
    hg = f"{len(v['hit_gained_qids'])} / {len(v['hit_lost_qids'])}" if v else "—"
    it = f"{v['top10_ordered_identical']}" if v else "—"
    d = "—" if c == "P60" else sg(m["ndcg10_strict"] - base["ndcg10_strict"])
    print(f"| `{c}` | {meta[c][0]} | {meta[c][1]} | {f4(m['ndcg10_strict'])} | {d} | {f4(m['ndcg10_with_marginal'])} | "
          f"{f4(m['recall10_strict'])} | {len(m['zero_hit_queries'])} | {m['hit_delivered_4k_strict']} | {wl(m) if v else '—'} | {hg} | {it} | {m['latency_p95_ms']} |")
print(f"\nKey main effect (strict nDCG averaged over k): {a['step2']['key_main_effect_strict_ndcg']}; best key: `{a['step2']['best_key']}`.")

print("\n### Salience arm (added after the rule; trackAccess = false; same copy)\n")
print("| engine, limit | nDCG@10 strict active → shadow | recall@10 | hit delivered 4k | queries with an anchor in the MCP text (24k) | top-1 differs | ordered top-10 differs | top-10 set differs | wins / losses |")
print("|---|---|---|---|---|---|---|---|---|")
sa = a["salience_arm"]
pe = sa["prod_engine"]
mp = a["step0_metrics_prod_P60"]
pd5 = a["prod_and_3116_on_prod_cells"]["cells"]["P60_L5"]["prod"]
pdel = a["prod_and_3116_on_prod_cells"]["delivery"]
rows = [("3.11.6, 10", sa["P60"], sa["S60"], sa["P60"]["mcp_24k_queries_hit_strict"]),
        ("3.11.6, 5 (MCP default)", sa["P60_L5"], sa["S60_L5"], sa["P60_L5"]["mcp_24k_queries_hit_strict"]),
        ("production, 10", mp, pe["S60"], pdel["P60"]["prod"]["mcp_24k"]["queries_hit_strict"]),
        ("production, 5 (MCP default)", pd5, pe["S60_L5"], pdel["P60_L5"]["prod"]["mcp_24k"]["queries_hit_strict"])]
for lab, A, B, mA in rows:
    v = next(v for k, v in B.items() if k.startswith("vs_"))
    print(f"| {lab} | {f4(A['ndcg10_strict'])} → {f4(B['ndcg10_strict'])} | {f4(A['recall10_strict'])} → {f4(B['recall10_strict'])} | "
          f"{A['hit_delivered_4k_strict']} → {B['hit_delivered_4k_strict']} | {mA} → {B['mcp_24k_queries_hit_strict']} | {B['top1_differs']} | "
          f"{B['top10_ordered_differs']} | {B['top10_set_differs']} | {v['ndcg_wins']} / {v['ndcg_losses']} |")

print("\n### Step 3: delivery (gold entries delivered / 85 · queries with some anchor delivered / 56 strict)\n")
labels = ["in_list", "mcp_24k", "full_4k", "full_24k", "window_4k", "window_24k"]
print("| engine, cell | " + " | ".join(labels) + " | rendered chars median / p90 | results cut by the MCP |")
print("|---|" + "---|" * (len(labels) + 2))
s3 = a["step3"]
for eng, src in (("3.11.6", {c: s3[c] for c in s3 if isinstance(s3[c], dict) and "in_list" in s3[c]}),
                 ("production", {c: pdel[c]["prod"] for c in pdel})):
    for c, row in src.items():
        cells = [f"{row[l]['entries_delivered']} · {row[l]['queries_hit_strict']}" for l in labels]
        print(f"| {eng}, `{c}` | " + " | ".join(cells) + f" | {row['mcp_rendered_chars_median']:.0f} / {row['mcp_rendered_chars_p90']:.0f} | {row['mcp_results_cut']} |")
print(f"\nMedian evidence-window length over the P60 lists: {s3['window_len_median_P60']} characters.")

for tag, s in (("Step 4: pool depth, key id (step 2's best)", a["step4"]), ("Step 4: pool depth, key prefix (the default)", a["step4_other_key"])):
    print(f"\n### {tag}\n")
    print("| F (FTS SQL) | L (engine limit) | FTS → fusion | dense → fusion | nDCG@10 strict | Δ vs P60 | hit delivered 4k | recall@10 | p50 ms | p95 ms | p95 vs P60 | wins / losses vs own base | legs not ran |")
    print("|---|---|---|---|---|---|---|---|---|---|---|---|---|")
    for k, m in s["grid"].items():
        F, L = k[1:].split("_L")
        d95 = m["latency_p95_ms"] / base["latency_p95_ms"] - 1
        print(f"| {F} | {L} | {min(int(F), 2 * int(L))} | {4 * int(L)} | {f4(m['ndcg10_strict'])} | {sg(m['ndcg10_strict'] - base['ndcg10_strict'])} | "
              f"{m['hit_delivered_4k_strict']} | {f4(m['recall10_strict'])} | {m['latency_p50_ms']} | {m['latency_p95_ms']} | {pc(d95)} | {wl(m)} | "
              f"{sum(m['legs_not_ran'].values()) if m['legs_not_ran'] else 0} |")
    lc = s.get("l3_confound") or {}
    lc = lc.get("I60_noL3", lc) if "n" not in lc else lc
    if lc:
        v = next(v for k, v in lc.items() if k.startswith("vs_"))
        print(f"\nL3 confound (limit 10, L3 skipped): nDCG {f4(lc['ndcg10_strict'])}, hit {lc['hit_delivered_4k_strict']}, "
              f"recall {f4(lc['recall10_strict'])}; identical ordered top-10 vs base {v['top10_ordered_identical']} / 57; wins / losses {v['ndcg_wins']} / {v['ndcg_losses']}.")

m = a["mechanism_check"]
print("\n### Mechanism check (post hoc): FTS depth and depth with salience shadow (3.11.6, key prefix)\n")
print("| cell | nDCG@10 strict | Δ vs shadow P60 (S60) | Δ vs P60 | hit delivered 4k | recall@10 | p95 ms |")
print("|---|---|---|---|---|---|---|")
s60 = sa["S60"]["ndcg10_strict"]
for c in ("S_F40_L10", "S_F80_L10", "S_F20_L20"):
    x = m[c]
    print(f"| `{c}` | {f4(x['ndcg10_strict'])} | {sg(x['ndcg10_strict'] - s60)} | {sg(x['vs_P60_d_ndcg'])} | {x['hit_delivered_4k_strict']} | {f4(x['recall10_strict'])} | {x['latency_p95_ms']} |")

print("\n### Step 5: the screen as fixed (every challenger at output 10 against P60)\n")
print("| challenger | Δ nDCG@10 strict | Δ hit delivered 4k | Δ recall@10 | p95 vs P60 | verdict |")
print("|---|---|---|---|---|---|")
for c, v in a["step5_screen"]["ranking_vs_P60"].items():
    print(f"| `{c}` | {sg(v['d_ndcg10_strict'])} | {v['d_hit_delivered_4k_strict']:+d} | {sg(v['d_recall10_strict'])} | {pc(v['p95_latency_vs_base'])} | {v['verdict']} |")
print("\n| delivery window | recovered | lost | verdict |")
print("|---|---|---|---|")
for c, v in a["step5_screen"]["delivery_window"].items():
    print(f"| `{c}` | {v['recovered_queries']} | {v['lost_queries']} | {v['verdict']} |")
print("\nOutside the rule:", json.dumps(a["step5_screen"]["outside_the_rule"]))
