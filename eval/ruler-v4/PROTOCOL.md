# Ruler v4, engineering diagnostic: dense pool depth × salience on span-anchored gold, protocol v1

> **Status: DRAFT v1, NOT APPROVED.** Nothing in this directory has been generated, labelled or run on a real query.
> v1 replaces v0.1 (an adoption ruler for four candidates) after three external reviews (§9) and the owner's decision
> of 2026-12-14 15:38 BRT («sim segue», answering the proposal to turn the ruler into a smaller engineering diagnostic,
> decide the MCP limit by F0, and fix `access_count` separately with tests). Numbers that are not from
> [`FEASIBILITY.md`](FEASIBILITY.md) or `sizing-2026-12-14.json` are planned values.

## 0. Purpose and what this can and cannot decide

**Purpose.** Describe, with intervals, how two ranking levers move the delivery of a known piece of evidence on a frozen
copy of the corpus, alone and together, by stratum and by lexical distance, and say *why* (which step lost or gained
the evidence). The two levers come from Front B (`audits/2026-12-13-frente-b-search-replays.md`):

| factor | levels | Front B reading on v3 |
|---|---|---|
| **P**, dense pool depth | `P0` production; `P1` engine `limit = 2L`, output cut to `L` | +0.0365 nDCG@10 at L = 10, delivery ±0 |
| **S**, salience | `S0` `active` (production); `S1` `shadow` (salience out of the ranking) | +0.03 nDCG and 29 → 33 delivered at L = 5; a wash at L = 10 |

**It can:** estimate each cell of the 2 × 2 factorial and the interaction, at L = 5 and L = 10, with 95% intervals;
split every change in delivery into *not in the list* vs *in the list but cut by the renderer*; show where the effect
lives (stratum × lexical level); measure latency with repetitions; point the future adoption ruler (§7) at what is worth
testing there.

**It cannot:** adopt anything. There is **no adoption rule and no hypothesis test that gates a change**. No production
change follows from this diagnostic, whatever it shows. It cannot speak for real demand (its questions are synthetic,
written from sampled passages), nor for whether the agent *uses* delivered evidence (that is F0).

**Out of this protocol, with pointers:**

| was | now | where |
|---|---|---|
| C1, MCP `limit` 5 → 10 | decided by F0, which already randomises 5 vs 10 in real sessions; reading 2027-01-11 (2027-01-25 if extended) | `eval/memory-utility/PROTOCOL.md` |
| C4, `access_count` correction | a bug: fixed with correctness tests in a separate PR on the code production runs (`totobusnello/nox-workspace#89`, `tune(search)`, draft), deploy only after the F0 window closes; **whether to reset the contaminated history is a separate owner decision** | that PR |

**Never touches production.** Offline, on a frozen copy, on the research host (§6). No production change of any kind
before the F0 window closes (2027-01-03 14:34 UTC, or 2027-01-17 if F0 is extended), and none *from* this diagnostic
after it.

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
`8L → 16L`), pre-dedupe cut `3L → 6L`, and two confounds. Each confound gets one extra cell, so its size is measured
instead of argued:

| confound | extra cell |
|---|---|
| dedupe layer L3 caps one `chunk_type` at `ceil(0.6 × engine limit)`, so `P1` relaxes it inside the first L | `P0S0` with `NOX_DEDUP_SKIP=L3` |
| at L = 5, FTS candidates into the fusion are `min(F, 2 × engine limit)`, so `P1` also doubles the FTS pool (10 → 20); at L = 10 the FTS pool is unchanged | `P1S0` at L = 5 with `NOX_FTS_CANDIDATES=10` (keeps 10 FTS candidates; which 10 survive the boost re-sort can still differ, reported) |

**Engine parity.** The production `dist` is run at `P0S0` and `P0S1` on the same items. Front B saw identical top-10
lists in 57/57 queries under `shadow` but only 14/57 under `active` at L = 10. The report states the parity per cell; a
cell where the two engines disagree is labelled *3.11.6 only*, and its latency is not claimed for production.

**Counters on the copy.** The frozen copy carries the `access_count` and `last_accessed_at` history inflated by the
per-leg bump (read-only check of 2026-12-13). `S0` therefore measures salience as production ran it on that date, not
salience with a correct counter. Stated in every `S0` row; not corrected here (that is the reset decision, §0).

## 2. Gold: span-anchored, as a diagnostic

Kept from v0 (§2 there), because it removes v3's selection bias and is chunker-agnostic.

- **Unit.** A gold span is a 120–200 normalised-character passage (the whole chunk when the chunk is shorter than 240),
  in the resolver's normalisation (NFKD, no combining marks, collapsed whitespace, lowercase;
  `eval/resolve-gold-anchors.py`). Stored privately (§6); only an opaque `span_id = sha256(seed ‖ span_norm)[:12]` may
  appear in the repository.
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
Stage 0 also reports, per level, the BM25 rank of the origin chunk for each question (a lexical-ease score computed
locally).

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

Paired difference between two cells, 95% half-width at 20% discordant pairs (`plan_sizing.py`): **±0.046 pooled**,
**±0.113 per stratum**. So a +3 pp effect will not be distinguishable from zero here. This diagnostic sees effects of
about 5 pp and up pooled, describes direction and mechanism below that, and **says so in the report**; deciding small
effects is the future adoption ruler's job (§7).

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
given as drawn (equal strata), corpus-weighted and exposure-weighted, side by side.

**Discordant-case audit (owner).** 40 (query, delivered result) pairs drawn by seed from queries where two cells
disagree on ED or ED-any, half where the exact-span rule and the judge disagree. The owner sees the question, the
reference span and the delivered body, with no arm, and marks one thing: does this result answer the question? Reported
as the judge's false-hit and false-miss counts on exactly the cases that separate the arms.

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
- **Quota.** Calls share the production API key's quota (CLAUDE.md rule 3): ≤ 1 request/second, stop on the first
  quota error. **Spend ceiling US$ 10** (within D10's US$ 25), tallied per call; the run stops at the ceiling. Planned
  spend ~US$ 2.2 at assumed, unchecked list prices (`sizing-2026-12-14.json`).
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
- the candidates it tests are the ones this diagnostic shows worth testing, on the engine that would be deployed.

Nothing in this section is a commitment to a date or a design.

## 8. Owner time and steps

| step | minutes |
|---|---|
| approve this protocol | 10 |
| pilot audit: 36 items (6 per stratum, 24 the filter kept and 12 it dropped), question + chunk with the span marked; three yes/no marks | 27 |
| discordant-case audit: 40 pairs (§5) | 30 |
| **total** | **67** (v0.1: 117) |

Steps: (1) approval commit → seed; (2) stage 0: copy of record, families, lexical-ease score, parity, payload filter
counts, spend tally; (3) pilot, prompts fixed, pilot audit; (4) generate, filter, embed; (5) run the cells; (6) judge,
discordant-case audit; (7) report (aggregates only) in this directory. Runs may happen during the F0 window: they are
offline and touch nothing F0 reads.

## 9. Review findings: applied, moot under this scope, or deferred

Reviews of v0.1 (2026-12-14, private): Codex (REDESENHAR), Kimi (redesenhar), Grok (freeze after 10 changes).

| finding | voice(s) | status | where |
|---|---|---|---|
| synthetic targets are not demand; adoption on them is the wrong estimand | Kimi, Codex | **applied**: no adoption; natural-query ruler later | §0, §7 |
| C1 limit also changes pools and ranking; F0 already measures it | Codex, Kimi, Grok | **moot**: C1 out, decided by F0 | §0 |
| C4 as designed tests only zeroing history, not the fix; separate fix from reset | Codex, Kimi, Grok | **moot here**: fix in nox-workspace#89 with tests; reset is the owner's | §0 |
| C2 picked by nDCG, underpowered for a +3 pp delivery bar | Kimi, Grok, Codex | **applied**: no bar; rank of first evidence and nDCG reported; intervals stated up front | §4, §5 |
| C2 is a package (FTS pool at L = 5, L3 cap) | Codex, Grok, Kimi | **applied**: named a package, one confound cell each | §1 |
| C3 depends on L | Grok, Codex, Kimi | **applied**: both L, never pooled | §1 |
| no combined C2 + C3 arm | Kimi, Codex | **applied**: 2 × 2 with interaction | §1, §5 |
| baseline on 3.11.6 differs from production under `active` (14/57) | Grok, Kimi, Codex | **applied**: parity per cell, non-transferable cells labelled | §1 |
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
| weighting divergence went to the owner by discretion | Kimi, Grok | **moot**: all three weightings shown side by side, descriptive | §5 |
| v3 real queries in dev vs "no real query text" | Codex | **applied**: v3 queries not used in v1 | §6 |
| PII filter only on the span; judge payloads unfiltered | Codex, Kimi | **applied**: filter on the whole payload of every call | §6 |
| Gemini retention/training terms not documented | Kimi, Grok | **deferred**: stated as not checked; D1 stands | §6 |
| Mac → research host path undocumented; mirror without retention | Grok, Kimi | **applied** | §6 |
| quota shared with production | Codex | **applied** (throttle, stop on quota error, smaller volume); isolation not proven | §6 |
| `assert_aggregate_only` too permissive; grep misses paraphrase | Codex, Kimi | **deferred**: closed schema required before the first committed result | §6 |
| "F0 shows no harm" undefined | Kimi, Codex | **moot**: F0 decides C1 under its own protocol | §0 |
| freeze before stage 0 | Grok | **applied**: nothing is frozen; stage 0 runs after approval | §8 |

## 10. Owner decisions D1–D10 (recorded 2026-12-14 15:20 BRT): which still apply

| id | decision | v1 |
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
- v1, 2026-12-14: rewritten as an engineering diagnostic after the reviews (§9) and the owner's decision (15:38 BRT):
  C1 → F0, C4 → bug fix PR, C2 × C3 factorial at two L with confound cells, no adoption rule, 360 items, 67 owner
  minutes, US$ 10.
