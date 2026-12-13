"""Part A census of the snapshot: kind, length and item counts per chunk; aggregates per kind.
Usage: python3 -I census.py <db> <per-chunk.tsv> <agg.json>
Per-chunk output holds ids, kinds and numbers only (no text, no file names); it stays on the research host."""
import json, os, re, sqlite3, statistics, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from item_rule import count_items  # noqa: E402
from kinds import kind_of, KIND_ORDER  # noqa: E402

db, out_tsv, out_json = sys.argv[1:4]
if not os.path.isfile(db):
    sys.exit(f"no such file: {db}")
con = sqlite3.connect(f"file:{db}?mode=ro&immutable=1", uri=True)
cols = {r[1] for r in con.execute("PRAGMA table_info(chunks)")}
ct = "chunk_type" if "chunk_type" in cols else "NULL"

rows = []
with open(out_tsv, "w") as f:
    f.write("id\tkind\tsection\tlen\titems\titems_all\tparagraphs\n")
    for cid, sf, sec, ctype, txt in con.execute(
            f"SELECT id, source_file, section, {ct}, chunk_text FROM chunks"):
        k = kind_of(sf or "", sec, ctype)
        n = len(txt or "")
        p, a, g = count_items(txt)
        rows.append((k, n, p, a, g))
        f.write(f"{cid}\t{k}\t{sec or ''}\t{n}\t{p}\t{a}\t{g}\n")


def q(xs, p):
    xs = sorted(xs)
    if not xs:
        return None
    i = (len(xs) - 1) * p
    lo, hi = int(i), min(int(i) + 1, len(xs) - 1)
    return round(xs[lo] + (xs[hi] - xs[lo]) * (i - lo), 1)


def agg(sub):
    n = len(sub)
    chars = sum(r[1] for r in sub)
    def share(idx, thr=3):
        m = [r for r in sub if r[idx] >= thr]
        return (round(len(m) / n, 4) if n else None,
                round(sum(r[1] for r in m) / chars, 4) if chars else None)
    sp, cp = share(2)
    sa, ca = share(3)
    sg, cg = share(4)
    return {
        "chunks": n, "chars": chars,
        "len_median": q([r[1] for r in sub], 0.5), "len_p90": q([r[1] for r in sub], 0.9),
        "items_median": q([r[2] for r in sub], 0.5), "items_p90": q([r[2] for r in sub], 0.9),
        "multi_item_share_chunks": sp, "multi_item_share_chars": cp,
        "sens_all_markers_share_chunks": sa, "sens_all_markers_share_chars": ca,
        "sens_paragraphs_share_chunks": sg, "sens_paragraphs_share_chars": cg,
        "len_median_multi": q([r[1] for r in sub if r[2] >= 3], 0.5),
        "len_median_single": q([r[1] for r in sub if r[2] < 3], 0.5),
    }


by = {}
for k in KIND_ORDER:
    sub = [r for r in rows if r[0] == k]
    if sub:
        by[k] = agg(sub)
other = sorted({r[0] for r in rows} - set(KIND_ORDER))
for k in other:
    by[k] = agg([r for r in rows if r[0] == k])
res = {"total": agg(rows), "by_kind": by}
for k, v in by.items():
    v["share_of_chunks"] = round(v["chunks"] / len(rows), 4)
    v["share_of_chars"] = round(v["chars"] / res["total"]["chars"], 4)
json.dump(res, open(out_json, "w"), indent=1)
print(json.dumps(res["total"]))
for k, v in by.items():
    print(f"{k:28s} n={v['chunks']:6d} ({v['share_of_chunks']:.3f}) med={v['len_median']} p90={v['len_p90']} "
          f"items_med={v['items_median']} multi={v['multi_item_share_chunks']} multi_chars={v['multi_item_share_chars']}")
