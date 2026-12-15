# Ruler v4, engineering diagnostic: dense pool depth × salience on span-anchored gold, protocol v1.1

> **Status: v1.1, FROZEN. Approved by the owner on 2026-12-14 at 21:02 BRT («pode seguir tb o resto», answering «Congelo o diagnóstico v1.1 com o limiar de 90%?»); pilot-audit threshold set at approval (§8). Nothing has been generated, labelled or run; no provider call before 2027-01-17 14:34 UTC (§6).**
> Earlier status line: Nothing in this directory has been generated, labelled or run on a
> real query. v1 replaced v0.1 (an adoption ruler for four candidates) after three external reviews (§9, round 1) and
> the owner's decision of 2026-12-14 15:38 BRT («sim segue», answering the proposal to turn the ruler into a smaller
> engineering diagnostic, decide the MCP limit by F0, and fix `access_count` separately with tests). v1.1 applies the
> second review of v1 (Grok, run at the owner's request of 2026-12-14 20:38 BRT; verdict «congelar após as mudanças
> listadas»; §9, round 2). Freezing is the owner's call. Numbers that are not from [`FEASIBILITY.md`](FEASIBILITY.md)
> or `sizing-2026-12-14.json` are planned values.

## 0. Purpose and what this can and cannot decide

**Purpose.** Describe, with intervals, how two ranking levers move the delivery of a known piece of evidence on a frozen
copy of the corpus, alone and together, by stratum and by lexical distance, and say *why* (which step lost or gained
the evidence). The two levers come from Front B (`audits/2026-12-13-frente-b-search-replays.md`):

| factor | levels | Front B reading on v3 |
|---|---|---|
| **P**, dense pool depth | `P0` production; `P1` engine `limit = 2L`, output cut to `L` | +0.0365 nDCG@10 at L = 10, delivery ±0 |
| **S**, salience | `S0` `active` (production); `S1` `shadow` (salience out of the ranking) | +0.03 nDCG and 29 → 33 delivered at L = 5; a wash at L = 10 |

**It can:** estimate each cell of the 2 × 2 factorial and the interaction, at L = 5 and L = 10, with 95% intervals;
split every change in delivery into *not in the list* vs *in the list but cut by the renderer*; report each cell per
stratum and per lexical level, with the interval widths of §4 stated beside them (wide: per stratum × level a
difference has to be about 20 pp to be told apart from zero, so this protocol does **not** promise to locate an effect
there); measure latency with repetitions.

**It cannot:** adopt anything, nor select what a later ruler tests (§7). There is **no adoption rule and no hypothesis
test that gates a change**. No production change follows from this diagnostic, whatever it shows. It cannot speak for real demand (its questions are synthetic,
written from sampled passages), nor for whether the agent *uses* delivered evidence (that is F0).

**Out of this protocol, with pointers:**

| was | now | where |
|---|---|---|
| C1, MCP `limit` 5 → 10 | decided by F0, which already randomises 5 vs 10 in real sessions; reading 2027-01-11 (2027-01-25 if extended) | `eval/memory-utility/PROTOCOL.md` |
| C4, `access_count` correction | a bug: fixed with correctness tests in a separate PR on the code production runs (`totobusnello/nox-workspace#89`, `tune(search)`, draft), deploy only after the F0 window closes; **whether to reset the contaminated history is a separate owner decision** | that PR |

**Never changes production.** Offline, on a frozen copy, on the research host (§6). No production change of any kind
before the F0 window closes (2027-01-03 14:34 UTC, or 2027-01-17 if F0 is extended), and none *from* this diagnostic
after it. It is **not** isolated from F0 while it calls the provider: the calls would share production's API key and
quota. So no provider call runs inside the F0 window (§6, *Provider calls and the F0 window*).

## 1. Arms

One engine: nox-mem 3.11.6 from npm (Front B's E-3116; the research switches exist only there). `trackAccess` off in
every run (no access is recorded, so runs cannot change each other's salience); production search switches otherwise;
query vectors computed once and frozen; each arm on a fresh working copy, discarded after.

| cell | P | S | configuration |
|---|---|---|---|
| `P0S0` | production | `active` | engine `limit = L` (the baseline) |
| `P1S0` | deep | `active` | engine `limit = 2L`, first `L` returned |
| `P0S1` | production | `shadow` | `NOX_SALIENCE_MODE=shadow` |
| `P1S1` | deep | `shadow` | both |

Each cell at **L = 5 and L = 10**, reported side by side, never pooled across L (C3 depends on L; F0 decides which L
production uses).

**What `P1` changes, stated as a package** (Front B step 4): dense candidates into the fusion `4L → 8L` (KNN k
`8L → 16L`), pre-dedupe cut `3L → 6L`, and two confounds. Each confound gets extra cells:

| confound | extra cells | what they measure, and what they do not |
|---|---|---|
| dedupe layer L3 caps one `chunk_type` at `ceil(0.6 × engine limit)`; under `P1` the engine limit is `2L`, so the cap becomes `ceil(1.2 × L)` (12 at L = 10), which no longer binds inside the first L | `P0S0` and `P1S0`, both with `NOX_DEDUP_SKIP=L3`, at both L | their difference is the pool contrast **with the cap removed in both arms**. 3.11.6 has no switch that holds the cap at `ceil(0.6 × L)` under `P1` (the cap is computed from the engine limit, `search-dedup.ts`; only skipping the layer is switchable), and this protocol does not change the engine. So the share of `P1 − P0` due to the cap is **not** identified: `P0S0` with L3 skipped is reported as *L3 off at baseline*, and neither cell is subtracted from `P1 − P0` as if the rest were "pure pool" |
| at L = 5, FTS candidates into the fusion are `min(F, 2 × engine limit)`, so `P1` also doubles the FTS pool (10 → 20); at L = 10 the FTS pool is unchanged | `P1S0` at L = 5 with `NOX_FTS_CANDIDATES=10` | keeps 10 FTS candidates; which 10 survive the boost re-sort can still differ (reported) |

**Engine parity, and which cells speak for production.** The production `dist` is run on the same items at all four
factorial cells, `P0S0`, `P0S1`, `P1S0` and `P1S1` (`P1` is `searchHybrid` with `limit = 2L` and the first L kept, which
the `dist` accepts), at both L. A cell **agrees** when the two engines return the identical ordered top-L chunk-id list
on every item; the share of agreeing items is reported per cell either way. Front B saw 57/57 identical under `shadow`
but 14/57 under `active` at L = 10, with p95 latency of the depth cell +22% on the `dist` against +11% on 3.11.6.
Labelling rule, applied mechanically before anything is read:

- a cell not run on both engines, or that does not agree, is *3.11.6 only*;
- a contrast is *3.11.6 only* when either of its cells is (so every `P1 − P0` under `S0` whose `P0S0` disagrees is
  *3.11.6 only*, whatever `P1S0` does), and so is the interaction when any of its four cells is;
- the confound cells (switches that exist only in 3.11.6) are *3.11.6 only* by construction;
- latency follows the same rule: a latency difference is claimed for production only when both cells agree, and then
  the `dist` latency (5 repetitions, as in §5) is the one quoted; 3.11.6 latency is always labelled as such.

**Counters on the copy.** The frozen copy carries the `access_count` and `last_accessed_at` history inflated by the
per-leg bump (read-only check of 2026-12-13). `S0` therefore measures salience as production ran it on that date, not
salience with a correct counter. Stated in every `S0` row; not corrected here (that is the reset decision, §0).

## 2. Gold: span-anchored, as a diagnostic

Kept from v0 (§2 there), because it removes v3's selection bias and is chunker-agnostic.

- **Unit.** A gold span is a 120–200 normalised-character passage (the whole chunk when the chunk is shorter than 240),
  in the resolver's normalisation (NFKD, no combining marks, collapsed whitespace, lowercase;
  `eval/resolve-gold-anchors.py`). Stored privately (§6); only an opaque `span_id = sha256(seed ‖ span_norm)[:12]` may
  appear in the repository.
- **Levels are not comparable across strata.** In a stratum of short chunks the span is often the whole chunk
  (sessions: 1,116 of 9,313 chunks reach 240 characters, `FEASIBILITY.md` §3); in personal documents and OCR text
  (median ~3.1k characters) it is a 120–200 character window inside a long chunk. So an ED level in one stratum and the
  same level in another measure different things. The estimand is the **contrast between cells within a stratum**;
  levels across strata are shown, never compared.
- **Sampling, independent of any retrieval.** Stratum by the allocation of §4; document family uniformly within the
  stratum, without replacement; file, chunk and offset uniformly. No search engine, index or pool is consulted.
- **Resample** (each reason counted) when the span occurs in more than 3 families, is < 50% letters, matches a
  credential/PII pattern class, or falls in a folder class the owner excluded (D2).
- **Gold locations** = every chunk whose normalised text contains the span, in any file, recomputed at each run.
- **Families.** Files linked by near-duplicate text (MinHash over 8-word shingles, Jaccard ≥ 0.5) or by a shared
  span-length passage, closed transitively; a synced document and its OCR text are one family. Stage 0 reports the
  family-size distribution; a family holding more than 1% of a stratum's files is reported (boilerplate gluing).
- **Seed.** One seed, the sha256 of the commit that registers this protocol's approval, which contains no generated or
  sampled file (so the seed cannot depend on what it selects; v0's freeze-commit seed was circular).
- **Pilot.** 36 items (6 per stratum) generated first for prompt and harness work; their families are excluded from the
  diagnostic set. Prompts are fixed after the pilot and not changed again.

## 3. Questions, and the bias controls that still apply

**Generation.** Gemini (`gemini-2.5-flash-lite`, pinned at approval), shown only the origin chunk with the span marked,
never neighbouring chunks or the file name; one Portuguese question per span at one **lexical level**:

| level | share, declared | instruction | mechanical check (local, the generator's claim is never trusted) |
|---|---|---|---|
| L0 lexical | 1/3 | may reuse the passage's words | answerability only |
| L1 paraphrase | 1/3 | none of the passage's distinctive terms nor any 4-word sequence | none of the **origin chunk's** 3 most distinctive terms (IDF on the frozen copy); no 4-gram shared with the **whole chunk** |
| L2 need | 1/3 | describe the need, not the content | content-token overlap ≤ 0.25 with the span **and** ≤ 0.15 with the **whole origin chunk** |

The checks run against the whole chunk, not only the span: a question that copies the unmarked rest of the chunk is
still lexical, and FTS would find it (all three reviews). The lexical share is **declared** (one third each) and every
result is reported **per level**. The headline view is L1 + L2; L0 is reported apart as the lexical upper bound.
The run also reports, per level, the BM25 rank of the origin chunk for each question (a lexical-ease score computed
locally, §8 step 4).

**Validity filter.** A second Gemini call with a different prompt:

1. *sufficient*: judged from the question and **the span alone** (a verifier shown the whole chunk can fill in context
   the span lacks);
2. *specific*: judged from the question and the whole chunk (does it single this evidence out?);
3. *closed-book*: a call with no context tries to answer; an answer the verifier rates correct drops the item.

Drops counted per reason, stratum and level.

**Same-ecosystem risk, stated.** Generator, verifier and judge are Gemini; the embedder is `gemini-embedding-001`.
Paraphrases may sit closer in that embedder's space, which would favour `P1` (more dense candidates). No other provider
is allowed without a new owner decision (D1), so this is reported, not removed: per-level results, and the discordant-
case audit (§5) is human.

## 4. Size and what the intervals will look like

**360 items, 60 per stratum** (equal allocation: the diagnostic reports per stratum, and v0's square-root allocation
served a pooled decision that no longer exists), after attrition; ~515 generated at the planned 30% attrition.

Paired difference between two cells, 95% half-width, for **every view the report shows** (`plan_sizing.py`,
`halfwidth_95_by_view` in `sizing-2026-12-14.json`). All of it is a planning case: 20% discordant pairs, difference near
0, normal approximation; the reported intervals are the family bootstrap of §5, which is wider when families cluster.

| view | items per contrast | half-width at 20% discordant |
|---|---|---|
| all levels, pooled | 360 | ±0.046 |
| headline (L1 + L2), pooled | 240 | ±0.057 |
| one level, pooled | 120 | ±0.080 |
| all levels, per stratum | 60 | ±0.113 |
| headline (L1 + L2), per stratum | 40 | ±0.139 |
| stratum × level | 20 | ±0.196 |
| interaction `(P1S1 − P0S1) − (P1S0 − P0S0)` | as the row above | about √2 × that row's width **if the two contrasts are uncorrelated** (±0.065 at 360, ±0.080 at 240); not a computed bound, the bootstrap gives the real width; never quoted as ±0.046 |

So a +3 pp effect is not distinguishable from zero in any view; about 5 pp is at the edge **only** pooled over all 360
items, about 6 pp in the headline, 11–14 pp per stratum, about 20 pp per stratum × level. The report prints the width
next to every estimate and **says so**; deciding small effects is the future adoption ruler's job (§7).

## 5. Metrics and analysis (descriptive)

For each cell and L, run `searchHybrid` and render with the engine's own `formatResultsForAgent` (24,000-character body
budget).

- **ED@MCP(L)**: hit when the span, in the resolver's normalisation, lies entirely inside one result's delivered body
  after the **same normalisation is applied to the body**. The cut is in the renderer's own unit (JavaScript string
  length, UTF-16 code units), taken from the renderer's output, never recomputed. Every query is classified
  **delivered / in the list but cut / not in the list**; every change between cells is reported in those three states.
- **Rank of first evidence** (any gold location) and **span-nDCG@10** (gain 1 at the first gold rank, ideal from the
  gold).
- **ED-any@MCP(L)**: a delivered result rated by the Gemini judge as answering the question. The judge sees the question,
  **the reference span** (so it rates evidence, not plausibility) and one delivered body at a time, from the pool of all
  cells, deduplicated, in random order, **with no arm information**.
- **Delivered size** (median, p90 characters) and **latency** (p50/p95 over 5 repetitions per query, cell order rotated,
  one process per cell, frozen query vectors; the research host is throttled under hours of sustained load, so runs
  are kept short).

**Intervals.** Paired bootstrap over families, stratified by stratum, 10,000 resamples (seed fixed with the protocol);
95% percentile intervals for each cell, each difference to `P0S0`, and the interaction
`(P1S1 − P0S1) − (P1S0 − P0S0)`. No p-values, no multiplicity correction (nothing is decided). Pooled estimates are
given as drawn (equal strata), corpus-weighted and exposure-weighted, side by side. The **exposure-weighted** interval is
**conditional on fixed weights**: the weights come from the 86 dated MCP searches of 2026-10-23 → 11-17
(`FEASIBILITY.md` §4), the bootstrap does not resample them, so the interval leaves out the weights' own uncertainty,
which with 86 searches is not small. It is not an estimate of demand, it carries no half-width from §4, and the report
prints it with that sentence beside it.

**Discordant-case audit (owner).** 40 (query, delivered result) pairs drawn by seed from queries where two cells
disagree on ED or ED-any, half where the exact-span rule and the judge disagree. The owner sees the question, the
reference span and the delivered body, with no arm, and marks one thing: does this result answer the question? Reported
as the judge's false-hit and false-miss counts on exactly the cases that separate the arms. With fewer than 40
discordant pairs, all of them are audited and the report states n.

## 6. Data path, storage and privacy

| what | where it comes from | where it lives | leaves? |
|---|---|---|---|
| frozen copy of record | the newest `daily-main` backup on the production host (the only production-side action: read one backup file), copied once to the research host | research host only (D6), 0700 directory; sha256 of the decompressed file in the report | never |
| working copies per cell | the frozen copy | research host, discarded after each cell | never |
| spans, questions, verifier and judge outputs, per-query results | generated on the research host | research host, 0700 / 0600 | a mirror to the owner's Mac (D6) |
| audit items (36 pilot + 40 discordant) | the private files | the owner's Mac, shown in a local terminal page, never uploaded | labels go back to the research host |
| Gemini payloads | from the research host | Google (D1) | yes, see below |
| repository | aggregates per stratum × level × cell, opaque ids, sha256s | this directory | public |

- **Mac ↔ research host** over the existing SSH access, file copy only; a `MANIFEST.sha256` recomputed **at the
  destination** after every copy (CLAUDE.md rule 13); a mismatch stops.
- **Gemini payloads, by step:** generation (origin chunk with the span marked), sufficiency (question + span),
  specificity (question + chunk), closed-book (question only), query embedding (question), judge (question + span +
  one delivered body). A **local filter runs on the whole payload** (not only the span) before every call: credential
  and PII pattern classes, and the excluded folder classes (D2); a blocked payload is not sent, and a blocked judge item
  is scored by the exact-span rule only (counted). Retention and training terms on the Gemini side were not checked by
  this protocol; D1 was accepted on the basis that the same API already receives every chunk for embeddings.
- **Provider calls and the F0 window.** With production's API key, every call of this protocol (generation,
  sufficiency, specificity, closed-book, query embedding, judge; pilot included) draws on the quota F0's sessions use,
  so the diagnostic is **not** isolated from F0 while it calls the provider. Rule: **no provider call before the F0
  window has closed for good: not before 2027-01-17 14:34 UTC**, the later of the two possible ends, so the date does
  not depend on whether F0 is extended. The single exception is a **separate API key with its own quota cap**, not
  shared with production, recorded by the owner in writing before the first call; with it, calls may start after
  approval. Under either route: ≤ 1 request/second, and **any quota error, in this run or reported by F0 or
  production, stops the diagnostic** until the owner restarts it. Everything local (§8, stage 0) may run before then.
- **Spend.** **Ceiling US$ 10** (within D10's US$ 25), tallied per call; the run stops at the ceiling. Planned spend
  ~US$ 2.2 at assumed, unchecked list prices (`sizing-2026-12-14.json`).
- **No real query text** is read or stored (rule 12; D7). v3's 57 real queries are **not used** in v1.
- **Retention.** Working copies are deleted after each cell; the frozen copy of record is deleted when the report
  merges (span gold re-resolves on any later snapshot, so it is replaceable). The private ruler files stay, 0600, until
  the owner decides at the report.
- **Repository.** Only this protocol, code, aggregates, opaque ids and sha256s. Before the first committed result, the
  privacy guard becomes a **closed schema** (allowed keys and value types listed, per-item ids rejected), cells below 3
  are suppressed in any cross-tabulation finer than stratum × cell, and a grep for every private span's first 40
  characters runs over the diff before every push. No host name, address or home path.

## 7. Future adoption ruler (not designed here)

A change to production ranking needs a ruler built on **natural queries**. The plan, to be designed after F0:

- accumulate natural searches **by id only** from F0's end: `search_telemetry` already writes `query_hash` and
  `top_chunk_ids`; the text is never stored (rule 12);
- design it when the volume allows (86 MCP searches with ids in 26 days of October–November; `FEASIBILITY.md` §4), with
  gold adjudicated by the owner and the sample size set by the smallest effect worth adopting;
- this diagnostic selects no candidates for it; that ruler pre-registers its own, on the engine that would be deployed.

Nothing in this section is a commitment to a date or a design.

## 8. Owner time and steps

| step | minutes |
|---|---|
| approve this protocol | 10 |
| pilot audit: 36 items (6 per stratum, 24 the filter kept and 12 it dropped), question + chunk with the span marked; three yes/no marks | 27 |
| discordant-case audit: 40 pairs (§5) | 30 |
| **total** | **67** (v0.1: 117) |

Steps:

1. Approval commit → seed.
2. **Stage 0, local, no provider call** (may run any time after approval):
   - copy of record (the only production-side action: read one backup file), families and the family-size
     distribution, payload-filter counts on the candidate spans;
   - **renderer cut at rank 1**: per stratum, over the candidate 120–200 character spans drawn by §2, the fraction
     absent from the delivered body when the origin chunk is **forced to rank 1** and rendered by the engine's real
     `formatResultsForAgent` (cut taken from the renderer's output, never recomputed). This is the share no ranking
     change can deliver; it is read against the planning value of 20% discordant pairs (§4) and against the
     *pool* vs *cut* reading of §5 before any item is generated.
3. **Provider steps, under the rule of §6** (after 2027-01-17 14:34 UTC, or after approval with a separate key): pilot,
   prompts fixed, pilot audit; generate, filter, embed; spend tally throughout.
4. Run the cells on both engines; lexical-ease score per level and engine parity per cell (§1) are computed here,
   because both need the generated questions.
5. Judge, discordant-case audit.
6. Report (aggregates only) in this directory.

**Pilot-audit threshold (owner, at approval, 2026-12-14 21:02 BRT): at least 90% of the audited pilot items of each
stratum valid.** A stratum below it stops generation for that stratum; the generator is fixed and re-piloted on new
items before it resumes. The report states the threshold and each stratum's audited n and pass count.

## 9. Review findings: applied, moot under this scope, or deferred

Two rounds, both 2026-12-14, full texts private. Round 1 reviewed v0.1: Codex (REDESENHAR), Kimi (redesenhar), Grok
(freeze after 10 changes). Round 2 reviewed v1: Grok alone, at the owner's request (20:38 BRT), verdict «congelar após as
mudanças listadas», 8 findings blocking the freeze. Round 2 found that v1's round-1 table **overstated** three rows
(marked *v1 overstated* below) and left one round-1 finding out; the table now says so instead of rewriting history.

### Round 1 (v0.1)

| finding | voice(s) | status | where |
|---|---|---|---|
| synthetic targets are not demand; adoption on them is the wrong estimand | Kimi, Codex | **applied**: no adoption; natural-query ruler later | §0, §7 |
| C1 limit also changes pools and ranking; F0 already measures it | Codex, Kimi, Grok | **moot**: C1 out, decided by F0 | §0 |
| C4 as designed tests only zeroing history, not the fix; separate fix from reset | Codex, Kimi, Grok | **moot here**: fix in nox-workspace#89 with tests; reset is the owner's | §0 |
| C2 picked by nDCG, underpowered for a +3 pp delivery bar | Kimi, Grok, Codex | **applied**: no bar; rank of first evidence and nDCG reported; intervals stated up front. *v1 overstated*: v1 quoted only the n = 360 and n = 60 widths, not the headline's nor the finer views'; closed in v1.1 (round 2, R2-3) | §4, §5 |
| C2 is a package (FTS pool at L = 5, L3 cap) | Codex, Grok, Kimi | **applied**: named a package, confound cells; the L3 cell was redesigned in v1.1 (R2-4) | §1 |
| C3 depends on L | Grok, Codex, Kimi | **applied**: both L, never pooled | §1 |
| no combined C2 + C3 arm | Kimi, Codex | **applied**: 2 × 2 with interaction | §1, §5 |
| baseline on 3.11.6 differs from production under `active` (14/57) | Grok, Kimi, Codex | *v1 overstated*: v1 ran the `dist` only at `P0S0`/`P0S1`, so `P1` cells never got a label; **applied in v1.1** (R2-2): `dist` at all four cells, labelling rule for cells, contrasts, confounds and latency | §1 |
| lexical bias: L0 a third; L1/L2 checked only against the span | Codex, Kimi, Grok | **applied**: share declared, per-level results, L1 + L2 headline, checks against the whole chunk, lexical-ease score | §3 |
| generator/verifier/judge/embedder same ecosystem | Kimi, Grok, Codex | **applied as disclosure**: no new provider (D1); per-level results; human discordant audit | §3, §5 |
| verifier sees the whole chunk, fills in missing context | Codex | **applied**: sufficiency judged on the span alone | §3 |
| judge without a reference rates plausibility; κ on 50 pairs does not test the cases that separate arms | Kimi, Codex | **applied**: judge sees the reference span, blind to arm; audit drawn from discordant cases | §5 |
| exact-span ED misses alternative evidence | Kimi, Codex | **applied**: ED-any reported beside ED; neither decides anything | §5 |
| ED match not specified (normalisation, cut unit, truncation) | Grok | **applied** | §5 |
| G2 audit not stratified; only accepted items audited | Grok, Kimi | **applied**: 6 per stratum, kept and dropped | §8 |
| seed = hash of the freeze commit that contains the split: circular | Grok, Codex | **applied**: seed from an approval commit with no generated file | §2 |
| split before generation vs "generate, filter, split"; quotas across the split | Codex, Kimi, Grok | **moot**: no dev/confirmation split; pilot families excluded | §2 |
| family clustering may glue boilerplate into giant families | Codex, Grok | **applied**: family-size distribution and > 1% families reported in stage 0 | §2 |
| Holm over 3 tests, script used 4 (0.0125) | Codex, Kimi, Grok | **moot**: no tests | §5 |
| C4 non-inferiority margin set by power, not acceptable loss | Codex, Kimi, Grok | **moot**: C4 out | §0 |
| "lower bound > 0 (Holm)" is not a statistic; joint rule power unknown | Grok, Kimi | **moot**: no decision rule | §5 |
| weighting divergence went to the owner by discretion | Kimi, Grok | **moot**: all three weightings shown side by side, descriptive; v1.1 adds that the exposure-weighted interval is conditional on fixed weights (R2-8) | §5 |
| v3 real queries in dev vs "no real query text" | Codex | **applied**: v3 queries not used in v1 | §6 |
| PII filter only on the span; judge payloads unfiltered | Codex, Kimi | **applied**: filter on the whole payload of every call | §6 |
| Gemini retention/training terms not documented | Kimi, Grok | **deferred**: stated as not checked; D1 stands | §6 |
| Mac → research host path undocumented; mirror without retention | Grok, Kimi | **applied** | §6 |
| quota shared with production | Codex | *v1 overstated*: v1 marked it applied while §8 still said the runs «touch nothing F0 reads»; **applied in v1.1** (R2-6): no provider call before 2027-01-17 14:34 UTC unless a separate key with its own quota cap; any quota error stops | §0, §6, §8 |
| `assert_aggregate_only` too permissive; grep misses paraphrase | Codex, Kimi | **deferred**: closed schema required before the first committed result | §6 |
| "F0 shows no harm" undefined | Kimi, Codex | **moot**: F0 decides C1 under its own protocol | §0 |
| freeze before stage 0 | Grok | **applied**: nothing is frozen; stage 0 runs after approval | §8 |
| fraction of spans the renderer cuts even with the chunk at rank 1 | Grok | *missing from v1's table and from v1*; **applied in v1.1** (R2-7) as a stage 0 probe | §8 |

### Round 2 (v1, Grok)

| id | finding | change in v1.1 | where |
|---|---|---|---|
| R2-1 | round-1 audit: most findings applied or moot; parity, headline width and the rank-1 probe still open (low, not blocking) | the three open items are R2-2, R2-3 and R2-7 | — |
| R2-2 | parity rule does not cover `P1`; §9 marked it applied | `dist` run at all four cells; a cell agrees only with identical ordered top-L lists on every item; *3.11.6 only* for unpaired or disagreeing cells, for every contrast and interaction touching one, for confound cells, and for latency; round-1 row corrected | §1, §9 |
| R2-3 | ±0.046 / ±0.113 hold only for n = 360 / 60; headline and stratum × level do not fit them | width table for every reported view (360, 240, 120, 60, 40, 20) and the interaction, generated by `plan_sizing.py`; «about 5 pp» limited to the all-level pooled view; §0 no longer promises to locate the effect in stratum × level; levels not comparable across strata, estimand is the within-stratum contrast | §0, §2, §4 |
| R2-4 | the L3 cell measured the cap at baseline, not the relaxation `P1` introduces | **partly applied**: the requested cell (`P1` with the cap held at `ceil(0.6 × L)`) has no switch in 3.11.6 and needs an engine change, which this protocol does not make. Instead `P0S0` and `P1S0` both with L3 skipped, at both L (pool contrast with the cap removed in both arms); *L3 off at baseline* label; subtraction from `P1 − P0` forbidden; the cap's share stated as not identified | §1 |
| R2-5 | no numeric adoption bar, yet §7 selected candidates | §7: this diagnostic selects no candidates, a future ruler pre-registers its own; §0 drops «point the future ruler» | §0, §7 |
| R2-6 | «touch nothing F0 reads» false while calls share key and quota | phrase removed; provider calls only after 2027-01-17 14:34 UTC (the later possible F0 end), unless the owner records a separate key with its own quota cap; any quota error in this run, F0 or production stops | §0, §6, §8 |
| R2-7 | stage 0 lacks the renderer-cut fraction with the chunk at rank 1 | added to stage 0, per stratum, real `formatResultsForAgent`, cut from the output; stage 0 is now local only, so lexical-ease and parity (which need generated questions) move to the run step | §3, §8 |
| R2-8 | exposure-weighted interval treats 86 searches as fixed weights, readable at ±0.046 | §5: conditional on fixed weights, weights' uncertainty not included, not demand, no §4 width | §5 |
| — | not blocking: fallback with fewer than 40 discordant pairs; pilot-audit stop line with the owner's threshold | fallback applied (audit all, report n); pilot threshold left to the owner at approval, not invented here | §5, §8 |

## 10. Owner decisions D1–D10 (recorded 2026-12-14 15:20 BRT): which still apply

| id | decision | v1.1 |
|---|---|---|
| D1 | Gemini generation on personal documents and OCR | **applies** (smaller volume; judge payloads now carry the reference span) |
| D2 | folder classes to exclude: none by default | **applies**, now also to judge payloads |
| D3 | owner time 93 min core | **superseded** by 67 min (§8), within D3 |
| D4 | 12 owner-written queries | **dropped**: belongs to the future adoption ruler |
| D5 | primary weighting | **dropped**: no primary; three weightings shown |
| D6 | frozen copy on the research host only; private files on the Mac and the research host | **applies** |
| D7 | exclude real production queries | **applies** |
| D8 | C1 tied to F0 | **dropped**: C1 is F0's |
| D9 | C4 if not non-inferior | **dropped**: C4 is a bug fix; reset decided separately |
| D10 | spend ceiling US$ 25 | **applies** as the upper bound; this protocol stops at US$ 10 |

## 11. Change log

- v0, 2026-12-14: first draft, an adoption ruler for C1–C4.
- v0.1, 2026-12-14: owner's D1–D10 recorded.
- v1, 2026-12-14: rewritten as an engineering diagnostic after the reviews (§9, round 1) and the owner's decision
  (15:38 BRT): C1 → F0, C4 → bug fix PR, C2 × C3 factorial at two L with confound cells, no adoption rule, 360 items,
  67 owner minutes, US$ 10.
- v1.1, 2026-12-14: Grok's round 2 applied (§9, R2-2 to R2-8): parity on all four cells with a labelling rule; width of
  every reported view; L3 confound as a pair with the cap removed in both arms; §7 selects nothing; no provider call
  before 2027-01-17 14:34 UTC without a separate key; renderer cut at rank 1 in a local stage 0; exposure weighting
  conditional on fixed weights. Round-1 table corrected where v1 overstated. No data, no provider call.
