# Protocol: where nox-mem's ranking loses on raw conversation (legs, fusion, filters, unit), development on LongMemEval_S, confirmation on a fresh corpus

Status: **v0, draft for review. Not approved, nothing run.** Owner's decisions so far (2026-12-08, ~14h BRT):
study approved ("5. de acordo"), unit granularity included ("6. vamos colocar no estudo").

## 0. Why

In the LongMemEval_S study (`../lme-s/RESULTS.md`), nox-mem 3.11.3 ranked the evidence slightly below Mem0
2.0.10 raw turns (`infer=False`, hybrid) and showed no difference from plain lexical search over whole sessions,
while Mem0's dense leg alone on raw turns had the highest mean (0.961, descriptive). Reading the 3.11.3 code
(`nox-mem/src/search.ts`, `search-dedup.ts`, `ingest.ts`, identical in 3.11.4) finds fixed choices that the study
could not vary:

| Choice | Where | Effect on LongMemEval_S |
|---|---|---|
| FTS candidates capped at 20 (`ORDER BY rank LIMIT 20`) | `search.ts:515` | the lexical leg contributes at most 20 chunks to a fusion over ~88 |
| RRF with k = 60 and equal weight per list | `search.ts:728, 823-826` | no way to favour the dense leg |
| 4-layer dedupe, no switch; at most 2 units per `source_file` | `search-dedup.ts:76-132` | each session is a file, so at most 2 units per session |
| Chunking only at `##`/`###`, then packed to 4,000 chars | `ingest.ts:48, 86-125` | a session becomes ~1.9 units, against ~10.3 turns in Mem0 |

The study asks which of these, if any, explains the gap, and confirms the best configuration on questions that
took no part in choosing it.

## 1. Questions

**Stage D, development (exploratory, every result labelled as such).** On the 500 LongMemEval_S questions, which
component of the 3.11.3 pipeline moves session-view nDCG@10? These questions were used to choose 3.11.3 (rc5) and
to measure it (LME_S); nothing from stage D is a claim about new questions.

**Stage C, confirmation (primary, pre-specified).** Does the configuration chosen in stage D by the rule of §4
rank the evidence higher than nox-mem 3.11.3 defaults on a corpus generated and frozen before stage D starts?

Unit granularity (U arms, §3) is a change of ingestion for conversation data. Stage C's corpus is notes, not
conversation, so U arms are reported from stage D only and cannot be the stage C candidate.

## 2. Package and hooks

Stage D needs three switches the released package lacks. They ship in **nox-mem 3.11.5**, with defaults that
leave rankings unchanged, before any stage D call:

- `NOX_FTS_CANDIDATES` (default 20): the FTS `LIMIT`;
- `NOX_DISABLE_DEDUP=1`: `final = preDedup.slice(0, limit)`;
- `NOX_RRF_K` (default 60), `NOX_RRF_W_FTS`, `NOX_RRF_W_SEM` (default 1): RRF constant and per-list weights.

Gate **H0**: 3.11.5 with no switch set returns, on every one of the 500 LongMemEval_S questions, the same ranked
unit list as the N-3.11.3 arm of the LME_S study (searched on copies of the same closed stores). Any difference
stops the study.

## 3. Arms

Stage D, search only, on copies of the closed N-3.11.3 stores of the LME_S run (no new ingest):

| Arm | Configuration of 3.11.5 |
|---|---|
| A0 | defaults (H0 reproduction) |
| A1 | dense leg only (`searchSemantic` at maximum depth, no fusion, no dedupe) |
| A2 | FTS leg only, `NOX_FTS_CANDIDATES` = number of units in the store |
| A3 | hybrid, `NOX_FTS_CANDIDATES` = number of units |
| A4 | hybrid, `NOX_DISABLE_DEDUP=1` |
| A5 | hybrid, A3 + A4 |
| A6 | hybrid, `NOX_RRF_W_SEM=2` |
| A7 | hybrid, `NOX_RRF_K=10` |
| A8 | hybrid, every boost off (`NOX_DISABLE_TYPE_BOOST`, `_SOURCE_TYPE_`, `_SECTION_`, `_RECENCY_`, `_MUTEX_SECTION_SOURCE_TYPE`, `_CONDITIONAL_MUTEX`) |

Stage D, unit arms, new ingest with 3.11.5 defaults (the driver writes the files; the package is not changed):

| Arm | Unit | Search |
|---|---|---|
| U1 | one file per turn | defaults, and with `NOX_DISABLE_DEDUP=1` |
| U2 | one file per window of 4 consecutive turns | defaults, and with `NOX_DISABLE_DEDUP=1` |

The unit → session map is kept outside the store, as in the LME_S drivers. Arm input is the blind LME_S input
(§2 of `../lme-s/PROTOCOL.md`), regrouped; no new field is exposed. Reference arms, not re-run, from the LME_S
report: N-3.11.3, M0, M0-off, B-sess.

Stage C: **C** = the configuration chosen by §4, against **B** = 3.11.5 defaults (= 3.11.3 rankings by H0).

## 4. Selection rule for C (frozen before stage D)

Among A1-A8 (A0 excluded), C is the arm with the highest mean session-view nDCG@10 on the 500 questions. An arm
within 0.005 of the best that changes fewer switches is preferred. If no arm exceeds A0 by at least 0.01, there is
no candidate: stage C is not run and the study reports a null development result.

## 5. Stage C corpus (generated and frozen before stage D)

A new run of the synthetic PT-BR generator (`synthetic-ptbr/plan.py`, `generate.py`) with a new planner seed,
scaled to **at least 400 planted-fact queries**, with the latent truth `T` as gold. Its sha256 manifest is
committed before the first stage D call; its queries and rankings are not read before C is frozen. The 45-query
corpus of #790 is reported beside it, descriptive.

## 6. Outcomes and analysis

- Score: nDCG@10, session view for LongMemEval_S (scorer of `../lme-s/scorer.py`, unchanged); under `T` for the
  synthetic corpus (scorer of #790, unchanged).
- Stage D: each arm − A0, paired over 500 questions, interval as LME_S §5 (seed 42, 10,000 resamples), unadjusted,
  plus Hit@10, Recall@10 and the native view, all exploratory.
- **Stage C primary: C − B**, paired over the stage C queries, same interval. Decision rule and practical
  importance (0.03) as LME_S §5. Expected half-width at n = 400 for a paired SD of 0.20 / 0.30: ±0.020 / ±0.029.
- Technical failures score zero and are reported per arm.

## 7. Gates

H0 (§2); G-store (stage D stores are byte-identical copies of the closed LME_S stores, sha256 against
`FILES-SHA256.tsv` of the LME_S preservation); G-corpus (stage C manifest committed before stage D); the ledger
cap of §8; G1-G9 of the LME_S protocol where they apply to the U arms' ingest.

## 8. Cost

Measured in the LME_S ledger: a full LongMemEval_S nox-mem ingest cost US$ 11.15 (billing is per character, so
the unit does not change it). Stage D search arms: query embeddings only, < US$ 1. U1 + U2: ~US$ 22.3. Stage C:
generation ~US$ 4 per 200 files in synthetic stage 1, so ~US$ 10-20 for ≥ 400 queries, plus ingest under US$ 1.
**Proposed cap: US$ 50**, one reserving ledger as in LME_S.

## 9. Reporting and preservation

As LME_S §6: reported whatever the outcome; every stage D sentence carries the post-selection caveat; Mem0 arms
named in full; preservation outside git, two copies, sha256 manifest.

## 10. What this study cannot show

That a stage D difference holds on new conversation data; that the stage C result transfers from PT-BR notes to
English conversation; which interaction of components causes a difference beyond the arms listed; answer quality;
anything about Mem0 with extraction.

## 11. Changes

(none: v0)
