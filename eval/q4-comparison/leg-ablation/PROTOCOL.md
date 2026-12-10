# Protocol: where nox-mem 3.11.3 loses rank on LongMemEval_S (unit, legs, fusion, filters), a diagnostic study

Status: **v2.1, approved by the owner on 2026-12-08 at 15:07 BRT ("aprovo") and frozen on `main` before any
stage 0 computation or scored call. Nothing run.** Any later change is a dated amendment in §12. Owner's decisions (2026-12-08): study approved
("5. de acordo", ~14h BRT), unit granularity included ("6. vamos colocar no estudo"), cap US$ 50 and nox-mem 3.11.5
with switches ("2. ok", "3. ok", 14:14 BRT), second review round ("2. sim", 14:38 BRT), third round ("pode ir pra rodada 3", 14:58 BRT). Three rounds of two voices:
v0 challenged (Codex and Kimi, "redesign"), v1 reviewed (both "approve after the listed changes"), v2 checked (both "freeze
after the listed changes", operational only). Opinions and receipts outside the repository
(`~/Backups/prereg-leg-ablation-2026-12-08/voices-v0/`, `voices-v1/`, `voices-v2/`); v0, v1 and v2 are in git history; §11 lists what changed and why.

## 0. Why, and what is to be explained

In the LongMemEval_S study (`../lme-s/RESULTS.md`), on the 500 questions with session-view nDCG@10:

| Contrast | Difference [95% CI] |
|---|---|
| N-3.11.3 − Mem0 2.0.10 raw turns (`infer=False`, hybrid) (M0) | −0.0150 [−0.0288; −0.0013] |
| same, native view | +0.0115 [−0.0034; +0.0267] |
| N-3.11.3 − B-sess (FTS5 over whole sessions) | +0.0122 [−0.0019; +0.0268], no difference shown |
| M0 − M0-off (Mem0's dense leg alone on raw turns, mean 0.9612, the highest), exploratory | −0.0344 [−0.0490; −0.0205] |

Among the contrasts with N-3.11.3, only the first is a shown difference, and its sign depends on the view; the
last row is a shown difference between two Mem0 arms. The study asks a diagnostic question, not a confirmatory one:
on these 500 questions, which parts of the 3.11.3 pipeline move the order of the evidence sessions, and how far
each change moves nox-mem relative to M0, M0-off and B-sess. The code of 3.11.3 (identical to 3.11.4 in
`search.ts`, `search-dedup.ts`, `ingest.ts`) has fixed choices the LME_S study could not vary: FTS `LIMIT 20` per
query before boosts (`search.ts:505-516`; mean 173 chunks per store, 86,499 units in 500 stores; 88.5 is the
median returned), RRF with k = 60 and equal weight (`search.ts:728-730, 817-829`), fusion keyed by
`source_file + "::" + chunk_text[0:50]` (`search.ts:824`), a cut to `max(3n, 15)` and a 4-layer dedupe without a
switch (`search.ts:849-854`, `search-dedup.ts:71-131`; for these stores at most 2 units per session), and chunking
at `##`/`###` with paragraph splits above 500 words, merging below 20 words and packing to 4,000 characters
(`ingest.ts:48-125`).

## 1. Question and scope

**Diagnostic question.** On the 500 LongMemEval_S questions, how does session-view nDCG@10 of nox-mem change when
one factor at a time is changed: the unit stored (session chunk, turn), the leg (dense, lexical, fused), the FTS
candidate cap, the fusion arithmetic, and each dedupe layer?

Every result is exploratory and conditional: these questions were used to choose 3.11.3 (rc5) and to measure it
(LME_S). No result here is a claim about new questions, and no configuration is chosen for release by this
protocol. **Confirmation is a separate pre-registration** (§10).

**Sources.** Per-question values come only from the preserved per-attempt files (`w-full/attempts`, `w-full/arms`,
the scorer table in `w-full/input`), restored from the LME_S preservation and checked against `FILES-SHA256.tsv`
before use; never from the aggregated `report.json`. Historical outputs and reconstructed traces are labelled as
such in every table.

## 2. Stage 0: analysis of the preserved run (no provider call)

1. **Reproduction, two targets.** (a) Per `(store_key, arm)` for the six LME_S arms, the analysis driver (§5)
   follows `w-full/state` to the scored attempt, reconciles its state and ordered units with `w-full/arms`, and
   recomputes the per-question metrics with the historical scorer's `score_arm`. (b) From those, it recomputes
   every per-arm mean, contrast and interval of `report.json` to the last digit. Any difference stops the study.
2. **Gold displacement.** Per question and arm (N-3.11.3, M0, M0-off, N-core, B-sess): rank of **every** gold
   session, units of the gold and distractor sessions above each, from the final rankings. The step that moved a session is
   reported only where a trace of that execution exists (stage D, reconstructed); for the historical references it
   is marked unavailable.
3. **First-occurrence control (M0, M0-off).** Population: the turns persisted in the M0 store map of each question,
   in canonical order (session key, turn index). (a) **Draw:** for each session one turn uniformly at random, seed
   42 per question with `numpy.random.default_rng`, the same turn for M0 and M0-off; the ranking is the M0/M0-off
   ranking restricted to drawn turns, order kept; a drawn turn absent from the ranking leaves its session absent;
   absent sessions are appended in ascending session key. Sensitivity: the mean over 100 draws (seeds 42-141).
   (b) **Median:** each session placed at the median rank of its returned turns (even count: the lower middle);
   ties by session key; sessions with no returned turn appended in key order. Both are descriptive; neither bounds
   causally how much of the lead is the number of units. Coverage (turns persisted, returned) is reported. Both are
   session-view analyses only: the collapsed lists carry no native (unit) view.
4. **Lexical unit control (B-chunk).** First the B-sess code (`../lme-s/bsess_arm.py`) re-run on the blind input
   must reproduce the LME_S B-sess list for 500/500 questions. Then, per question, an in-memory FTS5 index over the
   `chunk_text` persisted in the N-3.11.3 store (key outside the index), tokenizer `unicode61 remove_diacritics 2`,
   the same distinct query tokens joined by OR, `bm25()` ascending; ranked by `(bm25, session_key, chunk_id)`;
   session view by first occurrence; sessions without a match appended once in key order (also when the query has
   no token). Contrast B-chunk − B-sess. The difference measures the change of indexed document (length,
   document frequency, nox-mem's text preparation), not segmentation alone. Session view only: its tail holds one
   entry per unmatched session, not units.

Stage 0 decides nothing; it is reported first.

## 3. Package, query vectors, network and trace

Stage D runs on **nox-mem 3.11.5**, which adds switches whose defaults leave rankings unchanged:

- `NOX_FTS_CANDIDATES` (default 20): the FTS `LIMIT`;
- `NOX_DEDUP_SKIP` (default empty): comma list of dedupe layers to skip, `L1`..`L4`;
- `NOX_RRF_K` (default 60), `NOX_RRF_W_FTS`, `NOX_RRF_W_SEM` (default 1);
- `NOX_SEARCH_TRACE=<path>`: one JSON line per search, schema below.

**Query vectors.** The LME_S driver did not record request bodies; it kept, per attempt, the first
`RETRIEVAL_QUERY` vector of the call in `query_vector`. The vector used for a question is the one of its **scored
valid attempt** (identified by store key, arm N-3.11.3 and attempt number; smoke, canary and discarded attempts
excluded); it must be finite with 3,072 components, and its sha256 is recorded. The expected request is
**reconstructed** by running the preserved 3.11.3 package against an offline interceptor on the same question; the
3.11.5 request must equal that reconstructed body (model, task type, prepared text, dimension) and its
`req_chars` must equal the historical record. The interceptor then answers with the preserved vector. A missing or
ambiguous vector, or any unexpected request, blocks H0. Network access is blocked for every arm except the U1
ingest.

**Trace schema** (one line per search): store key, arm, effective `NOX_*` environment; the FTS query and parameters,
its ordered list (chunk id, raw `bm25` rank, score after boosts, flag for ties at the cut); the dense request,
its ordered list (chunk id, raw distance, score); the state of each leg (ran, empty with matches expected, SQL
error, fallback to FTS, switched off by design); for fusion, per key the representative id, every id merged under
it (collisions), each list's RRF contribution, and the fused order; the `preDedup` cut; for each dedupe layer its
input and output ids and each dropped id with the reason; the final list. Gate T: the final list with the trace on
equals the final list with it off, 500/500.

**Depths and replay rules.** `n` = `SELECT COUNT(*) FROM chunks` of the searched store, U1 included; every search is
`searchHybrid(query, n, false, undefined, …)` as in LME_S, so without a temporal filter the package asks `2n` of
FTS, `4n` of the dense leg and `8n` of the KNN. The offline recomputer walks the lists in the package's order (FTS
batch, then dense), keys by JavaScript `source_file + "::" + chunk_text.substring(0, 50)`, keeps the first
representative of a key, adds `w / (k + rank + 1)` for every occurrence with rank from zero, breaks RRF ties by
first insertion, cuts to `max(3n, 15)`, applies the package's score conversion and then a fresh dedupe. Its parity
with A0 is checked on ids, order, sessions, scores and `match_type`, and its fixtures include an RRF tie.

**Leg states.** Each leg of each search is one of: `ran` (list non-empty), `zero_matches` (FTS ran and returned no
row, a legitimate result, as the LME_S driver records it), `not_run` (a leg the arm requires did not run: technical
failure), `off_by_design` (the arm excludes it), `inherited` (offline arm reading a list from a valid A0 trace),
`sql_error` and `fallback` (technical failures).

## 4. Arms (stage D)

On disposable copies of the closed N-3.11.3 stores, with the vectors of §3:

| Arm | What changes from A0 | Reads as |
|---|---|---|
| A0 | nothing (3.11.5 defaults) | reference; H0 |
| L-sem, L-fts | the dense / FTS list **as it enters A0's fusion** (from A0's trace), scored alone | quality of one input list, without fusion, cut or dedupe |
| L-sem-p, L-fts-p | one list only, through A0's fusion, cut and dedupe (offline recomputer) | contribution of one leg to the pipeline |
| L-raw | exact full scan of the store's vectors by the `vec_chunks` distance metric, float32 query, ascending distance, ties by chunk id; every mapped chunk must have a finite distance | dense order without package scoring |
| F1 | `NOX_FTS_CANDIDATES` = units in the store | FTS cap; opportunity and boundary ties measured as in §6 |
| D1..D4 | `NOX_DEDUP_SKIP` = one layer each | marginal effect of each layer with the others on |
| D-all | all four layers skipped (the fusion key and the `3n` cut remain) | dedupe |
| F1×D-all | both | interaction, reported as `(F1×D-all − D-all) − (F1 − A0)` |
| R-w2, R-k10 | RRF with W_SEM = 2, and with k = 10, recomputed offline from A0's leg lists, then cut and **fresh** dedupe on the new order | fusion arithmetic |
| NEG | every boost off | invariance control (gate, §6); not in the stability count |

Declared in advance as structurally inert in the session view: **D4** in A0 (one file per session; removing the
per-file cap keeps each session's first occurrence in a maximum-depth search) and **D3** (all chunks `other`, list
of at most `n` distinct ids, limit `n`). They are run and reported; a difference from A0 in the session view is a
finding about the code, not an effect.

**Unit arms (representation intervention).** New ingest with 3.11.5 defaults; the driver writes one file per turn
from the blind LME_S input, with a fixed serialization: line 1 the session's `[date=…]` line, line 2
`<role>: <turn text>`, file name an opaque key; the unit → turn → session map lives outside the store. Changing the
unit also changes what a `source_file` is for fusion, L1 and L4, adds the repeated date, and embeds documents at a
new time; the result is read as a change of representation, not of chunking alone.

| Arm | Search |
|---|---|
| U1-hyb | A0's pipeline |
| U1-sem | L-sem on the U1 store |
| U1-raw | L-raw on the U1 store (the nox-mem counterpart of M0-off; Mem0's text preparation, task type, candidates and filters still differ) |
| U1-D4 | A0's pipeline with `NOX_DEDUP_SKIP=L4`; inert where a turn file holds one chunk, reported as such |

Document drift: 200 chunk texts drawn by seed 42 from the N-3.11.3 stores are re-embedded during the U1 ingest and
compared (cosine) with their stored vectors; reported, not a gate.

## 5. Outcomes and analysis

- **Analysis driver** `analyze.py`, versioned with tests before the first stage D call: it imports the metric and
  bootstrap functions of `../lme-s/scorer.py` unchanged, validates the new arm names, pairs by store key against
  the scorer table, and must pass stage 0 step 1 before computing anything new.
- Score: session-view nDCG@10; also native view, Hit@10, Recall@10. Interval as LME_S §5 (seed 42, 10,000
  resamples, ascending `question_id`), unadjusted, labelled exploratory. Paired SD reported for every contrast.
- Contrasts: each arm − A0; unit × search `U1-hyb − A0`, `U1-sem − L-sem`, `U1-raw − L-raw` and the difference
  `(U1-raw − L-raw) − (U1-hyb − A0)`; `F1×D-all` interaction; `B-chunk − B-sess`; `L-sem-p − A0`, `L-fts-p − A0`.
- **Position relative to the references** (M0, M0-off, B-sess, per question from their preserved attempts): for
  each reference R and arm X, report `A0 − R`, `X − A0` and `X − R`, paired. No additive decomposition: marginal
  changes overlap and are not summed into shares of a gap.
- Per arm: displacement of every gold session, and the step that moved it where the arm has a trace; unavailable
  for the historical references.
- **Stability**: 10,000 family resamples (base ids without `_abs`), the same draws for every eligible arm (§6); in each,
  the arm(s) with the highest mean get the credit, split equally on exact ties. Reported as shares; no arm is
  declared best.

## 6. Gates and execution states

| Gate | Passes when | On failure |
|---|---|---|
| Restore | restored files match `FILES-SHA256.tsv` | stop |
| Stage 0 step 1 | per-question reproduction of the LME_S report | stop |
| B-sess reproduction | 500/500 lists identical | B-chunk not run |
| Vectors (§3) | 500 valid vectors, requests equal the reconstruction | stop |
| H0 | 3.11.5 defaults with replayed vectors: ordered ids, sessions, scores and `match_type` equal the LME_S N-3.11.3 attempt, 500/500 | stop |
| T | trace on = trace off, 500/500 | stop |
| Offline parity | the offline recomputer at W = 1, k = 60 reproduces A0's final list, 500/500 | R-*, L-*-p not run |
| NEG | NEG = A0, 500/500, after the store inventory confirms `chunk_type='other'` and null `source_date`, `section`, `section_boost`, `source_type` | NEG divergence stops the study until explained |
| Switch fixtures | on synthetic fixtures with a planted opportunity: a 21st FTS match enters (F1); for each of L1-L4 a planted case is kept when the layer is skipped and dropped otherwise; W_SEM and k produce the predicted inversion; a boost active in the fixture changes with NEG's switches; injected errors (`prepare` throws, `all` throws, empty vector index, embedding failure) become recorded states, never a valid list | stop |
| Real-question opportunities | F1: an offline count per query with A0's `MATCH`, `JOIN`, parameters and filters and no `LIMIT`; an opportunity when the total exceeds 20; a boundary tie when a 21st match exists and the raw `bm25` at positions 20 and 21 are equal; A0's returned list is still the one scored. Each dedupe layer: ids it dropped in A0's trace | reported; no opportunity is "no opportunity", not a pass |
| Store identity | the preserved snapshot's hash before each copy is opened; on the disposable copy, the LME_S G6 logical identity before and after (the package writes `search_telemetry`, so bytes may change) | attempt invalid |
| G5 (source) | every listed chunk id resolves to a persisted `source_file` of the question; for U1, every chunk resolves to exactly one persisted turn file; the turn files are in bijection with the `(session_key, turn_index)` of the blind input (zero-chunk files included), each checked on role and content hash; per file, the persisted chunks are compared with the expected preparation of G3; checked also on a fixture that swaps two sessions | attempt invalid |
| G8 (legs) | each leg's state (§3) matches the arm's design: `zero_matches` is valid for FTS; `not_run` of a required leg, `sql_error`, `fallback`, or an empty dense list on a fully vectorized store is a technical failure; an `inherited` list is valid only if its source trace is | technical failure |
| U-unit | from the expected inventory: chunks per turn file 0 / 1 / 2+, per question; "one chunk per turn" is stated only for questions where every turn is exactly one chunk; the U1 contrasts are also reported on those questions | U1 arms reported with the breakdown |
| U ingest | LME_S G1, G3 and G4 as they apply to U1 (G2 tested 3.11.2 reusing 3.11.3's store and does not apply); every chunk has a finite vector (inline cap of 20 per file noted) | as LME_S |

**States.** `valid`; `technical_failure` (after the attempts of LME_S §4, scored zero as in the LME_S scorer, with
a complete-pairs sensitivity); `not_executed` (stopped by the cap, a gate or an interruption: no imputed zero, the
contrast is reported on the executed pairs with its n, never as 500 pairs). States are kept per `(store_key, arm)`:
if U1 stops, its `valid` and `technical_failure` pairs stay as found and the pairs it could not run are
`not_executed`; if the ingest stops before any scored U1 search, every U1 pair is `not_executed`. Each interaction and
each `A0 − R`, `X − A0`, `X − R` trio is computed on one common intersection of executed questions. Stability uses
the stage D arms with at least one executed question, NEG excluded, on their common intersection, and publishes the
arms, questions and families included; with no common intersection it is reported as not computable.

## 7. Cost and time

Stage 0 and every arm except U1 make no provider call. U1 needs one ingest; the LME_S ledger committed US$ 11.15
for the N-3.11.3 ingest, a reservation-based figure (4 characters per token, list price, 20% margin; the embedding
API reports no usage), not a measured bill; the repeated date line adds characters. A U1 smoke (13 questions)
counts characters, calls, retries, ingest time and search time separately and projects money and time for the full
ingest; the projection goes to the owner before the full ingest starts. **Cap: US$ 50** for this protocol, smoke
included, one reserving ledger (reservation before every call). If the cap, a failure or the owner stops U1, the U1
arms are `not_executed` and every other arm is reported.

## 8. Reporting and preservation

As LME_S §6: reported whatever the outcome; every sentence names its arm and carries the post-selection caveat;
Mem0 arms named in full; traces, stores and logs preserved outside git, two copies, sha256 manifest.

## 9. What this study cannot show

That any change improves retrieval on new questions; that a component explains the difference between systems
(Mem0's embedder call, text preparation and candidate limits are not varied); shares of a gap; answer quality;
anything about Mem0 with extraction.

## 10. Confirmation (next protocol, not this one)

A win of one configuration over nox-mem defaults on new conversations would support only that the configuration
ranks evidence sessions higher than the defaults in that population; it would not show that the gap with Mem0
closes, unless Mem0 is an arm, nor which layer causes the gain, unless a mechanism contrast is pre-specified. The
next protocol freezes, before inspecting any confirmatory result: the configuration and package; the baseline;
the data source, with an audit of overlap of questions **and evidence** with rc5 and LME_S; the unit of
independence and clustering; the primary outcome, hypothesis, margin, alpha and sidedness; the final size,
computed with the paired SD measured here and a sensitivity to population change (Codex's estimate: about 1,400 to
3,100 independent pairs to detect +0.015 with 80% power at SD 0.20 to 0.30, before clustering); failure handling;
the decision rule. The synthetic PT-BR corpus may be a secondary transfer test; its README states it is not a
measure of retrieval quality.

## 11. Changes, with the voice that asked

v0 → v1 (round 1):

| Change | Voice |
|---|---|
| Synthetic PT-BR confirmation removed; confirmation becomes a separate protocol | Codex, Kimi |
| No selection rule; stability by family resampling | Codex, Kimi |
| Stage 0 added (first-occurrence and lexical unit controls) | Codex |
| Leg arms scored as they enter A0's fusion; raw-distance arm | Codex, Kimi |
| FTS cap denominator corrected | Codex |
| Dedupe split by layer | Codex, Kimi |
| RRF variants recomputed offline | Codex |
| Boost arm turned into a control | Codex, Kimi |
| Dense U1 arm; U-unit; 4-turn window dropped | Codex, Kimi |
| H0 with replayed vectors; G5/G6/G8 for every search | Codex, Kimi |
| Cost stated as reservation-based; time from the U1 smoke | Codex, Kimi |

v1 → v2 (round 2):

| Change | Voice |
|---|---|
| §0 sentence corrected (M0 − M0-off is also a shown difference) | Codex |
| Per-question sources named (`attempts`, `arms`, scorer table), never `report.json`; stage 0 reproduction gate | Kimi, Codex |
| Replay by request body replaced by the scored valid attempt's vector plus a reconstructed request; network blocked | Codex, Kimi |
| First-occurrence and B-chunk algorithms fixed (population, seed, order, median, ties, absent); B-sess reproduction gate; B-chunk − B-sess | Codex, Kimi |
| Trace schema completed; trace on/off parity gate | Kimi, Codex |
| Isolated leg lists vs leg-through-pipeline arms; L-raw metric, ties and coverage fixed | Codex, Kimi |
| D3 and D4 declared structurally inert in advance; F1×D-all interaction formula; ties at the FTS cut | Kimi, Codex |
| Offline recomputer must reproduce A0 before R-* is used; fresh dedupe on the new order | Codex, Kimi |
| NEG made a gate with a store inventory; per-layer fixtures with planted opportunities; error injection; real-question opportunity counts | Kimi, Codex |
| U1 declared a representation intervention; serialization fixed; map chain bijection gate; U-unit per question with conforming-question sensitivity; document drift check | Codex, Kimi |
| Analysis driver reusing the scorer's functions; unit × search contrasts; position relative to M0, M0-off and B-sess without additive decomposition; every gold session tracked | Codex, Kimi |
| Execution states restored (`valid`, `technical_failure`, `not_executed`); store identity split into snapshot hash and logical identity of the copy | Kimi, Codex |
| §10 states what a future win could support and what the next protocol must freeze | Codex, Kimi |

v2 → v2.1 (round 3, operational):

| Change | Voice |
|---|---|
| Reproduction with two targets (per question via `state` → `arms` → `score_arm`; then the aggregates of `report.json`); step of displacement only where a trace exists | Codex |
| U1 source gate: bijection between turn files and input turns (zero-chunk files included), each chunk to one file; G2 does not apply to U1 | Codex, Kimi |
| F1 opportunity counted before the cap, with boundary ties on raw `bm25` | Codex |
| Depths, offline replay rules (order, key, ties, cut, score conversion) and leg states fixed | Codex |
| Stage 0 controls and B-chunk declared session-view only | Codex |
| States kept per pair when U1 stops; common intersections for interactions, trios and stability | Codex |

## 12. Amendments

**Amendment 1 (2026-12-09, approved by the owner at 22:51 BRT, "aprovo"), written before any U1 score was
computed or read.** The full U1 ingest ended with 500/500 valid stores and the U1 gates passed (G5 with the swap
fixture, U ingest, U-unit: 246,595 turn files, 0 with zero chunks, 795 with two or more, 247,697 chunks). In the U1
searches, 128 of 500 U1-hyb and U1-D4 searches are technical failures with the same cause: at maximum depth the
package asks the vec0 index for k = 8n nearest neighbours, and sqlite-vec refuses k above 4,096, so in every store
with more than 512 chunks the dense leg falls back to FTS (`[WARN] Semantic search failed, falling back to FTS: k
value in knn query too large`), which G8 records as a technical failure.

(a) Those U1-hyb and U1-D4 searches stay technical failures, scored zero with the complete-pairs sensitivity of §6;
U1-sem (the dense list as it enters U1-hyb's fusion) inherits their state.
(b) U1-raw does not use the package's KNN: by §4 it is an exact full scan of the store's vectors. It is computed for
all 500 questions by that scan, offline, with its own state, independent of U1-hyb's.
(c) The vec0 limit is reported as a finding about the package: any search with `limit` above 512 loses its dense
leg without an error to the caller.
