# Stage D of the leg-ablation protocol (search arms) and the U1 smoke

Protocol: `PROTOCOL.md` (v2.1, frozen 2026-12-08). Package: nox-mem **3.11.5** from npm, installed into its own
prefix on the research host, tarball sha1 `f46b012cca3aca9a4e823f6fa891b9b33aa8bcd1` (checked). Code:
`stage_d_arm.mjs` (driver, one process per question and arm), `recompute.mjs` (offline recomputer),
`stage_d.py` (orchestrator and gates), `fixtures_d.mjs` (switch fixtures), `u1.py` + `u1_ingest.mjs` (U1 writer,
ingest, gates, projection), `analyze.py` (stage D analysis added), `collect_results.py`; tests `test_stage_d.py`.
Small results: `stageD-results/`. Traces, stores and logs stay on the research host under `/root/leg-ablation/`
(sha256 manifest `stageD/MANIFEST-SHA256.txt`).

**Every number below is exploratory and post-selection**: the 500 LongMemEval_S questions were used to choose
3.11.3 (rc5) and to measure it (LME_S). Intervals are paired bootstrap, seed 42, 10,000 resamples, 95%,
unadjusted, as LME_S §5; the paired SD is in parentheses. Nothing here is a claim about new questions, and no
configuration is chosen for release (§10). Mem0 arms are named in full: **M0** = Mem0 2.0.10 on raw turns
(`infer=False`, hybrid); **M0-off** = Mem0's dense leg alone on raw turns; **B-sess** = FTS5 over whole sessions.

## Gates (§6), in the order run

| Gate | Result |
|---|---|
| Restore | Reused from stage 0 (PASS, 58,371 files). Before **every** disposable copy (5,500 package runs: the 3.11.3 reconstruction, A0 without and with trace, and the eight other 3.11.5 package arms, 500 each) the preserved `snapshot.db` was hashed and compared with the restore manifest: 0 mismatches. |
| Vectors | PASS, 500/500. The scored valid N-3.11.3 attempt of each question has one finite 3,072-component `query_vector` (sha256 of its float64 bytes recorded) and an unambiguous historical `req_chars`. The expected request was reconstructed by running the preserved 3.11.3 package against the offline interceptor; in every 3.11.5 run the request body equals the reconstructed body byte for byte, its length equals the historical `req_chars`, and the KNN parameter equals the historical one. No other request was made. |
| H0 | PASS, 500/500: 3.11.5 defaults with the replayed vectors give the LME_S N-3.11.3 ordered unit ids, sessions, scores and `match_type`. (The 3.11.3 reconstruction also reproduces LME_S, 500/500.) |
| T | PASS, 500/500: A0 with `NOX_SEARCH_TRACE` equals A0 without it. |
| Store identity | PASS: snapshot hash before each copy; LME_S G6 logical identity of the copy equal to the ingest record at open and unchanged after the search, in all 5,500 runs (0 integrity exits). |
| G5 (source) | PASS: every listed chunk id resolves to a persisted session file of its question, in every arm. |
| G8 (legs) | PASS: 500/500 `valid` in each of the nine package arms; FTS and dense legs `ran` (one FTS batch, no expansion), SQL-level and trace-level leg instruments agree; offline arms `inherited` from valid A0 traces. No technical failure, so the complete-pairs sensitivity equals the main analysis. |
| Offline parity | PASS, 500/500: the recomputer at W = 1, k = 60 reproduces A0's final list (ids, order, sessions, scores, `match_type`). R-w2, R-k10, L-sem-p and L-fts-p are therefore reported. |
| NEG | PASS: store inventory (500 stores) has every chunk `chunk_type='other'` and null `source_date`, `section`, `section_boost`, `source_type`; NEG equals A0, 500/500. |
| Switch fixtures | PASS, 25/25 checks (`switch-fixtures.json`): a 21st FTS match enters with F1 and is counted by the offline opportunity count; L1, L2 and L4 drop a planted chunk that is kept when the layer is skipped; L3 (which at `limit = n` can only bench and refill, i.e. reorder) moves a planted note ahead of benched lessons and keeps the order when skipped; the package with `NOX_RRF_W_SEM=2` and `NOX_RRF_K=10` equals the recomputer's R-w2 and R-k10 and inverts the fused order; the fixture's fused order holds an RRF tie (first insertion); NEG's switches change a boosted chunk's FTS and dense scores; injected errors (`prepare` throws, `all` throws, empty vector index, embedding failure) become `sql_error` / `fallback` and a `technical_failure` with no list; a non-dummy key is refused. |
| Real-question opportunities | Reported, not a gate. F1: 499/500 questions have more than 20 FTS matches (median 158) with A0's `MATCH`, join and parameters and no `LIMIT`; 0 boundary ties on raw `bm25` at positions 20/21. Dedupe in A0's traces: L1 dropped 25,346 ids (500 questions), L2 0, L3 0, L4 15,945 ids (500 questions). Fusion-key collisions (two ids under one `source_file::chunk_text[0:50]` key) in 389 questions (median 1 key, max 8). L-raw covers every mapped chunk in 500/500 stores; its distances equal the KNN distances for every id (max abs difference 0). |

## Results (session-view nDCG@10 unless stated; n = 500 in every arm, all `valid`)

| Arm | nDCG@10 session | native | Hit@10 | Recall@10 |
|---|---|---|---|---|
| A0 (3.11.5 defaults = N-3.11.3) | 0.9119 | 0.8898 | 0.992 | 0.9605 |
| L-sem (dense list as it enters fusion) | 0.9483 | 0.9140 | 0.996 | 0.9915 |
| L-raw (exact L2 scan, float32 query) | 0.9483 | 0.9140 | 0.996 | 0.9915 |
| L-fts (FTS list as it enters fusion) | 0.8853 | 0.8522 | 0.982 | 0.9459 |
| L-sem-p (dense list only, through fusion, cut, dedupe) | 0.8761 | 0.8522 | 0.996 | 0.9925 |
| L-fts-p (FTS list only, through fusion, cut, dedupe) | 0.8770 | 0.8518 | 0.982 | 0.9459 |
| F1 (`NOX_FTS_CANDIDATES` = units) | 0.8745 | 0.8506 | 0.994 | 0.9806 |
| D1 / D2 / D3 (one layer skipped) | 0.9119 | 0.8898 | 0.992 | 0.9605 |
| D4 | 0.9119 | 0.8859 | 0.992 | 0.9605 |
| D-all | 0.9119 | 0.8848 | 0.992 | 0.9605 |
| F1×D-all | 0.8745 | 0.8456 | 0.994 | 0.9806 |
| R-w2 (W_SEM = 2, offline) | 0.9124 | 0.8852 | 0.996 | 0.9806 |
| R-k10 (k = 10, offline) | 0.9437 | 0.9190 | 0.998 | 0.9839 |
| NEG (every boost off; control) | 0.9119 | 0.8898 | 0.992 | 0.9605 |
| *M0 (reference, LME_S)* | 0.9269 | 0.8783 | 0.990 | 0.9599 |
| *M0-off (reference, LME_S)* | 0.9612 | 0.9067 | 0.998 | 0.9908 |
| *B-sess (reference, LME_S)* | 0.8997 | 0.8997 | 0.990 | 0.9519 |

### Each arm − A0

| Contrast | session nDCG@10 | native nDCG@10 | Recall@10 |
|---|---|---|---|
| L-sem − A0 | +0.0365 [+0.0222; +0.0510] (0.166) | +0.0242 [+0.0092; +0.0393] (0.173) | +0.0310 [+0.0194; +0.0435] |
| L-raw − A0 | +0.0365 [+0.0222; +0.0510] (0.166) | +0.0242 [+0.0092; +0.0393] (0.173) | +0.0310 [+0.0194; +0.0435] |
| L-fts − A0 | −0.0266 [−0.0415; −0.0121] (0.168) | −0.0376 [−0.0536; −0.0222] (0.178) | −0.0146 [−0.0234; −0.0060] |
| L-sem-p − A0 | −0.0358 [−0.0529; −0.0186] (0.197) | −0.0376 [−0.0548; −0.0204] (0.197) | +0.0320 [+0.0202; +0.0447] |
| L-fts-p − A0 | −0.0349 [−0.0486; −0.0216] (0.154) | −0.0380 [−0.0528; −0.0240] (0.163) | −0.0146 [−0.0234; −0.0060] |
| F1 − A0 | −0.0373 [−0.0492; −0.0255] (0.135) | −0.0392 [−0.0503; −0.0279] (0.129) | +0.0201 [+0.0108; +0.0303] |
| D1, D2, D3 − A0 | 0 exactly (0.000) | 0 exactly | 0 exactly |
| D4 − A0 | 0 exactly (0.000) | −0.0039 [−0.0050; −0.0029] (0.012) | 0 exactly |
| D-all − A0 | 0 exactly (0.000) | −0.0050 [−0.0065; −0.0037] (0.016) | 0 exactly |
| F1×D-all − A0 | −0.0373 [−0.0492; −0.0255] (0.135) | −0.0442 [−0.0554; −0.0328] (0.129) | +0.0201 [+0.0108; +0.0303] |
| R-w2 − A0 | +0.0005 [−0.0078; +0.0089] (0.097) | −0.0046 [−0.0125; +0.0034] (0.093) | +0.0201 [+0.0116; +0.0296] |
| R-k10 − A0 | +0.0318 [+0.0235; +0.0410] (0.098) | +0.0292 [+0.0212; +0.0378] (0.095) | +0.0234 [+0.0140; +0.0338] |
| NEG − A0 | 0 exactly (gate) | 0 exactly | 0 exactly |

Interaction `(F1×D-all − D-all) − (F1 − A0)`, session view: 0 exactly (paired SD 0.000), n = 500. Hit@10 and every
interval of every metric are in `stageD-results/stageD-report.json`.

D3 and D4 were declared structurally inert in the session view (§4) and are: their session-view difference is 0 on
every question. D1 and D2 are also 0 on every question in the session view; D4 and D-all change only the native
(unit) view.

### Position relative to the references (session view, paired, common intersection n = 500)

`A0 − M0` = −0.0150 [−0.0288; −0.0013] (0.157); `A0 − M0-off` = −0.0494 [−0.0643; −0.0345] (0.169);
`A0 − B-sess` = +0.0122 [−0.0019; +0.0268] (0.165).

| X | X − A0 | X − M0 | X − M0-off | X − B-sess |
|---|---|---|---|---|
| L-sem = L-raw | +0.0365 [+0.0222; +0.0510] | +0.0215 [+0.0057; +0.0376] (0.183) | −0.0129 [−0.0225; −0.0036] (0.109) | +0.0487 [+0.0322; +0.0653] (0.191) |
| R-k10 | +0.0318 [+0.0235; +0.0410] | +0.0168 [+0.0054; +0.0289] (0.136) | −0.0175 [−0.0285; −0.0062] (0.126) | +0.0440 [+0.0315; +0.0570] (0.146) |
| R-w2 | +0.0005 [−0.0078; +0.0089] | −0.0145 [−0.0296; +0.0012] (0.178) | −0.0489 [−0.0623; −0.0356] (0.153) | +0.0127 [−0.0034; +0.0290] (0.188) |
| L-fts | −0.0266 [−0.0415; −0.0121] | −0.0416 [−0.0535; −0.0302] (0.135) | −0.0760 [−0.0936; −0.0592] (0.195) | −0.0144 [−0.0236; −0.0055] (0.102) |
| F1 | −0.0373 [−0.0492; −0.0255] | −0.0523 [−0.0686; −0.0355] (0.190) | −0.0867 [−0.1023; −0.0714] (0.179) | −0.0251 [−0.0431; −0.0071] (0.209) |
| L-sem-p | −0.0358 [−0.0529; −0.0186] | −0.0508 [−0.0705; −0.0303] (0.229) | −0.0852 [−0.1001; −0.0703] (0.172) | −0.0236 [−0.0447; −0.0022] (0.244) |
| L-fts-p | −0.0349 [−0.0486; −0.0216] | −0.0499 [−0.0625; −0.0380] (0.142) | −0.0842 [−0.1021; −0.0673] (0.199) | −0.0227 [−0.0330; −0.0126] (0.117) |
| D1..D4, D-all | 0 | −0.0150 | −0.0494 | +0.0122 |

No additive decomposition: these marginal changes overlap and are not shares of any gap (§5, §9).

### Gold displacement, with the step (traced arms)

Of 948 gold sessions, A0 has 51 outside the top 10 sessions (as N-3.11.3 in stage 0). For **all 51**, the session
was already outside the top 10 in the **fused order**: in 46 at least one leg list had it in its top 10 sessions
(step `fusion`), in 5 neither leg did (`legs_both`). In no traced arm did any gold session change its session-view
rank at the `3n` cut or at any dedupe layer. F1: 24 outside the top 10 (20 `fusion`, 4 `legs_both`), with a lower
nDCG than A0, i.e. F1 keeps more gold sessions in the top 10 but ranks them lower. Per-question ranks per step stay
on the host (`stageD/w/displacement-per-question.json`).

### What the fusion key does (descriptive, from the traces)

L-sem-p passes the dense list alone through A0's fusion, cut and dedupe; since the cut (`3n`) keeps every key and
dedupe does not change the session view here, its loss against L-sem (−0.0722 in means) must come from the fusion
itself, and the arithmetic says how: a key that merges two ids of one file (same first 50 characters) adds two RRF
terms, so with one list it outranks every unmerged key. In 130 questions L-sem-p's first session differs from
L-sem's; in 118 of them its top unit is a merged key. This is a reading of the code on these stores, not a measured
causal effect.

### Stability (§5)

10,000 family resamples (471 base-id families, the 500 questions), the same draws for every arm; eligible arms: the
stage D arms with at least one executed question, NEG excluded (A0, L-sem, L-fts, L-sem-p, L-fts-p, L-raw, F1,
D1..D4, D-all, F1×D-all, R-w2, R-k10); common intersection = all 500. Share of resamples with the highest mean
(exact ties split): L-sem 0.397, L-raw 0.397 (identical session views, so every one of their wins is a tie between
them), R-k10 0.207, every other arm 0. No arm is declared best.

## U1 smoke (13 LME_S smoke questions; the full ingest was NOT started)

Turn files written from the blind LME_S input (line 1 the session's `[date=…]` line, line 2 `<role>: <turn text>`
with the LME_S one-line rendering, opaque 12-hex file names, turn → session map outside the ingested workspace);
ingest with nox-mem 3.11.5 defaults, network on, one reserving ledger (new, cap US$ 50).

| Gate | Result |
|---|---|
| U-unit | 6,280 turn files, 6,311 chunks: 0 files with 0 chunks, 6,257 with 1, 23 with 2+. "One chunk per turn" holds in 5 of the 13 questions. |
| G5 (U1) | PASS: turn files in bijection with the input's `(session key, turn index)`, each checked on role and content hash; every chunk resolves to exactly one turn file. The swap fixture (two sessions exchanged in the map) is detected in 13/13 questions. |
| U ingest | PASS: G1 (all chunks `other`, null date), G3 (each file's chunks equal the package's own preparation; one finite 3,072-d vector each; 23 files have 2+ chunks and every chunk got its vector, so the inline cap of 20 per file never bound), G4 (no stray file). |
| U1-hyb search (timing only) | 13/13 `valid`, request equal to the reconstruction, G5 0 errors, L-raw coverage 13/13. Scores from the smoke are not reported. |

Measurements (`u1-smoke-projection.json`):

| | Smoke (13 questions) |
|---|---|
| Embedding calls | 6,311 (all HTTP 200; 0 retries, 0 × 429, 0 × 5xx) |
| Characters sent (text) | 6,656,467 |
| Ledger (reservation-based: 4 chars/token, list price, × 1.2) | **US$ 0.300**, 6,311 reservations |
| Ingest time | 720 s wall with 4 workers (sum over stores 2,413 s; median 182 s per store); median call latency ~300 ms |
| Search time (U1-hyb) | median 3.8 s per search (max 6.1 s), 485 units median; 24 s median per driver process (copy, identity hashing, offline U1-sem / U1-raw) |

During the first ~8 minutes of the smoke ingest the stage D package arms were running on the same 8 cores; they
were then reniced to 19. The uncontended rate measured afterwards was ~10 calls/s with 4 workers.

### Projection for the full U1 ingest (500 questions, 246,595 turn files), for the owner's decision

| | Projection |
|---|---|
| Money | **~US$ 11.8** reserved (linear per turn file; reservation-based, not a bill); with the smoke, ~US$ 12.1 of the US$ 50 cap |
| Calls / characters | ~248,000 calls; ~261 M characters |
| Ingest time | **~6.9 h** (uncontended rate) to **~7.9 h** (smoke wall rate) with 4 workers; ~26 h of call time in series. More workers were not tested: the provider's rate limit at higher concurrency is unknown |
| U1 search arms | ~24 s per process ⇒ ~30 min per U1 arm with 7 workers (U1-hyb, which also yields U1-sem and U1-raw offline; U1-D4) |
| Disk | ~14 GB of U1 stores (373 MB for 13); free now 51 GB, so above the 20 GB floor |
| Not yet run | the document drift check (200 chunk texts by seed 42, re-embedded during the full ingest) |

## Document drift (PROTOCOL.md §4; reported, not a gate)

200 chunks were drawn with `numpy.random.default_rng(42).choice(len(pool), 200, replace=False)` (sorted) from a pool of
all 86,499 chunks of the 500 N-3.11.3 stores, ordered by (store key, chunk id). Each chunk text was re-embedded with the
nox-mem 3.11.5 document path (`embedDocument`, `RETRIEVAL_DOCUMENT`, 3,072 dimensions; `drift.py`, `drift_embed.mjs`),
every call reserved in the shared ledger under phase `u1-drift`, and compared by cosine with the vector stored in the
store's `snapshot.db` (opened read-only and immutable). Numbers: `stageD-results/u1-drift.json`.

| n valid / 200 | min | p1 | p5 | median | mean | max | < 0.999 | < 0.99 | failures |
|---|---|---|---|---|---|---|---|---|---|
| 200 | 0.9999999999999998 | 0.9999999999999998 | 0.9999999999999998 | 1.0 | 1.0 | 1.0000000000000002 | 0 | 0 | none |

The ledger delta for the phase is about US$ 0.026 (200 reservations). The result describes the provider's embeddings of
the same text at two dates; it says nothing about chunks that were not drawn.

## Assumptions made where the protocol is silent ("Assumido")

- **Network blocked** = every search process runs under `unshare -n` (no network namespace) and with `fetch`
  replaced by the offline interceptor; the provider key in those processes is a fixed dummy string (the package
  refuses to embed without one), checked by the driver. Only the U1 ingest gets the real key, from the tmux
  session's environment, never a file.
- **Vectors**: "the first `RETRIEVAL_QUERY` vector" is the scored attempt's `query_vector`; its sha256 is over the
  float64 little-endian bytes. The reconstruction runs the full `searchHybrid` of the preserved 3.11.3 package on a
  disposable copy (its final lists were also compared with LME_S: 500/500 equal).
- **H0 and T**: H0 is checked on A0 run with the trace off; T compares A0 with the trace on against it; the scored
  A0 is the traced run (identical by T).
- **F1's `n`** is `ingest-report.chunks` of the store, checked against `COUNT(*)` of the copy before the search.
- **F1 opportunity count**: the trace's own `MATCH` string and parameters, `ORDER BY bm25` without `LIMIT`, on the
  same copy after the search.
- **L3 fixture**: with `limit = n` the layer cannot drop, only bench and refill at the end; the planted case is a
  reorder, and "kept when skipped" means the layer's output equals its input.
- **Offline arms** are computed in the A0 process from the trace line just written (re-read from the file), with
  chunk rows from the same copy and the package's own `dedupe`; L-sem/L-fts use each leg's `returned` list and leg
  scores; L-raw uses `vec_distance_l2` (the `vec_chunks` table declares no metric, so L2), ties by chunk id.
- **Displacement step**: the first pipeline step (fused → cut → L1 → L2 → L3 → L4) at which a gold session leaves
  the top 10 sessions; when it is already out in the fused order, `fusion` if a leg list had it in its top 10,
  else `legs_both`.
- **Attempts**: as LME_S, up to 3 on a technical failure; an integrity exit is recorded and not retried (none
  occurred).
- **U1 serialization**: the turn text uses the LME_S one-line rendering (`\r`, `\n` → space) as the session files
  did; the turn index is the index among the turns kept in the blind input; the opaque name is
  `sha256("<store key>:<session key>:<turn index>")[:12]`.
- **U1 search in the smoke** was run only to measure search time and to check G5/G8 on U1 stores; its scores are
  not reported, and the U1 arms stay `not_executed` until the full ingest.
- **Stability** includes A0 and the offline arms; L-sem and L-raw are distinct arms with identical session views,
  so they split every win.
- The position table also lists N-3.11.3 as a sanity reference in the JSON (`A0 − N-3.11.3` = 0 on every question).

## Not covered

The full U1 ingest and the U1 arms (U1-hyb, U1-sem, U1-raw, U1-D4, their contrasts and U-unit breakdown), the
document drift check, and the second copy of traces and stores (§8: one copy on the research host with a sha256
manifest so far).
