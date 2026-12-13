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

All searches ran on 2026-12-13 between 14:20 and 14:53 UTC on the research host, each engine against its own isolated
copy; production's database was never opened.

| run | engine, copy | cells × 57 queries | searches (with warm-up and recheck) | errors | frozen-vector misses | MCP rebuild ≠ engine | wall |
|---|---|---|---|---|---|---|---|
| main | production `dist`, `db-prod` | 4 | 342 | 0 | 0 | 0 | 168 s |
| main | 3.11.6, `db-3116` | 27 | 1,653 | 0 | 0 | 0 | 793 s |
| salience arm | 3.11.6, `db-3116` | 4 | 342 | 0 | 0 | 0 | 148 s |
| parity diagnosis | production `dist`, `db-prod` | 2 | 228 | 0 | 0 | 0 | 102 s |
| mechanism check | 3.11.6, `db-3116` | 4 | 342 | 0 | 0 | 0 | 151 s |

- **Ruler**: resolved before any search (`resolve.log`: 81 resolved, 2 moved, 1 ambiguous-structural, 1
  ambiguous-duplicate, 0 unresolved; selftest PASS) and again after all runs on each copy, `db-3116` and `db-prod`
  (**exit 0** both); all three resolved maps equal the diagnostic's. 85 gold entries, 56 strict queries plus the marginal one; anchors located in 87
  (entry, id) pairs, 84 by the full anchor and 3 by the 160-character prefix.
- **Frozen vectors**: one deviation from the definitions, written into `run-frente-b.sh` before the main run: both
  engines received the **same** vector set (the one computed through 3.11.6's `embedText`), because the two engines'
  calls to the provider returned bit-identical vectors for only 35 of 57 queries (max element difference 0.0019). The
  production set was computed and compared, not used.
- **Determinism**: in every run the warm-up pass and the closing recheck of the default cell gave the same 57 ordered
  lists as the measured pass; the default cell of the salience and mechanism runs equals the main run's 57 / 57.
- **Reproduction against the diagnostic** (same dist and snapshot, the diagnostic's fresh embeddings): 51 of 57 ordered
  top-10 lists identical; the 6 others are the provider's vector jitter above.
- **Isolation**: row-count deltas over the 38 ordinary tables of each copy, before the embeddings and after the last
  run: `db-prod` `search_telemetry` +570 (= 342 + 228 searches), `provider_telemetry` +57 (the embedding step);
  `db-3116` `search_telemetry` +2,337 (= 1,653 + 342 + 342), nothing else (3.11.6 wrote no `provider_telemetry` row for
  its 57 embeddings). The decompressed snapshot's sha256 (`61d32aa0…`) is unchanged after all runs. Every
  `NOX_SEARCH_TRACE` file was removed by the harness and none is left on the host.
- **Legs**: in all 1,995 traced 3.11.6 searches (the trace exists only there) every FTS leg and the dense leg
  reported the state `ran`; no KNN clamp. The production engine's 570 searches had no errors and no frozen-vector
  miss, so no dense leg fell back.
- **Added after the definitions** (requested or needed once the main run had finished; labelled post hoc wherever
  they appear): the salience arm (owner's add-on request: production's `active` against `shadow`, computed but not
  applied, at limits 10 and 5, `trackAccess = false` everywhere); the parity diagnosis (the production engine with
  salience `shadow`); and a mechanism check (the deeper FTS pools and the depth cell with salience `shadow`). For them
  `fb_run.mjs` now restores every switch, `NOX_SALIENCE_MODE` included, to its start-of-process value before each cell;
  the main run used the version of commit `64ae47b6`, whose behaviour for the main plan is the same (its switches all
  started unset). Step 5's code was also corrected to screen every challenger against `P60`, as the rule says; the
  first version screened the depth grid against its own base.

## Results

### Summary

- **Engine parity is poor by the rule, and the cause is one mechanism.** Production and 3.11.6 return the same top-10
  *set* (median overlap 10) but the same *order* for only 14 of 57 queries. With salience `shadow` the two engines give
  identical lists for 57 / 57 queries at limit 10 and at limit 5: the whole gap is 3.11.4's salience change (the
  retention table read from the canonical module; production still carries its own copy). On this ruler production
  scores 0.4656 nDCG@10 and 3.11.6 0.4615. The research switches exist only in 3.11.6, so steps 1, 2 and 4 are
  measured on it; the cells production can run are reported for both engines.
- **Fusion key.** 16 of 57 queries have a key collision in the fused list, all 23 of them **same-leg** double
  contributions (zero across legs), 21 of them in the final top 10; one gold id is absorbed into another chunk's key.
  Keying by id changes the top-10 of exactly those 16 queries (top-1 in 6) and nothing else, for +0.0093 nDCG@10
  (7 wins, 1 loss) and one query less with an anchor in the 4k text: **inconclusive**.
- **RRF k = 10 and dense-only are dead here** (−0.005 / −0.007 and −0.196 nDCG; −6 and −17 queries delivered).
- **Delivery.** With the MCP's own renderer the 24,000-character budget never binds at limit 5 or 10 (no result cut
  at the default; every gold chunk in the list is delivered whole). What binds is the **list length**: the MCP
  default `limit = 5` puts an anchor in front of the agent for 29 of 56 queries, `limit = 10` for 44 (production
  engine: 46), at a median of ~11.6k rendered characters (p90 ~18k).
- **Pool depth** is the one ranking lever: the engine at `limit = 20` with the output cut to 10 (dense candidates into
  the fusion 40 → 80) adds +0.0365 nDCG@10 and +0.071 recall@10 at the default key, with no loss in hit delivered and
  +11% p95. A deeper **FTS** pool hurts at every depth, and still hurts with salience `shadow`.
- **Salience** (`active` → `shadow`): at limit 10 a wash (+0.004 on 3.11.6, −0.0004 on production), but 54 of 57
  top-10 orders change; at the MCP's limit 5, +0.031 to +0.033 nDCG and 29 → 33 queries with an anchor in the MCP text
  on both engines.

#### Step 0: engine parity

| cell | identical ordered top-10, prod vs 3.11.6 | top-10 set overlap, median of the rest | nDCG@10 strict prod / 3.11.6 | recall@10 prod / 3.11.6 | hit delivered 4k prod / 3.11.6 |
|---|---|---|---|---|---|
| `P60` | 14 / 57 | 10 | 0.4656 / 0.4615 | 0.7024 / 0.6756 | 39 / 40 |
| `P60_L5` | 33 / 57 | 4 | 0.3290 / 0.3265 | 0.4196 / 0.4107 | 25 / 25 |
| `P60_L20` | 18 / 57 | 10 | 0.4948 / 0.4980 | 0.7470 / 0.7470 | 40 / 40 |
| `P60_L40` | 19 / 57 | 10 | 0.4810 / 0.4822 | 0.7440 / 0.7381 | 38 / 37 |
| salience `shadow`, limit 10 / 5 | 57 / 57 and 57 / 57 | | | | |

#### Step 1: fusion-key collisions in the fused lists (3.11.6, P60, limit 10)

| measure | value |
|---|---|
| queries with at least one collision | 16 / 57 |
| collisions (fused keys fed by 2+ chunk ids) | 23 |
| … summing 2+ contributions from the same leg | 23 |
| … across legs only | 0 |
| … whose key is in the final top 10 | 21 |
| gold ids absorbed into another chunk's key | 1 (in 1 query) |
| prefix vs id (k 60): top-1 differs | 6 |
| … ordered top-5 differs | 15 |
| … ordered top-10 differs | 16 |
| … top-10 set differs | 16 |
| … lists differ without a collision (check, must be 0) | 0 |

#### Step 2: key × RRF k (3.11.6, output 10)

| cell | key | RRF k | nDCG@10 strict | Δ vs P60 | with marginal | recall@10 | zero-hit | hit delivered 4k (56) | wins / losses vs P60 | hit gained / lost | identical top-10 vs P60 | p95 ms |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| `P60` | prefix | 60 | 0.4615 | — | 0.4596 | 0.6756 | 12 | 40 | — | — | — | 483.5 |
| `P10` | prefix | 10 | 0.4569 | -0.0046 | 0.4544 | 0.6577 | 12 | 34 | 8 / 7 | 0 / 6 | 23 | 521.1 |
| `I60` | id | 60 | 0.4708 | +0.0093 | 0.4693 | 0.6845 | 12 | 39 | 7 / 1 | 0 / 1 | 41 | 503.5 |
| `I10` | id | 10 | 0.4545 | -0.0070 | 0.4521 | 0.6488 | 13 | 34 | 8 / 7 | 0 / 6 | 22 | 507.6 |
| `D` | id, W_FTS = 0 | 60 | 0.2659 | -0.1956 | 0.2612 | 0.3571 | 33 | 23 | 6 / 31 | 1 / 19 | 0 | 526.4 |

Key main effect (strict nDCG averaged over k): {'prefix': 0.4592, 'id': 0.4627}; best key: `id`.

#### Salience arm (added after the rule; trackAccess = false; same copy)

| engine, limit | nDCG@10 strict active → shadow | recall@10 | hit delivered 4k | queries with an anchor in the MCP text (24k) | top-1 differs | ordered top-10 differs | top-10 set differs | wins / losses |
|---|---|---|---|---|---|---|---|---|
| 3.11.6, 10 | 0.4615 → 0.4652 | 0.6756 → 0.6905 | 40 → 40 | 44 → 45 | 5 | 54 | 43 | 12 / 3 |
| 3.11.6, 5 (MCP default) | 0.3265 → 0.3596 | 0.4107 → 0.4911 | 25 → 26 | 29 → 33 | 12 | 46 | 37 | 9 / 5 |
| production, 10 | 0.4656 → 0.4652 | 0.7024 → 0.6905 | 39 → 40 | 46 → 45 | 6 | 54 | 38 | 13 / 6 |
| production, 5 (MCP default) | 0.3290 → 0.3596 | 0.4196 → 0.4911 | 25 → 26 | 29 → 33 | 10 | 43 | 32 | 8 / 4 |

#### Step 3: delivery (gold entries delivered / 85 · queries with some anchor delivered / 56 strict)

| engine, cell | in_list | mcp_24k | full_4k | full_24k | window_4k | window_24k | rendered chars median / p90 | results cut by the MCP |
|---|---|---|---|---|---|---|---|---|
| 3.11.6, `P60_L5` | 39 · 29 | 39 · 29 | 33 · 25 | 39 · 29 | 34 · 27 | 34 · 27 | 5982 / 9677 | 0 |
| 3.11.6, `P60` | 60 · 44 | 60 · 44 | 52 · 40 | 60 · 44 | 54 · 41 | 54 · 41 | 11657 / 18222 | 0 |
| 3.11.6, `I60_L5` | 39 · 29 | 39 · 29 | 33 · 25 | 39 · 29 | 34 · 27 | 34 · 27 | 6088 / 9677 | 0 |
| 3.11.6, `I60` | 60 · 44 | 60 · 44 | 51 · 39 | 60 · 44 | 53 · 40 | 54 · 41 | 11230 / 18921 | 1 |
| production, `P60_L5` | 38 · 29 | 38 · 29 | 32 · 25 | 38 · 29 | 33 · 27 | 33 · 27 | 6212 / 9431 | 0 |
| production, `P60` | 62 · 46 | 62 · 46 | 50 · 39 | 62 · 46 | 54 · 42 | 56 · 43 | 11541 / 17763 | 0 |

Median evidence-window length over the P60 lists: 504.5 characters.

#### Step 4: pool depth, key id (step 2's best)

| F (FTS SQL) | L (engine limit) | FTS → fusion | dense → fusion | nDCG@10 strict | Δ vs P60 | hit delivered 4k | recall@10 | p50 ms | p95 ms | p95 vs P60 | wins / losses vs own base | legs not ran |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 20 | 10 | 20 | 40 | 0.4708 | +0.0093 | 39 | 0.6845 | 428.3 | 503.5 | +4% | base | 0 |
| 20 | 20 | 20 | 80 | 0.5104 | +0.0489 | 40 | 0.7440 | 471.5 | 593.8 | +23% | 9 / 7 | 0 |
| 20 | 40 | 20 | 160 | 0.5116 | +0.0501 | 40 | 0.7381 | 581.3 | 659.4 | +36% | 9 / 11 | 0 |
| 40 | 10 | 20 | 40 | 0.4085 | -0.0530 | 34 | 0.6488 | 430.8 | 534.9 | +11% | 0 / 19 | 0 |
| 40 | 20 | 40 | 80 | 0.4593 | -0.0022 | 36 | 0.7292 | 469.6 | 579.9 | +20% | 6 / 23 | 0 |
| 40 | 40 | 40 | 160 | 0.4517 | -0.0098 | 35 | 0.7202 | 581.6 | 701.8 | +45% | 5 / 26 | 0 |
| 80 | 10 | 20 | 40 | 0.3625 | -0.0990 | 27 | 0.5536 | 440.6 | 543.5 | +12% | 1 / 23 | 0 |
| 80 | 20 | 40 | 80 | 0.4133 | -0.0482 | 31 | 0.6488 | 463.9 | 569.1 | +18% | 3 / 24 | 0 |
| 80 | 40 | 80 | 160 | 0.4047 | -0.0568 | 31 | 0.6220 | 570.6 | 709.7 | +47% | 4 / 28 | 0 |

L3 confound (limit 10, L3 skipped): nDCG 0.4764, hit 39, recall 0.6994; identical ordered top-10 vs base 38 / 57; wins / losses 2 / 0.

#### Step 4: pool depth, key prefix (the default)

| F (FTS SQL) | L (engine limit) | FTS → fusion | dense → fusion | nDCG@10 strict | Δ vs P60 | hit delivered 4k | recall@10 | p50 ms | p95 ms | p95 vs P60 | wins / losses vs own base | legs not ran |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 20 | 10 | 20 | 40 | 0.4615 | +0.0000 | 40 | 0.6756 | 420.1 | 483.5 | +0% | base | 0 |
| 20 | 20 | 20 | 80 | 0.4980 | +0.0365 | 40 | 0.7470 | 472.0 | 536.1 | +11% | 8 / 11 | 0 |
| 20 | 40 | 20 | 160 | 0.4822 | +0.0207 | 37 | 0.7381 | 576.3 | 678.3 | +40% | 9 / 14 | 0 |
| 40 | 10 | 20 | 40 | 0.3941 | -0.0674 | 33 | 0.6220 | 429.1 | 527.0 | +9% | 0 / 20 | 0 |
| 40 | 20 | 40 | 80 | 0.4420 | -0.0195 | 37 | 0.7113 | 468.0 | 564.0 | +17% | 6 / 24 | 0 |
| 40 | 40 | 40 | 160 | 0.4115 | -0.0500 | 32 | 0.6577 | 581.4 | 676.5 | +40% | 4 / 27 | 0 |
| 80 | 10 | 20 | 40 | 0.3474 | -0.1141 | 26 | 0.5179 | 435.9 | 507.2 | +5% | 1 / 24 | 0 |
| 80 | 20 | 40 | 80 | 0.3877 | -0.0738 | 29 | 0.6071 | 464.8 | 587.2 | +21% | 2 / 28 | 0 |
| 80 | 40 | 80 | 160 | 0.3857 | -0.0758 | 26 | 0.6220 | 602.9 | 782.7 | +62% | 3 / 31 | 0 |

L3 confound (limit 10, L3 skipped): nDCG 0.4671, hit 40, recall 0.6905; identical ordered top-10 vs base 39 / 57; wins / losses 2 / 0.

#### Mechanism check (post hoc): FTS depth and depth with salience shadow (3.11.6, key prefix)

| cell | nDCG@10 strict | Δ vs shadow P60 (S60) | Δ vs P60 | hit delivered 4k | recall@10 | p95 ms |
|---|---|---|---|---|---|---|
| `S_F40_L10` | 0.4357 | -0.0295 | -0.0258 | 37 | 0.6577 | 501.6 |
| `S_F80_L10` | 0.3850 | -0.0802 | -0.0765 | 30 | 0.5893 | 543.5 |
| `S_F20_L20` | 0.4878 | +0.0226 | +0.0263 | 40 | 0.7202 | 535.4 |

#### Step 5: the screen as fixed (every challenger at output 10 against P60)

| challenger | Δ nDCG@10 strict | Δ hit delivered 4k | Δ recall@10 | p95 vs P60 | verdict |
|---|---|---|---|---|---|
| `P10` | -0.0046 | -6 | -0.0179 | +8% | looks_dead |
| `I60` | +0.0093 | -1 | +0.0089 | +4% | inconclusive |
| `I10` | -0.0070 | -6 | -0.0268 | +5% | looks_dead |
| `D` | -0.1956 | -17 | -0.3185 | +9% | looks_dead |
| `Gi_F20_L20` | +0.0489 | +0 | +0.0684 | +23% | inconclusive |
| `Gi_F20_L40` | +0.0501 | +0 | +0.0625 | +36% | inconclusive |
| `Gi_F40_L10` | -0.0530 | -6 | -0.0268 | +11% | looks_dead |
| `Gi_F40_L20` | -0.0022 | -4 | +0.0536 | +20% | looks_dead |
| `Gi_F40_L40` | -0.0098 | -5 | +0.0446 | +45% | looks_dead |
| `Gi_F80_L10` | -0.0990 | -13 | -0.1220 | +12% | looks_dead |
| `Gi_F80_L20` | -0.0482 | -9 | -0.0268 | +18% | looks_dead |
| `Gi_F80_L40` | -0.0568 | -9 | -0.0536 | +47% | looks_dead |
| `Gp_F20_L20` | +0.0365 | +0 | +0.0714 | +11% | merits_confirmation |
| `Gp_F20_L40` | +0.0207 | -3 | +0.0625 | +40% | inconclusive |
| `Gp_F40_L10` | -0.0674 | -7 | -0.0536 | +9% | looks_dead |
| `Gp_F40_L20` | -0.0195 | -3 | +0.0357 | +17% | looks_dead |
| `Gp_F40_L40` | -0.0500 | -8 | -0.0179 | +40% | looks_dead |
| `Gp_F80_L10` | -0.1141 | -14 | -0.1577 | +5% | looks_dead |
| `Gp_F80_L20` | -0.0738 | -11 | -0.0685 | +21% | looks_dead |
| `Gp_F80_L40` | -0.0758 | -14 | -0.0536 | +62% | looks_dead |
| `P60_noL3` | +0.0056 | +0 | +0.0149 | -1% | inconclusive |
| `I60_noL3` | +0.0149 | -1 | +0.0238 | +3% | inconclusive |

| delivery window | recovered | lost | verdict |
|---|---|---|---|
| `P60_L5_4k` | 2 | 0 | merits_confirmation |
| `P60_L5_24k` | 0 | 2 | looks_dead |
| `P60_4k` | 1 | 0 | inconclusive |
| `P60_24k` | 0 | 3 | looks_dead |
| `I60_L5_4k` | 2 | 0 | merits_confirmation |
| `I60_L5_24k` | 0 | 2 | looks_dead |
| `I60_4k` | 1 | 0 | inconclusive |
| `I60_24k` | 0 | 3 | looks_dead |

### Step 5: screen, challengers, dead ideas

**The rule as fixed** passes exactly one ranking challenger and one delivery variant:

1. **Dense pool depth** (`Gp_F20_L20`: engine `limit = 20`, output cut to 10; dense candidates into the fusion 40 → 80,
   KNN k 80 → 160, pre-dedupe cut 30 → 60, L3 cap 6 → 12; key, RRF k and FTS pool unchanged): +0.0365 nDCG@10,
   +0.0714 recall@10, hit delivered ±0, p95 +11%. The L3 relaxation inside it is worth +0.006 at limit 10 (L3 skipped:
   18 of 57 top-10 change), so most of the gain is the pool. The same depth with key id gains more (+0.0489) but its
   p95 is +23%, over the 20% guard; on the production engine (prefix, production salience) +0.0292 nDCG, +1 query
   delivered, p95 +22%. Its p95 is over the 20% guard in two of the three readings, and a p95 over 57 searches is the
   third largest value: the confirmation has to measure latency with repetitions.
2. **Evidence window at a 4k budget, limit 5**: recovers 2 queries, loses none. It is weak (2 queries, one budget and
   limit), inconclusive at limit 10 (1 recovered), and **dead at the MCP's 24k budget**, where it loses 2 to 3 queries
   and recovers none: only a surface with a tight budget (the brief, not the MCP) could use it.

**Outside the rule** (post hoc on a post-hoc screen; for the owner to decide whether either replaces a slot above):

| reading | 3.11.6 | production engine | note |
|---|---|---|---|
| MCP `limit` 5 → 10: queries with an anchor in the MCP text (of 56) | 29 → 44 (gained 16, lost 1) | 29 → 46 (gained 18, lost 1) | the largest lever measured here; rendered text stays under the 24k budget |
| salience `shadow` at limit 5: Δ nDCG@10 / Δ recall@10 / queries in the MCP text | +0.0331 / +0.0804 / 29 → 33 (gained 7, lost 3) | +0.0306 / +0.0715 / 29 → 33 | passes the rule's thresholds at limit 5 on both engines; a wash at limit 10 |

The limit change is not a ranking change: it hands the agent more text, and whether the agent uses it is Front A's
question (utility), not a ruler's. The salience reading removes the whole salience delta, so it cannot say whether the
pre-fusion `access_count` inflation (quick check of 2026-12-13) or another component carries the loss at limit 5.

**Looks dead on this ruler**: RRF k = 10 with either key; dense-only; a deeper FTS SQL pool at any engine limit
(F 40 / 80: −0.002 to −0.114 nDCG, −3 to −14 queries delivered; with salience `shadow` still −0.030 and −0.080, so it
is the boost re-sort of a larger FTS pool, not salience alone); and the evidence window at the MCP's 24k budget.

**Inconclusive**: fusion key id (+0.0093, −1 query delivered); skipping dedupe L3 (+0.006 / +0.015); salience
`shadow` at limit 10; dense depth at key id (`limit = 20`: +0.0489, p95 +23%); `limit = 40` at the default FTS pool
(+0.0501 at key id and +0.0207 at prefix, with p95 +36% and +40% and, at prefix, −3 queries delivered: no better than
`limit = 20` for twice the dense pool).

## Limits

- **n = 57 (56 strict), post hoc, one ruler.** No difference above is an estimate. The gold of ruler v3 was drawn from
  the legs' own top 40 under the configuration of its day: cells that surface chunks outside that pool are scored as
  misses on chunks nobody judged (not judged ≠ wrong), which favours configurations close to the default and penalises
  depth and other keys more than a fresh pool would.
- **Two of the readings were not in the definitions** (salience arm, mechanism check), and the "outside the rule"
  table applies the rule's thresholds to a limit the rule did not name. They are leads, not results.
- **nDCG at limit 5** is computed with the same ideal as at limit 10 (`min(|gold|, 10)`) over at most 5 results; compare
  values only within a limit.
- **Latency** is one host, one process per run, frozen vectors (no network), rotated cell order; p95 over 57 searches.
  The research host is known to be throttled by its hypervisor after hours of sustained CPU; every run here lasted at
  most 14 minutes.
- **Salience `shadow`** removes the whole delta. `access_count` in the snapshot already carries the pre-fusion bumps of
  every past search, so `active` here is production's ranking as of the snapshot, not a clean salience.
- **The evidence window** uses a fixed term heuristic computed offline from the query; the engine has no such
  renderer.
- **Delivered is not used.** Every delivery figure is text placed in front of the agent; none measures whether the
  agent reads or acts on it.

## Files

- `audits/2026-12-13-frente-b-search-replays.json`: every aggregate above (output of `fb_analyze.py`, identical by
  sha256 to the research host's `agg.json`; counts, means, medians and `query_id`s only).
- `audits/2026-12-13-frente-b-search-replays/`: `run-frente-b.sh` (steps `resolve`, `counts`, `embed`, `run`,
  `salience`, `mech`, `prodsal`, `census`, `analyze`, `sha`), `make_plans.py` (the cells), `fb_embed.mjs` (frozen
  vectors), `fb_run.mjs` (the engines' own `searchHybrid` and MCP renderer), `fb_key_census.py` (step 1, corpus),
  `fb_analyze.py` (steps 0–5), `fb_tables.py` (the tables of this report, from the JSON).
- Per-query working files (ids, ranks, per-query values, run outputs) stay on the research host under `/root/frente-b/`
  and on the owner's Mac.
