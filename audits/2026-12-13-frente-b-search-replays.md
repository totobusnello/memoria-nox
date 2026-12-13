# Front B: exploratory search replays on the production ruler (v3)

2026-12-13. Exploratory, offline, on isolated copies of the production snapshot. Nothing changes in production or in
the package defaults. Owner's request (2026-12-13 11:07 BRT): «faz o que sugeriu e comeca pela A e B em paralelo».
The findings only pick at most two challengers for a later pre-registered confirmation on a new ruler.

**Why.** The notes-chunking diagnostic merged today (`audits/2026-12-13-notes-chunking-diagnostic.md`) found the
context budget binding on every query, 6 of 11 gold entries ranked beyond 10 coming back with deeper candidate pools,
and an RRF fusion keyed by `source_file` plus the first 50 characters of the chunk. Three external reviews of the same
day (Codex §3 items 2–4 and §4.2, Kimi items 3–5, Grok §1 items 2–4 and §3) asked for four cheap replays before any
new ruler: the fusion-key census, a key × RRF-k factorial, delivery measured the way the MCP delivers, and pool depth
with the output held fixed.

**Privacy.** The corpus is the owner's private notes and this repository is public. Everything below is aggregates and
`query_id`s. No chunk text, anchor, file name, chunk id or query text enters this repository; per-query working files
stay on the research host and on the owner's Mac.

## Definitions (fixed and committed before any number was computed)

### Corpus, copies, engines

- **Snapshot**: the same `daily-main` snapshot of 2026-12-13 used by the diagnostic (sha256 `61d32aa0…` of the
  decompressed file, checked before and after). Two copies under the research host's `/root/frente-b/`, one per engine:
  `db-prod.db` and `db-3116.db`. Production's database is never opened.
- **E-prod**: the production `dist/` copied for the diagnostic (814 files byte-identical to production by sha256).
  It has no research switches (`grep` finds none of `NOX_RRF_K`, `NOX_FUSION_KEY`, `NOX_FTS_CANDIDATES`,
  `NOX_RRF_W_*`, `NOX_DEDUP_SKIP`, `NOX_SEARCH_TRACE`); its candidate sizes are the same expressions as 3.11.6
  (FTS SQL `LIMIT 20`, `2 × limit` per FTS leg, `4 × limit` semantic with KNN `k = 8 × limit`, pre-dedupe cut
  `max(3 × limit, 15)`).
- **E-3116**: nox-mem 3.11.6 installed from npm (`dist.integrity sha512-r2HJjSPd…`), with `better-sqlite3` 12.11.1 and
  `sqlite-vec` 0.1.10-alpha.1 pinned to production's versions (the native `vec0.so` and `better_sqlite3.node` are
  byte-identical to the ones the diagnostic ran). On open, 3.11.6 migrates the copy's `meta.schema_version` 18 → 20;
  its v19/v20 column additions already exist in the snapshot, and with `OPENCLAW_WORKSPACE` set its standalone
  key-rebase does not run, so no `source_file` changes. Every switch below is read at call time, so one process runs
  every E-3116 cell against one copy.
- **Common setup** (as the diagnostic and D78): `env -i`, explicit `NOX_DB_PATH` and `OPENCLAW_WORKSPACE`, production's
  search switches (`NOX_SALIENCE_MODE=active`, `NOX_SECTION_BOOST_MODE=active`, `NOX_MUTEX_QUERY_ENTITY_THRESHOLD=2`,
  `NOX_RERANKER_MODE=off`), query expansion off, `searchHybrid(query, limit, trackAccess = false, …)`.
- **Query embeddings, frozen**: each of the 57 query vectors is computed once with the real provider
  (`gemini-embedding-001`, `RETRIEVAL_QUERY`) through each engine's own `embedText`; the two engines' vectors are
  compared element by element. Every search then receives the frozen vector through the engines' own test seam
  (`__setEmbedForTests`), so every cell sees the same 57 vectors and the dense leg runs the real KNN. The search runs
  carry no API key: a search whose vector is missing would fail its dense leg, and the trace would record it as a
  fallback (counted below, never hidden).
- **Trace** (`NOX_SEARCH_TRACE`, E-3116 only, isolated copy only): after each search the harness reads the appended
  line, keeps ids, ranks, list names, leg states and counts, and truncates the file; the raw file (which holds query
  text and key strings) is deleted at the end of the process.

### Ruler and scoring

- PT-BR golden set v3 (private, sha256 `bf278f93…`), resolved on `db-3116.db` before any search by
  `eval/resolve-gold-anchors.py` (sha256 `add09e2c…`). Exit non-zero stops the audit. The resolved map must equal the
  diagnostic's.
- **nDCG@10 strict**: the D78 harness's formula (binary relevance of the gold ids, ideal = `min(|gold|, 10)` ones), mean
  over the 56 `accepted` queries; the value with the `accepted_marginal` query (57) is reported next to it.
- **recall@10**: the harness's formula (gold ids in the first 10 / `min(|gold|, 10)`), mean over the 56 strict queries.
- **Output fixed at 10**: every metric reads the first 10 ids the engine returns (all of them when it returns fewer).
- **Gold entry**: one ruler gold entry (85 over the 57 queries), resolved to one or more ids; its anchor is located in
  each id's chunk text by the diagnostic's `anchor_span` (resolver normalisation mapped back to raw offsets; the
  160-character prefix span when only the prefix matches).
- **hit delivered (BEAM 4k)**: the diagnostic's renderer: the `chunk_text` of the first 10 results joined by `"\n\n"`
  in rank order; a query is a hit when some gold anchor ends within the first 4,000 characters (code points).
- Paired reading against the default cell: number of queries whose strict nDCG@10 is higher, lower, equal.

### Step 0: engine parity

- E-prod and E-3116 at defaults (`limit = 10`, frozen vectors), each on its own copy. Count the queries whose ordered
  top-10 id lists are identical; for the rest report the top-10 set overlap and the first divergent rank, and both
  engines' nDCG@10.
- Reproduction check: E-prod with frozen vectors against the diagnostic's own `limit = 10` run (fresh embeddings, same
  dist and snapshot): identical ordered lists out of 57.
- **Parity is good** if at least 55 of 57 ordered lists are identical and the strict nDCG@10 differs by at most 0.005;
  otherwise it is poor, and the steps E-prod can run (defaults, and `limit` changes) are reported for both engines.

### Step 1: fusion-key census

- **Key**: `source_file + "::" + chunk_text.substring(0, 50)` with JavaScript semantics (first 50 UTF-16 code units),
  the expression at `search.ts:911–913`.
- **Corpus**: chunks, distinct keys, keys shared by two or more chunks, chunks in such keys, and how many of those share
  the key with a chunk whose full text differs (the rest are byte-identical duplicates); colliding chunks by the
  diagnostic's kinds.
- **Per query** (E-3116, default, `limit = 10`, from the trace's fusion keys): a fused key is a **collision** when two or
  more distinct chunk ids fed it. Count the queries whose fused candidate list has at least one collision, and the
  collisions that sum two or more contributions from the **same leg** (the same list, e.g. two dense ranks) versus
  across legs.
- **Effect**: key `prefix` against key `id`, both at RRF k = 60, `limit = 10`: queries whose top-1 id, ordered top-5 or
  ordered top-10 differ, and whose top-10 set differs. Check: a query without collision must give identical lists
  under both keys. **Gold absorbed**: gold ids merged, in the prefix run, into a key represented by another chunk.

### Step 2: key × RRF k, output 10

Cells at `limit = 10`: `P60` (key prefix, k 60: the default), `P10` (prefix, k 10), `I60` (id, 60), `I10` (id, 10), and
the dense-only reference `D` (`NOX_RRF_W_FTS=0`, key id, k 60; FTS candidates still enter the fusion with score 0).
Metrics: nDCG@10 strict (and with the marginal query), recall@10, zero-hit queries, hit delivered (BEAM 4k), paired
wins/losses against `P60`. **Best key**: the key with the higher strict nDCG@10 averaged over k ∈ {60, 10}; a
difference under 0.0005 keeps `prefix`.

### Step 3: delivery the way the MCP delivers

- Searches at `limit = 5` (the MCP default) and `limit = 10`, default configuration (the real MCP); repeated for the
  step-2 winner if it is not the default (labelled secondary). `limit` changes the candidate pools, so these are
  separate searches, not a cut of one list.
- **Unit**: gold entries (anchors) and queries (some anchor delivered).
- **Renderers**, for each returned list:
  - *in list*: the gold chunk is returned at all (ceiling for that list);
  - *MCP 24k*: the engine's own `formatResultsForAgent` (24,000-character body budget, prefix cut, at least 400
    characters per result; headers and separators outside the budget). The harness rebuilds the string from the
    per-result delivered lengths and requires it to equal the engine's output; an anchor is delivered when it lies
    entirely inside its result's delivered body (UTF-16 units, as JavaScript counts);
  - *full 4k / full 24k*: the BEAM concatenation (whole chunks, `"\n\n"`) with a hard cut at 4,000 or 24,000;
  - *window 4k / window 24k*: the evidence-window variant below, concatenated the same way and cut the same way.
- **Evidence window** (computed offline, from the query held in memory only): W = 800 code points. Query terms: the
  distinct tokens of the resolver-normalised query split on non-alphanumerics, of length ≥ 3, minus a fixed list of
  PT-BR/EN function words (in `fb_analyze.py`). For each returned chunk longer than W, candidate windows start every 50
  code points from 0 to `len − W` (plus `len − W`); the window's score is the number of distinct query terms present as
  whole tokens in its normalised text; the best is the highest score, earliest on ties. Chunks of at most W characters
  are kept whole. An anchor is delivered when it lies entirely inside its chunk's window and ends within the budget.

### Step 4: pool depth, output fixed at 10

- Key = step 2's best key, RRF k = 60. Nearest grid the switches allow: `NOX_FTS_CANDIDATES` F ∈ {20, 40, 80} (the FTS
  SQL `LIMIT`) × engine `limit` L ∈ {10, 20, 40}, output = the first 10 returned ids. There is no switch for the dense
  pool, so it is set through L: dense candidates into the fusion `4L` ∈ {40, 80, 160} (KNN k `8L`); FTS candidates into
  the fusion `min(F, 2L)` (at L = 10 a larger F only changes which 20 survive the boost re-sort); pre-dedupe cut `3L`.
- **Confound, measured**: dedupe layer L3 caps one `chunk_type` at `ceil(0.6 L)` results (6, 12, 24), so a larger L
  also relaxes L3 inside the first 10; the other layers are greedy in rank order and commute with the cut. Reported:
  the queries whose first 10 at L = 10 change when L3 alone is skipped (`NOX_DEDUP_SKIP=L3`, one extra cell per key),
  and that cell's metrics, as the size of the confound.
- Metrics: nDCG@10 strict, hit delivered (BEAM 4k), recall@10, p50/p95 latency of `searchHybrid` (query vector served
  frozen, so no network: FTS, KNN, fusion, dedupe), and every search where a leg did not run (trace state other than
  `ran`).
- Order: one warm-up pass of the default cell, discarded; then, query by query, every cell in a rotated order; the
  default cell runs again at the end and must give the same lists.

### Step 5: screening rule (fixed now; a screen, not a test)

Against the default cell on this ruler, a challenger **merits a pre-registered confirmation** if: strict nDCG@10 ≥ +0.02
or hit delivered ≥ +2 queries (≈ 3.5 pp of 56), with hit delivered not lower by more than 1 query, recall@10 not lower
by more than 0.01, and p95 latency not higher by more than 20%. At most two pass: largest nDCG gain first, then the one
that changes fewer mechanisms. A delivery variant merits confirmation if it recovers at least 2 queries at the same
budget and loses none. An idea **looks dead on this ruler** if its nDCG gain is ≤ 0 and its hit-delivered gain is ≤ 0;
anything else is **inconclusive**. n = 57, post hoc, ruler gold drawn from the legs' own top 40: no interval is an
estimate here, and nothing below generalises without the confirmation.

### Isolation and acceptance

- Row counts of every ordinary table of each copy before and after; allowed deltas: `search_telemetry` (one row per
  search), `provider_telemetry` (one row per real embedding call, embedding step only), E-3116's `meta` rewrite
  (`schema_version`, row count unchanged). The snapshot's sha256 is checked after all runs.
- The diff is grepped for every anchor, query and gold file name of the ruler (`privacy_grep.py` of the diagnostic);
  the hit counts are reported.

## Run

_Filled in after the runs._

## Results

_Filled in after the runs._

## Limits

_Filled in after the runs._

## Files

`audits/2026-12-13-frente-b-search-replays.json` (aggregates only) and `audits/2026-12-13-frente-b-search-replays/`
(scripts). Per-query working files stay on the research host under `/root/frente-b/` and on the owner's Mac.
