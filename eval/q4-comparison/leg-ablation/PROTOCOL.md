# Protocol: where nox-mem 3.11.3 loses rank on LongMemEval_S (unit, legs, fusion, filters), a diagnostic study

Status: **v1, draft for review. Not approved, nothing run.** Owner's decisions (2026-12-08): study approved
("5. de acordo", ~14h BRT), unit granularity included ("6. vamos colocar no estudo"), cap US$ 50 and nox-mem 3.11.5
with switches ("2. ok", "3. ok", 14:14 BRT). v0 was challenged by Codex and Kimi (both "redesign"; opinions and
receipts outside the repository, `~/Backups/prereg-leg-ablation-2026-12-08/voices-v0/`); §11 lists what changed.

## 0. Why, and what is to be explained

In the LongMemEval_S study (`../lme-s/RESULTS.md`), on the 500 questions with session-view nDCG@10:

| Contrast | Difference [95% CI] |
|---|---|
| N-3.11.3 − Mem0 2.0.10 raw turns (`infer=False`, hybrid) (M0) | −0.0150 [−0.0288; −0.0013] |
| same, native view | +0.0115 [−0.0034; +0.0267] |
| N-3.11.3 − B-sess (FTS5 over whole sessions) | +0.0122 [−0.0019; +0.0268], no difference shown |
| M0 − M0-off (Mem0's dense leg alone on raw turns, mean 0.9612, the highest) | −0.0344 [−0.0490; −0.0205] |

Only the first is a shown difference, and its sign depends on the view. The study therefore asks a diagnostic
question, not a confirmatory one: on these 500 questions, which parts of the 3.11.3 pipeline move the order of
the evidence sessions, and how much of the distance to M0 and M0-off each accounts for. The code of 3.11.3
(identical to 3.11.4 in `search.ts`, `search-dedup.ts`, `ingest.ts`) has fixed choices the LME_S study could not
vary: FTS `LIMIT 20` per query before boosts (`search.ts:505-516`; mean 173 chunks per store, 86,499 units in 500 stores), RRF with k = 60 and
equal weight (`search.ts:728-730, 817-829`), fusion keyed by `source_file` + first 50 characters
(`search.ts:824`), a 4-layer dedupe without a switch (`search-dedup.ts:71-131`; for these stores at most 2 units per
session), and chunking at `##`/`###` with paragraph splits above 500 words, merging below 20 words and packing to
4,000 characters (`ingest.ts:48-125`).

## 1. Question and scope

**Diagnostic question.** On the 500 LongMemEval_S questions, how does session-view nDCG@10 of nox-mem change when
one factor at a time is changed: the unit stored (session chunk, turn), the leg (dense, lexical, fused), the FTS
candidate cap, the fusion arithmetic, and each dedupe layer?

Every result is exploratory and conditional: these questions were used to choose 3.11.3 (rc5) and to measure it
(LME_S). No result here is a claim about new questions, and no configuration is chosen for release by this
protocol. **Confirmation is a separate pre-registration** (§10): written after this study, sized from the effects
and paired SDs it measures, on English conversation data independent of rc5 and LME_S.

## 2. Stage 0: replay of the preserved run (no provider call)

From the LME_S preservation (`../lme-s/results/MANIFESTO-LASTRO.json`), before any new call:

1. Per question and arm (N-3.11.3, M0, M0-off, N-core, B-sess): rank of the first gold session, units of the gold
   and of the distractor sessions above it, and the step that placed it (leg rank, fusion, dedupe) where logged.
2. **First-occurrence control.** The session view keeps the best-ranked unit of each session, so an arm storing
   more units per session gives each session more draws. Recompute M0 and M0-off with one unit per session drawn
   by a fixed rule (seed 42) and with the session's median unit rank, to bound how much of their lead is the
   number of units.
3. **Lexical unit control.** The same FTS5 configuration as B-sess (query, tokenizer, ties, absent sessions)
   over the N-3.11.3 chunks instead of whole sessions, scored in the session view.

Stage 0 decides nothing; it is reported first and is the reference for reading stage D.

## 3. Package, replay of query vectors, and switches

Stage D runs on **nox-mem 3.11.5**, which adds switches whose defaults leave rankings unchanged:

- `NOX_FTS_CANDIDATES` (default 20): the FTS `LIMIT`;
- `NOX_DEDUP_SKIP` (default empty): comma list of dedupe layers to skip, `L1`..`L4`;
- `NOX_RRF_K` (default 60), `NOX_RRF_W_FTS`, `NOX_RRF_W_SEM` (default 1);
- `NOX_SEARCH_TRACE=1`: writes, per search, the FTS list, the dense list (ids, ranks, raw distances), the fused
  list, and the ids each dedupe layer dropped, to a file outside the store.

**Query vectors are replayed, not re-requested**: the driver answers each embedding request with the vector
preserved from the LME_S run for that question (matched by request body), so arms differ only by the factor
studied, not by provider drift. A request with no preserved vector is a technical failure, not a new call.

## 4. Arms (stage D)

On byte-identical copies of the closed N-3.11.3 stores, with replayed query vectors:

| Arm | What changes from A0 | Factor |
|---|---|---|
| A0 | nothing (3.11.5 defaults) | reference; H0 |
| L-sem | the dense list **as it enters A0's fusion** (from the trace), scored alone | leg |
| L-fts | the FTS list as it enters A0's fusion, scored alone | leg |
| L-raw | exact KNN by raw distance over the store's vectors, no boosts, no fallback | leg, without package scoring |
| F1 | `NOX_FTS_CANDIDATES` = units in the store | FTS cap |
| D1..D4 | `NOX_DEDUP_SKIP` = one layer each (`L1`, `L2`, `L3`, `L4`) | each dedupe layer |
| D-all | all four layers skipped | dedupe |
| F1×D-all | both | interaction |
| R-w2, R-k10 | RRF recomputed **offline from the traced lists** with W_SEM = 2, and with k = 10 | fusion arithmetic |
| NEG | every boost off | negative control: expected identical to A0 on this corpus (`chunk_type='other'`, `source_date`, `section`, `source_type` null, verified in the store first) |

Unit arms, new ingest with 3.11.5 defaults; the driver writes one file per turn from the blind LME_S input
(role line and turn text; the session date line repeated in each file), and the unit → session map lives outside
the store:

| Arm | Search |
|---|---|
| U1-hyb | A0's pipeline |
| U1-sem | L-sem on the U1 store |
| U1-raw | L-raw on the U1 store (the nox counterpart of M0-off) |
| U1-D4 | A0's pipeline with `NOX_DEDUP_SKIP=L4` |

Gate U-unit: the persisted chunks of U1 are counted per turn file; files that the chunker split (long turns) or
merged are reported, and the arm proceeds only if at least 99% of turns are exactly one chunk.

The 4-turn window arm of v0 is dropped until the chunk × turn contrast is known.

## 5. Outcomes and analysis

- Score: session-view nDCG@10 with `../lme-s/scorer.py` unchanged; also native view, Hit@10, Recall@10.
- Contrasts, paired over 500 questions, interval as LME_S §5 (seed 42, 10,000 resamples), unadjusted and
  labelled exploratory: each arm − A0; and, for gap accounting, each arm − M0 and each arm − M0-off (reference
  values from the LME_S report, same questions, same scorer).
- **Stability instead of a winner**: over 10,000 family resamples (base ids without `_abs`), the share in which
  each arm has the highest mean. No arm is declared best; no threshold selects a candidate.
- Per arm: technical failures, leg states, units requested and returned, drops per dedupe layer, FTS matches above
  20 (F1), and how many gold first occurrences moved and at which step.
- Paired SD of every contrast is reported: it sizes the confirmation of §10.

## 6. Gates

- **H0**: 3.11.5 with no switch set and replayed vectors returns, on every one of the 500 questions, the ranked
  unit list of the LME_S N-3.11.3 arm. Any difference stops the study.
- **Positive tests per switch**, on fixtures and on three LME_S questions picked by a fixed rule before the run: a
  21st FTS match enters under F1; a known duplicate survives with its layer skipped; the inversion predicted by
  W_SEM or k occurs in the offline recomputation.
- **G-store**: store copies match `FILES-SHA256.tsv` of the LME_S preservation, before and after the searches.
- **Per search (every arm)**: the LME_S G5 (source), G6 (store unchanged) and G8 (state of each leg). An FTS SQL
  error (caught and returned as `[]` in `search.ts:518-535`) and a dense leg that falls back to FTS
  (`search.ts:614-619, 719-723`) are recorded by the trace and count as technical failures, never as a valid list.
- U arms: G1-G9 of the LME_S protocol for ingest, plus U-unit.
- **Ledger**: one reserving ledger, reservation before every provider call, cap below.

## 7. Cost and time

Stage 0 and the A/L/D/F/R/NEG arms make no provider call (replayed vectors). U1 needs one ingest: the LME_S ledger
committed US$ 11.15 for the N-3.11.3 ingest, a reservation-based figure (4 characters per token, list price, 20%
margin; the embedding API reports no usage), not a measured bill. Repeating the date line per turn adds
characters; the U1 smoke measures characters, calls, retries and throughput, and projects money and time before
the full ingest. **Cap: US$ 50** for this protocol, smoke included. Time: the LME_S run took 58 h 53 min with two
503 pauses; the U1 projection from its smoke is reported to the owner before the full ingest.

## 8. Reporting and preservation

As LME_S §6: reported whatever the outcome; every sentence names its arm and carries the post-selection caveat;
Mem0 arms named in full; traces, stores and logs preserved outside git, two copies, sha256 manifest.

## 9. What this study cannot show

That any change improves retrieval on new questions; that a component explains the difference between systems,
beyond the share the arms account for (embedder call, text preparation and candidate limits of Mem0 are not
varied); answer quality; anything about Mem0 with extraction.

## 10. Confirmation (next protocol, not this one)

Written after this study, frozen before its first scored call: one configuration (which may include the unit),
against nox-mem defaults, on English conversation data whose questions and evidence sessions are independent of
rc5 and LME_S, sized with the paired SD measured here for the effect of interest (Codex's estimate: about 1,400 to
3,100 independent pairs to detect +0.015 with 80% power at SD 0.20 to 0.30). The synthetic PT-BR corpus may be a
secondary transfer test there; its README states it is not a measure of retrieval quality.

## 11. Changes from v0, with the voice that asked

| Change | Voice |
|---|---|
| Stage C (synthetic PT-BR confirmation) removed; confirmation becomes a separate protocol on independent English conversation, sized from this study | Codex, Kimi |
| No selection rule; stability by family resampling instead of a winner | Codex, Kimi |
| Stage 0 replay, first-occurrence control, lexical unit control added | Codex |
| Leg arms scored as they enter A0's fusion; raw-distance KNN arm added | Codex, Kimi |
| FTS cap denominator corrected (173 is the mean store size, 86,499 / 500; 88.5 is the median returned) | Codex |
| Dedupe split by layer; fusion key noted | Codex, Kimi |
| RRF variants recomputed offline from traced lists | Codex |
| Boost arm turned into a negative control | Codex, Kimi |
| Dense U1 arm added (counterpart of M0-off); U-unit gate; 4-turn window dropped | Codex, Kimi |
| H0 with replayed query vectors; positive tests per switch; G5/G6/G8 for every search; FTS error and dense fallback are failures | Codex, Kimi |
| Cost stated as reservation-based; time projected from the U1 smoke | Codex, Kimi |
