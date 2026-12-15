"""Front B step 1, corpus part: how many chunks share the RRF fusion key of search.ts:911-913,
`${source_file}::${chunk_text.substring(0, 50)}` (JavaScript: first 50 UTF-16 code units).
Usage: python3 -I fb_key_census.py <db> <census-chunks.tsv> <out.json>
Opens the DB read-only and immutable. Writes aggregates only (counts by kind), no text, no ids."""
import collections, json, os, sqlite3, sys

db, census_p, out = sys.argv[1:4]
if not os.path.isfile(db):
    sys.exit(f"no such file: {db}")
con = sqlite3.connect(f"file:{db}?mode=ro&immutable=1", uri=True)

kind = {}
with open(census_p) as f:
    next(f)
    for ln in f:
        p = ln.rstrip("\n").split("\t")
        kind[int(p[0])] = p[1]


def js_prefix50(s):
    # JavaScript String.prototype.substring(0, 50): 50 UTF-16 code units (a surrogate pair may be cut)
    return (s or "").encode("utf-16-le", "surrogatepass")[:100]


groups = collections.defaultdict(list)
n = 0
for cid, sf, txt in con.execute("SELECT id, source_file, chunk_text FROM chunks"):
    n += 1
    groups[(sf, js_prefix50(txt))].append((cid, txt))

colliding = {k: v for k, v in groups.items() if len(v) >= 2}
chunks_in = sum(len(v) for v in colliding.values())
# a chunk "differs" when some other chunk under its key has a different full text
differ_chunks = 0
differ_keys = 0
identical_keys = 0
by_kind = collections.Counter()
by_kind_differ = collections.Counter()
sizes = collections.Counter()
for v in colliding.values():
    texts = [t for _, t in v]
    sizes[min(len(v), 10)] += 1
    distinct = len(set(texts))
    if distinct == 1:
        identical_keys += 1
    else:
        differ_keys += 1
    for cid, t in v:
        k = kind.get(cid, "unknown")
        by_kind[k] += 1
        if sum(1 for x in texts if x != t) > 0:
            differ_chunks += 1
            by_kind_differ[k] += 1

res = {
    "chunks": n, "distinct_keys": len(groups), "colliding_keys": len(colliding),
    "chunks_in_colliding_keys": chunks_in,
    "colliding_keys_all_texts_identical": identical_keys, "colliding_keys_with_distinct_texts": differ_keys,
    "chunks_sharing_key_with_a_different_text": differ_chunks,
    "colliding_key_size_hist_capped_10": dict(sorted(sizes.items())),
    "max_key_size": max((len(v) for v in colliding.values()), default=0),
    "chunks_in_colliding_keys_by_kind": dict(by_kind.most_common()),
    "chunks_sharing_key_with_a_different_text_by_kind": dict(by_kind_differ.most_common()),
}
json.dump(res, open(out, "w"), indent=1)
print(json.dumps({k: v for k, v in res.items() if not isinstance(v, dict)}))
