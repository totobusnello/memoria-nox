"""Render the markdown tables of the audit from the aggregate JSONs (no private data in, none out).
Usage: python3 -I render_tables.py <census-agg.json> <agg-b.json> <agg-extra.json> <out.md>"""
import json, sys

c, b, x = (json.load(open(p)) for p in sys.argv[1:4])
out = open(sys.argv[4], "w")
w = lambda s="": out.write(s + "\n")
pct = lambda v: "—" if v is None else f"{100 * v:.1f}%"
num = lambda v: "—" if v is None else (f"{v:,.0f}" if isinstance(v, (int, float)) else str(v))

w("<!-- TABLE A -->")
w("| kind | chunks | % chunks | % chars | length median | length p90 | items median | multi-item % chunks | multi-item % chars | all markers % chunks | paragraphs % chunks |")
w("|---|---|---|---|---|---|---|---|---|---|---|")
for k, v in c["by_kind"].items():
    w(f"| `{k}` | {v['chunks']:,} | {pct(v['share_of_chunks'])} | {pct(v['share_of_chars'])} | {num(v['len_median'])} | "
      f"{num(v['len_p90'])} | {num(v['items_median'])} | {pct(v['multi_item_share_chunks'])} | "
      f"{pct(v['multi_item_share_chars'])} | {pct(v['sens_all_markers_share_chunks'])} | {pct(v['sens_paragraphs_share_chunks'])} |")
t = c["total"]
w(f"| **all** | {t['chunks']:,} | 100% | 100% | {num(t['len_median'])} | {num(t['len_p90'])} | {num(t['items_median'])} | "
  f"{pct(t['multi_item_share_chunks'])} | {pct(t['multi_item_share_chars'])} | {pct(t['sens_all_markers_share_chunks'])} | "
  f"{pct(t['sens_paragraphs_share_chunks'])} |")

O = ["hit_delivered", "budget_failure", "ranking_beyond_10", "ranking_absent_from_deep"]
w()
w("<!-- TABLE B1 -->")
w("| outcome | strict (56) | with marginal (57) | query_ids |")
w("|---|---|---|---|")
for o in O:
    w(f"| {o.replace('_', ' ')} | {b['query_outcomes_strict'][o]} | {b['query_outcomes_all'][o]} | "
      f"{', '.join(str(q) for q in b['query_ids_by_outcome'][o])} |")


def etable(tag, d, first):
    w()
    w(f"<!-- {tag} -->")
    w(f"| {first} | gold entries | delivered | budget failure | beyond 10 | absent from deep | gold-chunk length median | anchor length median | anchor share of chunk (median) | multi-item entries |")
    w("|---|---|---|---|---|---|---|---|---|---|")
    for k, v in d.items():
        w(f"| `{k}` | {v['entries']} | {v['hit_delivered']} | {v['budget_failure']} | {v['ranking_beyond_10']} | "
          f"{v['ranking_absent_from_deep']} | {num(v['chunk_len_median'])} | {num(v['anchor_len_median'])} | "
          f"{pct(v['anchor_share_median'])} | {v['multi_item_entries']} |")


etable("TABLE B2", b["by_gold_kind"], "gold-chunk kind")
etable("TABLE B3", b["by_gold_multi_item"], "gold chunk")
etable("TABLE B4", b["by_gold_chunk_len"], "gold-chunk length")
w()
w("<!-- TABLE B5 -->")
w("| entry outcome | gold entries | gold-chunk length median | anchor length median | anchor share median | multi-item share |")
w("|---|---|---|---|---|---|")
for k, v in b["by_entry_outcome"].items():
    w(f"| {k.replace('_', ' ')} | {v['entries']} | {num(v['chunk_len_median'])} | {num(v['anchor_len_median'])} | "
      f"{pct(v['anchor_share_median'])} | {pct(v['multi_item_share'])} |")
w()
w("<!-- TABLE B6 -->")
w("| queries | n | delivered | budget failure | beyond 10 | absent from deep | nDCG@10 mean (incl. marginal) |")
w("|---|---|---|---|---|---|---|")
for k, v in b["by_query_any_gold_multi"].items():
    w(f"| {k} | {v['queries']} | {v['hit_delivered']} | {v['budget_failure']} | {v['ranking_beyond_10']} | "
      f"{v['ranking_absent_from_deep']} | {v['ndcg10_mean']} |")
w()
w("<!-- TABLE B7 -->")
w("| kind | top-10 slots | % of slots | share of the first 4,000 characters | length median | multi-item share |")
w("|---|---|---|---|---|---|")
comp = x["top10_composition"]["by_kind"]
f4 = x["first_4000_chars_by_kind"]
for k in sorted(comp, key=lambda k: -f4.get(k, 0)):
    v = comp[k]
    w(f"| `{k}` | {v['slots']} | {pct(v['share_of_slots'])} | {pct(f4.get(k, 0))} | {num(v['len_median'])} | {pct(v['multi_item_share'])} |")
w()
w("<!-- TABLE B8 -->")
w("| query_id | gold rank (limit 10) | gold kind | gold multi-item | characters before the gold chunk | anchor offset inside the gold chunk | chunks above | of which multi-item | their length median |")
w("|---|---|---|---|---|---|---|---|---|")
for r in x["budget_failures"]:
    w(f"| {r['query_id']} | {r['gold_rank10']} | `{r['gold_kind']}` | {'yes' if r['gold_multi'] else 'no'} | "
      f"{r['chars_before_gold']:,} | {r['anchor_offset_in_chunk']:,} | {r['n_above']} | {r['above_multi']} | {num(r['above_len_median'])} |")
out.close()
print("ok")
