# Ruler v4: span-keyed retrieval and delivery ruler, protocol v0

> **Status: DRAFT v0, NOT APPROVED, NOT FROZEN.** Nothing in this directory has been generated, labelled or run on a
> real query. The owner approved *designing* it on 2026-12-14 14:39 BRT («vamos seguir com os 2», answering a proposal
> whose item 2 was this ruler). Every number below that is not from [`FEASIBILITY.md`](FEASIBILITY.md) or
> `sizing-2026-12-14.json` is a planned value. Changes after approval go by numbered amendment, as in
> `eval/memory-utility/PROTOCOL.md`.

## 0. Purpose and scope

**Decides**, with a confirmation set frozen before any candidate is measured on it:

| id | candidate | origin |
|---|---|---|
| C1 | MCP `limit` 5 → 10 (delivery, not ranking) | Front B: 29 → 44 of 56 v3 queries with evidence in the MCP text |
| C2 | dense pool depth: engine `limit = 2 × L`, output cut to `L` (KNN and pre-dedupe pools doubled) | Front B: the one ranking lever, +0.0365 nDCG@10 on v3 |
| C3 | salience `shadow` (salience out of the ranking) against `active` | Front B: +0.03 nDCG and 29 → 33 queries at limit 5 |
| C4 | the `access_count` correction: count once, after fusion, only delivered ids, with the contaminated history reset | read-only check of 2026-12-13: bumped per leg before fusion |

**Does not decide**: whether the agent *uses* delivered evidence (that is F0 / memory-utility, `eval/memory-utility/`);
abstention (its own ruler); multi-span or temporal reasoning (deferred, §9); chunkers (v4 can compare them, §2.4, but
no chunker is a candidate here).

**Never touches production.** Every run is offline, on a frozen copy, on the research host (§7). No production change of
any kind follows from this ruler before the F0 window closes (2027-01-03 14:34 UTC, or 2027-01-17 if F0 is extended).

## 1. Why a v4

From [`FEASIBILITY.md`](FEASIBILITY.md) §1–§4:

- v3 (57 real queries, 85 anchors) has **no gold in personal documents or OCR** (57.3% of the chunks), while real MCP
  searches returned personal documents in 42% of their slots (86 searches, 2026-10-23 → 11-17).
- v3's gold was **drawn from the legs' own top 40**, so pool depth and other fusion keys are scored against unjudged
  chunks.
- v3's anchors are **bound to one named file and to one chunk**; 43% of personal-document spans and 61% of OCR spans
  occur in more than one place, and a re-chunker that splits an anchor makes it unresolvable.
- v3 has been **used for development**: Front B screened its challengers on it.

## 2. Gold by span

### 2.1 Unit

A **gold span** is a passage of the corpus, stored privately as (all fields private, §8):

| field | content |
|---|---|
| `span_id` | opaque, `sha256(seed ‖ span_norm)[:12]`; the only identifier that may appear in the repository |
| `span_norm` | the passage in the resolver's normalisation (NFKD, no combining marks, collapsed whitespace, lowercase; `eval/resolve-gold-anchors.py`) |
| `span_raw` | the same passage as it appears in its origin chunk |
| `origin` | the chunk and file it was sampled from, with the character offset; the sampling record only, not the gold |
| `family_id` | the document family of the origin file (§3.7) |
| `stratum` | the origin chunk's stratum (§3.1) |
| `context_sha` | sha256 of the 60 normalised characters before and after, to detect a later edit around the span |
| attributes | origin chunk length, offset decile, span length, occurrences on the frozen copy, number of families containing it, document language (stopword heuristic) |

A query has exactly one gold span in v0 (single-evidence questions).

### 2.2 Sampling, independent of any retrieval

Fixed seed, committed in the freeze PR before generation:

1. **Stratum** by the allocation of §6.4.
2. **Document family** uniformly within the stratum, without replacement (one span per family in the confirmation set).
3. **File** uniformly within the family; **chunk** uniformly within the file; **offset** uniformly within the chunk.
4. **Span**: 120–200 normalised characters from the offset, trimmed to whole tokens. If the chunk is shorter than 240
   normalised characters (most sessions, `FEASIBILITY.md` §3), the span is the whole chunk.
5. **Resample** (and count each reason) when the span: occurs in more than 3 families (boilerplate); is mostly digits,
   punctuation or markup (< 50% letters); matches one of the credential/PII pattern classes v3 was scanned with; or the
   owner excluded its folder class (decision D2).

No search engine, index or pool is consulted at any step, which removes v3's selection bias by construction.

### 2.3 Resolution and survival

On the corpus under test, the **gold locations** of a span are **every chunk whose normalised text contains
`span_norm`**, in any file. Copies in other files and in OCR text count: returning any copy delivers the evidence.

- Resolution is recomputed at every run, never cached as ids; ids are never part of the gold.
- **Unresolved** (no chunk contains the span) is decay. On the frozen copy of record it cannot happen; when the ruler is
  reused on a later snapshot, unresolved spans are dropped from that run and their count is the first line of the
  report, as v3's resolver does. A run with more than 10% unresolved stops.
- `context_sha` mismatches are reported (the surrounding text was edited) but do not drop the span.

### 2.4 Mapping to any chunker

The primary metric (§5.1) reads the **delivered text**, not chunk ids, so it needs no mapping. For the secondary
id-level metrics a chunk of any chunker is **relevant** to a span when:

- **full**: its normalised text contains `span_norm` (primary rule); or
- **partial** (sensitivity only): it contains a contiguous run of at least 80% of the span's tokens.

Per chunker, the share of spans that **no single chunk contains in full** is reported as its *reachability ceiling*;
a chunker that splits evidence pays for it there, visibly, instead of inside an unexplained score.

## 3. Queries

### 3.1 Strata

| stratum | kinds (2026-12-13 rule, `audits/2026-12-13-notes-chunking-diagnostic/kinds.py`) | corpus share | MCP exposure share | confirmation | development |
|---|---|---|---|---|---|
| personal-doc | `personal-doc` | 41.0% | 42% | 97 | 40 |
| ocr-cache | `ocr-cache` | 16.3% | 5% | 72 | 31 |
| notes-entities | daily-note, event-log, lesson, decision, typed-memory, report-digest, entity-*, shared-other | 11.7% | 25% | 66 | 28 |
| session | `session` | 14.1% | 24% | 69 | 30 |
| import | `import` | 14.1% | 3% | 69 | 30 |
| other | doc, graph-node, other | 2.8% | 1% | 47 | 21 |
| **total** | | | | **420** | **180** |

Allocation: proportional to the square root of the corpus share above a floor (30 confirmation, 15 development)
(`plan_sizing.py`). Personal documents and OCR together get 40% of the confirmation set, against 0% in v3.

### 3.2 Sources considered

| source | used? | why |
|---|---|---|
| real production queries | **no** | rule 12 forbids storing query text; volume is ~120 searches in 7 weeks (`FEASIBILITY.md` §4); capturing them would change the MCP shim during the F0 window. Their **exposure by stratum** (ids only) is used as a weighting (§5.3) |
| owner-written queries | **optional, 12, reported apart** | the only natural queries available; gold would need pooled judging, so they are a face-validity check (is generated difficulty close to natural difficulty?), not a decision input. Decision D4 |
| queries generated from sampled spans, at three lexical distances | **yes: the whole confirmation set** | sampling independent of retrieval; gold by construction; every stratum reachable; no owner labelling of gold |
| v3 (57 real queries), converted to span gold (its anchors are spans) | **development only** | already used by Front B |

### 3.3 Generation

Gemini, model pinned in the freeze PR (default `gemini-2.5-flash-lite`, the production default; `gemini-2.5-flash` if
the pilot's compliance fails G1). The generator sees **only the origin chunk** with the span marked, never neighbouring
chunks or the file name, and is asked for one question, in Portuguese, that the owner might put to his memory when he
needs exactly the marked information, at one **lexical level** assigned by seeded rotation (one third each):

| level | instruction | mechanical check (§3.4) |
|---|---|---|
| L0 lexical | may reuse the passage's words | none beyond answerability |
| L1 paraphrase | must not use the passage's 3 most distinctive terms (IDF on the frozen corpus) nor any 4-word sequence of it | none of the 3 terms; no shared 4-gram |
| L2 need | describe the need, not the content (what the owner is trying to do or decide) | content-token overlap with the span ≤ 0.25 |

One query per span. A query that fails its level is regenerated once, then dropped (counted).

### 3.4 Mechanical checks

Computed locally, no provider: content tokens (the resolver's normalisation, length ≥ 3, minus the stopword list of
Front B's `fb_analyze.py`), IDF from the frozen copy, the level checks above, and length bounds (4–40 tokens). The
generator's own claim about its level is never trusted.

### 3.5 Validity filter (every item)

A second Gemini call with a different prompt, given the question and the **whole origin chunk** (the owner sees the
same context in §4.3; a reader shown less fabricates disagreement):

1. *sufficient*: the marked span alone answers the question;
2. *specific*: the question does not equally fit any document of its kind (it names enough to single the evidence out);
3. *closed-book*: a separate call, with **no** context, tries to answer; if the verifier judges that answer correct, the
   item is dropped (general knowledge, not memory).

Items failing 1 or 2 are dropped. Drop counts per reason and stratum are reported. Planned attrition 30%
(`sizing-2026-12-14.json`: 858 candidates for 600 kept); stage 0 measures it.

### 3.6 Pilot and gates (development pool only)

60 items generated first, all in development. Gates, fixed now:

- **G1 compliance**: ≥ 80% of L1/L2 items pass their mechanical check on the first try; else revise the prompt
  (development only) and re-pilot once.
- **G2 verifier precision**: the owner audits 40 random items the verifier kept (§4.3); at least 34 of 40 (85%) must be
  valid (answerable by the span, specific, natural enough to ask). Else revise and re-pilot once; a second failure
  stops the ruler and goes back to the owner.
- **G3 judge agreement** (secondary score only): Cohen's κ ≥ 0.6 between the Gemini sufficiency judge and the owner on
  50 pooled items; else the secondary any-evidence score is reported as unvalidated.

### 3.7 Development / confirmation split

- **Document families**: files linked by near-duplicate text (MinHash over 8-word shingles, Jaccard ≥ 0.5) or sharing
  a span-length passage, closed transitively. A synced document and its OCR text are one family. Stage 0 measures the
  family count per stratum.
- **Split by family**, by `sha256(split_seed ‖ family_id)`: one third development, two thirds confirmation, before any
  generation. The split seed is the sha256 of the freeze commit, so nobody can choose it after seeing families.
- The pilot items and v3 are development.
- **Freeze** (one PR, before any candidate runs on any v4 item): protocol version, seeds, model ids and prompts,
  stopword list, the sha256 of the private development and confirmation files, per-stratum counts and drop counts.
  After the freeze the confirmation file is not opened until the arms are registered.
- **Arm registration** (one PR, after development, before confirmation): the exact arms of §6.1 with every switch, the
  primary `L` (§6.2), engine sha256s, the analysis script's sha256. Then one confirmation run.

## 4. Labelling, providers and storage

### 4.1 Who does what

| task | who | scale |
|---|---|---|
| gold | nobody: the sampled span is the gold | all |
| generation | Gemini (§3.3) | ~858 |
| mechanical checks | local script | all |
| validity filter | Gemini (§3.5) | all |
| audit of the filter | owner | 40 (pilot) |
| any-evidence judge, pooled delivered results | Gemini | ~15 results × 600 queries |
| judge calibration | owner | 50 |
| owner-written queries (optional) | owner, gold by pooled judging + owner's confirmation | 12 |

### 4.2 Provider rule

Gemini only (`FEASIBILITY.md` §5: it already receives every chunk for embeddings, KG extraction and answers). No other
provider receives corpus text or generated queries without a new owner decision. Query embeddings are computed once
with the production embedder (`gemini-embedding-001`) and frozen; arm runs make no provider call. The calls share the
production API key's quota (CLAUDE.md rule 3), so they are throttled to ≤ 1 request/second and stop on the first
quota error. Spend ceiling **US$ 25** for the whole ruler, tallied as tokens counted per call × the list price recorded in the
freeze PR; the run stops when the tally reaches it.

### 4.3 Owner time (budget ≤ 2 h)

| step | when | minutes |
|---|---|---|
| decisions table (§11) | before stage 0 | 15 |
| pilot audit: 40 items, each = question + whole origin chunk with the span marked; three yes/no marks | pilot | 30 |
| judge calibration: 50 pooled (query, delivered result) pairs; one mark: does this result answer the question? | after the dev run | 38 |
| owner-written queries (optional): 12 questions about documents the owner remembers; confirm the judged span | pilot | 24 |
| freeze approval | freeze | 10 |
| **total** | | **117** (93 without the optional step) |

Items are shown in a local terminal page on the owner's Mac from the private directory; nothing is uploaded for
labelling. Every audit item is drawn by seed, not chosen.

### 4.4 Private storage

- **`$RULER_V4_DATA`** on the owner's Mac (a directory outside any git tree, mode 0700, files 0600), holding spans,
  queries, splits, labels and per-query results; a mirror on the research host under a 0700 directory.
- A `MANIFEST.sha256` is recomputed **at the destination** after every copy (CLAUDE.md rule 13); a mismatch stops.
- The frozen corpus copy lives only on the research host (decision D6); it is replaceable, because span gold re-resolves
  on any later snapshot.
- The repository holds only: this protocol, code, aggregates, opaque `span_id`s and query ids, and the sha256 of the
  private files.

## 5. Metrics

### 5.1 Primary: evidence delivered at the MCP (`ED@MCP(L)`)

For one query and one arm: run the engine's own `searchHybrid` at limit `L` and render with the engine's own
`formatResultsForAgent` (24,000-character body budget), as Front B's harness did and verified against the engine's
output. **Hit** when the normalised `span_norm` lies entirely inside one result's delivered body. `ED@MCP(L)` = share of
queries with a hit. Binary per query; the unit of analysis is the query (one per family in confirmation).

### 5.2 Secondary

- **span-nDCG@10**: gain 1 at the first rank whose chunk is relevant (§2.4 full) to the query's span, 0 elsewhere,
  ideal = 1 at rank 1 (the ideal comes from the gold, never from the ranking).
- **recall@10** and **hit@L** (span relevant anywhere in the list, delivered or not).
- **ED-any@MCP(L)**: a hit is any delivered result the Gemini judge rates as answering the question, over the pooled
  delivered results of all arms (judge blind to arm). Reported with G3's κ; not a decision input when G3 fails.
- **Delivered size**: median and p90 rendered characters.
- **Latency**: p50/p95 per arm, 5 repetitions per query, arm order rotated, one process per arm, frozen query vectors.
- **ED under the partial rule** (§2.4) and with a 4,000-character cut (brief-sized surface), descriptive.

### 5.3 Strata and weighting

Every metric per stratum and pooled. **Primary pooled estimate = the confirmation set as drawn** (the allocation of
§3.1). Pre-declared sensitivities: corpus-weighted (shares of §3.1) and exposure-weighted (the MCP exposure shares,
recomputed on the stage-0 snapshot). A decision that holds in the primary but flips sign in either sensitivity is
reported as such and goes to the owner (§6.3).

## 6. Candidates, analysis and decision rules

### 6.1 Arms

All on one engine: nox-mem 3.11.6 from npm (Front B's E-3116; the research switches exist only there), `trackAccess`
off, the production search switches, frozen query vectors. The production `dist` is run for B0 as a parity check.

| arm | configuration |
|---|---|
| B0 | production configuration: `limit = 5`, salience `active`, `access_count` as on the snapshot |
| B0@10 | B0 at `limit = 10` |
| C2@L | engine `limit = 2L`, output cut to `L`, else B0@L |
| C3@L | salience `shadow`, else B0@L |
| C4@L | on a copy where `access_count = 0` and `last_accessed_at = NULL` for every chunk (what the corrected counter starts from; recency then falls back to `source_date`, `salience.ts` `recencyComponent`), else B0@L |

### 6.2 Primary `L`

C1 compares B0@10 with B0. C2–C4 are tested at **one** `L`, fixed in arm registration: `L = 10` if F0's reading of its
MCP limit arm (2027-01-11, or 01-25) shows no harm from 10, else `L = 5`. So the confirmation run happens **after** the
F0 reading; development runs may happen during the window (they are offline).

### 6.3 Tests and rules

Paired comparisons on the same queries. Binary primary: exact McNemar p-value and a 95% interval for the difference in
proportions from a paired bootstrap of families stratified by stratum (10,000 resamples, seed in arm registration).
**Holm** across C1–C3 at family-wise 0.05 (superiority); C4 is a non-inferiority test at one-sided 0.025.

| candidate | adopt (eligible for production after F0) | reject | otherwise |
|---|---|---|---|
| C1 limit 10 | ΔED lower bound > 0 (Holm) **and** point ≥ +0.05, **and** F0's limit arm shows no harm | ΔED upper bound < +0.01 | inconclusive: limit stays 5 |
| C2 pool depth | ΔED lower bound > 0 (Holm), point ≥ +0.03; span-nDCG@10 Δ lower bound ≥ −0.01; p95 latency ratio ≤ 1.20 | ΔED upper bound < +0.01, or the latency guard fails | inconclusive: off |
| C3 salience `shadow` | ΔED lower bound > 0 (Holm), point ≥ +0.03; span-nDCG@10 Δ lower bound ≥ −0.01 | ΔED upper bound < +0.01 | inconclusive: `active` stays |
| C4 counter fix + reset | ED(C4) − ED(B0) one-sided lower bound ≥ −0.06 (non-inferior) | — | not non-inferior: **owner decision** (keeping a counter known to be wrong because the ranking leans on it is a decision, not a default) |

Common to all: a rule that passes in the primary estimate but whose point estimate flips sign under either sensitivity
weighting (§5.3) is reported and goes to the owner. C3 and C4 are not combined: if both pass, C3 (no salience) moots C4
for ranking and the counter fix still ships as a correctness change with `tune(search)` scope (CLAUDE.md rule 5).

### 6.4 Sizing (`sizing-2026-12-14.json`)

- McNemar, two-sided 0.05, power 0.80: 155 pairs detect 10 points at 20% discordance (check value), 626 detect 5 points.
- At **420** confirmation queries: minimum detectable difference 0.061 at 20% discordance (0.073 for the first Holm
  step at 0.0125); non-inferiority margin reachable 0.053 at 15% discordance, 0.061 at 20%, hence C4's −0.06 margin.
  If C4's observed discordance exceeds 20%, its result is reported as underpowered, not as non-inferior.
- Front B's v3 readings as planning inputs: C1 (16 gained, 1 lost of 56) needs 45 pairs; C3 at limit 5 (7 gained,
  3 lost) needs **388** at 0.0125: the confirmation size is set by C3.
- Development 180 (+ v3's 57): enough to debug the harness and pick parameterisations, not to estimate.

## 7. Frozen corpus and isolation

- **Corpus of record**: the newest `daily-main` backup at stage 0, copied read-only from the production host's backup
  directory to the research host (reading a backup file is the only contact with the production host), sha256 of the
  decompressed file recorded in the freeze PR.
- **Resolution, sampling and counts** open it with `mode=ro&immutable=1` (no lock, no `-wal`/`-shm`); sha256 checked
  before and after (`run_feasibility.sh` pattern).
- **Arm runs** each use a fresh working copy (engines write telemetry rows), discarded after; `env -i`, explicit
  `NOX_DB_PATH` and `OPENCLAW_WORKSPACE`; `trackAccess` off; a row-count snapshot of every table before and after, as
  Front B did.
- **Wall clock**: salience recency reads `Date.now()`; all arms of a run are interleaved in one session and the start
  and end times are recorded.
- **F0 is not touched.** F0's arms live in the owner's MCP shim (limit arm), the restored MCP instructions and the
  V-shadow observer, all on the production side. Ruler runs start no MCP server, read no shim state, write nothing on
  the production host, change no package, env or cron there, and deploy nothing. The only production-side action is
  copying a backup file once.

## 8. Privacy

- Rule 12 holds: no real query text is read or stored; telemetry is read by id only (`exposure_counts.py` never names
  `query_text`, and a test enforces it).
- Spans, generated queries, labels, judge outputs and per-query results are private (§4.4). Generated queries count as
  private text: they restate private documents.
- The repository receives aggregates per stratum and arm, opaque ids and sha256s. In any cross-tabulation finer than
  stratum × arm (stratum × attribute, per level), cells below 3 are suppressed, so no cell singles out one document.
  A privacy guard (`assert_aggregate_only`) runs on every committed JSON in CI; a grep for each private span's first 40
  characters over the diff runs before every push (the pattern of the 2026-12-13 diagnostic's `privacy_grep.py`).
- No host name, address or home path enters the repository.

## 9. Threats to validity

| threat | direction | mitigation / what is reported |
|---|---|---|
| generated questions are not real demand | unknown | exposure weighting; optional owner-written stratum; v3 alongside in development |
| generator copies the passage's words, favouring FTS | pro-lexical arms | lexical levels with mechanical checks; results per level |
| the generator (Gemini) shares a family with the embedder (`gemini-embedding-001`): paraphrases may sit closer in its space | pro-dense arms | per-level results; a level where the dense-only reading jumps is flagged |
| gold by construction is incomplete: other passages may answer too | against all arms equally in expectation, but more against arms that surface other copies or other documents | ED-any with a calibrated judge, from pooled results |
| the validity filter and judge are one model family | correlated errors | owner audit (G2) and calibration (G3) on random samples |
| the snapshot's `access_count` carries every past search's pre-fusion bumps | B0 is production's ranking as of the snapshot, not a clean salience | stated; C4 measures the reset |
| one span per query, short passages | misses multi-hop and long-form needs | out of scope in v0; reported as a limit |
| personal documents have almost no dates | temporal behaviour untested there | out of scope |
| delivered is not used | ED is an upper bound on utility | the agent-level question is F0's |
| a later snapshot changes the corpus | span gold re-resolves; ids never stored | unresolved count first in every report |
| research host CPU throttled after hours of sustained load | latency | runs kept short; 5 repetitions; arm order rotated |
| small owner samples (40, 50) | wide intervals on G2/G3 | intervals reported with the gates |

## 10. Stage 0 (after approval, before freeze)

1. Copy and record the corpus of record (§7).
2. Measure what `FEASIBILITY.md` §7 lists: families, boilerplate rate, reachability, engine parity, the recency
   fallback in the production `dist`, latency spread, fresh exposure weights.
3. Pilot: 60 development items; gates G1, G2 (owner, 30 min); owner-written queries if D4.
4. Generate, filter, split; freeze PR (owner, 10 min).
5. Development runs and judge calibration (G3, owner, 38 min); arm registration PR.
6. After the F0 reading: confirmation run, one pass; report.

## 11. Owner decisions

All ten decided by the owner on 2026-12-14 at 15:20 BRT ("aceito todas"): each as recommended below.

| id | decision | options | recommendation |
|---|---|---|---|
| D1 | Gemini generation on personal documents and OCR text | yes / no (then those strata get no queries) | **yes**: the same provider and API already receive every chunk for embeddings, KG extraction and answers; no new provider |
| D2 | folder classes of personal documents to exclude from sampling | none / a list | **none by default**; any class you name is excluded and counted |
| D3 | owner time as in §4.3 | 93 min core | **yes** |
| D4 | the 12 owner-written queries | include / skip | **include** (24 min), reported apart as a face-validity check |
| D5 | primary weighting | as drawn (sqrt allocation) / corpus / exposure | **as drawn**, the other two as pre-declared sensitivities |
| D6 | where things live | frozen copy on the research host only; private ruler files on the Mac **and** the research host | **as stated**: the copy is replaceable, the ruler files are small and two verified copies cost nothing |
| D7 | real production queries | exclude / capture | **exclude** (rule 12, tiny volume, F0 freeze); revisit exposure by id after F0 |
| D8 | C1 adoption tied to F0's limit arm | ruler alone / ruler + F0 | **ruler + F0**: delivery is not use |
| D9 | C4 if not non-inferior | keep the counter / fix without reset / decide then | **decide then**, with the numbers |
| D10 | spend ceiling | US$ 25 | **US$ 25**, stop at the ceiling |

## 12. Change log

- v0, 2026-12-14: first draft, not approved.
- v0.1, 2026-12-14: owner's decisions D1–D10 recorded (all as recommended, 15:20 BRT); still a draft, to be reviewed by voices before freezing.
