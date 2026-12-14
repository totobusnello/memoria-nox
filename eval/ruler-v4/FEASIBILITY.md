# Ruler v4: feasibility (2026-12-14)

> **Read with protocol v1.** This note was written for protocol v0 (an adoption ruler for C1–C4). Its measurements
> (§1, §3, §4, §5) stand. Its section pointers in §2, the owner-time table in §6 and the C1/C4 rows in §7 refer to v0;
> v1 is an engineering diagnostic of dense pool depth × salience only, with C1 decided by F0 and C4 fixed as a bug
> (`PROTOCOL.md` §0, §8, §9).

Companion to [`PROTOCOL.md`](PROTOCOL.md) (v0, draft). Every number here comes from the repository, from the audits it
cites, or from two read-only aggregate scripts run on an existing frozen copy. Whatever needs the live database or
private text is marked **to measure in stage 0**. No provider was called and nothing was labelled.

## 1. Sources

| source | what it gives this design |
|---|---|
| `audits/2026-10-27-the-ruler-v3-and-the-third-attribution.md`, `…-v3-scored-and-my-prediction-refuted.md` | how v3 was built: 57 scorable production queries, 85 gold entries keyed by `(source_file, verbatim anchor)`, resolved to chunk ids per run; anchors break loudly |
| `eval/resolve-gold-anchors.py` | the resolver's normalisation (NFKD, no combining marks, collapsed whitespace, lowercase), its 160-character prefix, and its three structural states |
| `audits/2026-12-13-notes-chunking-diagnostic.md` | corpus kinds and shares (66,207 chunks); v3 has no personal-document or OCR gold; gold drawn from the legs' top 40 |
| `audits/2026-12-13-frente-b-search-replays.md` | the Front B candidates and their v3 readings; the MCP renderer (`formatResultsForAgent`, 24,000-character body budget); list length, not the budget, binds |
| three external reviews of 2026-12-13 (Codex, Grok, Kimi), private | what a new ruler must have (§2 below) |
| read-only checks of 2026-12-13, private | `access_count` is bumped per leg, before fusion; ~49 tracked searches touched 2,399 chunks |
| `eval/memory-utility/PROTOCOL.md` | the F0 window (2026-12-13 14:37 UTC → 2027-01-03 14:34 UTC, extension to 2027-01-17) and its live MCP limit arm |
| `feasibility_counts.py`, `exposure_counts.py` (this directory) | the aggregates of §3 and §4 |

**A correction to the premise.** v3 is not keyed by chunk id: it is keyed by file plus a verbatim anchor and resolved
to ids at each run (that was the v1/v2 → v3 repair). The id-keyed gold that was 62% dead is the one the 2026-05 "do not
do" rule rested on. What v3 still lacks for this job is different:

1. **Coverage.** Its 85 gold entries live in `shared/` (39), `memory/` (22), `events/` (16), `sessions/` (4) and four
   singletons. None is a personal document or OCR text, which are 57.3% of the chunks.
2. **Selection.** Its gold was drawn from the union of the BM25-OR and KNN top 40 of its day, so evidence both legs miss
   could not become gold, and depth or other fusion keys are scored against unjudged chunks.
3. **Chunk and file binding.** An anchor is searched only inside its named file and must resolve to chunks there
   (byte-identical copies and the entity frontmatter/compiled pair excepted). The same text in another file is not
   gold, so a system that returns the other copy scores a miss. A re-chunker that splits an anchor turns it
   `unresolved`, so v3 cannot compare chunkers. Scoring is per resolved id.
4. **Use.** Front B (2026-12-13) screened its challengers on v3. It is now development data, not a confirmation ruler.

## 2. What the three reviews asked for, and where the protocol answers

| request | reviewer(s) | protocol |
|---|---|---|
| sample evidence independently of any retrieval pool | Kimi 1, Codex 4.1 | §2.2 |
| gold by atomic span, so a later split can still be scored and delivery can be measured | Kimi 2, Codex risk 3 | §2.1, §2.4 |
| oversample personal documents and OCR | Grok, Codex table | §3.1 |
| paraphrases at controlled lexical distance; the generator must not see neighbouring chunks | Codex risk 1, Grok, Kimi 3 | §3.3, §3.4 |
| development and confirmation separated, split by file/document family | Kimi 4, Codex | §3.7 |
| gold by construction is incomplete: judge the pooled results too, keep two scores | Codex risk 2 | §5.2 |
| primary outcome = evidence inside the budget, not nDCG alone | Grok, Kimi | §5.1 |
| three weightings: balanced, corpus, demand | Codex risk 4 | §5.3 |
| 300 questions do not power 3 pp | Codex risk 5 | §6.4 |
| human audit of a sample | Kimi 3 (50–60), Codex (≥ 20%) | §4.3: 40 + 50 items within the 2 h budget; verifier on 100% |

The reviews' cost estimates (Kimi: 1–2 days of human review; Codex: 3–6 days including review) assume humans label
gold. This design does not: gold is fixed by construction (the sampled span) and a pinned model filters validity on
every item, so the owner's time goes to **auditing** the filter and the judge on random samples (§4.3).

## 3. The corpus, by stratum (frozen copy, 2026-12-13)

Copy: the diagnostic's `limit = 10` working copy of the 2026-12-13 `daily-main` snapshot on the research host (chunks
untouched since the copy; the harness only appended telemetry rows). Opened with `mode=ro&immutable=1`; sha256 of the
file equal before and after (`feasibility-counts.json`, `frozen_copy_sha256`). The 17 kind counts reproduce the
diagnostic's table exactly (personal-doc 27,166; ocr-cache 10,806; …), so the kind rule is the same.

| stratum (kinds) | chunks | share | files | chunks/file median · p90 · max | length p10 · median · p90 | with vector | with `source_date` |
|---|---|---|---|---|---|---|---|
| personal-doc | 27,166 | 41.0% | 4,832 | 1 · 9 · 898 | 482 · 3,080 · 3,930 | 100% | 14.9% |
| ocr-cache | 10,806 | 16.3% | 2,821 | 1 · 6 · 165 | 1,054 · 3,133 · 3,984 | 100% | 0.0% |
| notes-entities (daily-note, event-log, lesson, decision, typed-memory, report-digest, entity-*, shared-other) | 7,731 | 11.7% | 2,635 | 1 · 6 · 217 | 116 · 442 · 3,895 | 100% | 76.2% |
| session | 9,313 | 14.1% | 538 | 8 · 37 · 337 | 84 · 144 · 250 | 99.9% | 100% |
| import | 9,363 | 14.1% | 703 | 5 · 29 · 657 | 183 · 453 · 1,940 | 100% | 100% |
| other (doc, graph-node, other) | 1,828 | 2.8% | 1,074 | 1 · 1 · 311 | 98 · 220 · 1,761 | 100% | 58.3% |

Readings:

- **Enough independent units everywhere.** The smallest stratum has 538 files; the confirmation plan draws at most
  ~100 spans per stratum, one per document family (§3.7), so no stratum runs out of families even if clustering merges
  several files per family (**family count: to measure in stage 0**).
- **Sessions are short.** Only 1,116 of 9,313 session chunks have 240 normalised characters or more; a session span is
  the whole chunk when the chunk is shorter than 240 (§2.2).
- **Personal documents and OCR have almost no dates** (14.9% and 0%), so temporal questions cannot be a family there.

### Span uniqueness (150 seeded probes per stratum; spans live in memory only)

A span is cut at a uniform offset of a uniformly drawn chunk (≥ 240 normalised characters), trimmed to whole tokens,
and searched in the whole normalised corpus.

| stratum | probed (120 chars) | found once | repeated in one file only | in several files | also in another stratum |
|---|---|---|---|---|---|
| personal-doc | 143 | 81 (57%) | 13 | 49 (34%) | 25 (17%), all in ocr-cache |
| ocr-cache | 148 | 57 (39%) | 1 | 90 (61%) | 55 (37%), all in personal-doc |
| notes-entities | 145 | 107 (74%) | 12 | 26 (18%) | 0 |
| session | 148 | 120 (81%) | 3 | 25 (17%) | 0 |
| import | 147 | 131 (89%) | 0 | 16 (11%) | 0 |
| other | 150 | 148 (99%) | 0 | 2 (1%) | 0 |

80- and 160-character spans move these shares by a few points in either direction (`feasibility-counts.json`).

**What this decides.** A span-keyed gold cannot require uniqueness: 43% of personal-document spans and 61% of OCR
spans occur in more than one place, and more than a third of OCR spans also occur in a personal document (the same
document reached the corpus twice, as a synced file and as OCR text). So **every chunk that contains the span is a gold
location** (§2.3), and the dev/confirmation split must keep copies of one document on the same side (document
families, §3.7). v3's resolver searches only the named file; at these rates that would score a miss whenever the
system returns the other copy of the same text, in the two largest strata above all.

## 4. Exposure: what real searches put in front of the agent

`exposure_counts.py` maps the internal ids in `search_telemetry.top_chunk_ids` (written since 2026-08-28; the query
text is not read) to strata on the same copy. Probes and the canary are excluded.

| surface | searches with ids | window | live ids | personal-doc | notes-entities | session | ocr-cache | import | other |
|---|---|---|---|---|---|---|---|---|---|
| MCP | 86 | 2026-10-23 → 11-17 | 479 (9 dead) | **202 (42%)** | 120 (25%) | 115 (24%) | 22 (5%) | 14 (3%) | 6 (1%) |
| CLI | 29 | 2026-10-18 → 12-06 | 126 (18 dead) | 0 | 42 (33%) | 65 (52%) | 0 | 9 (7%) | 10 (8%) |
| answer | 3 | 2026-10-27 → 11-01 | 28 (2 dead) | 0 | 18 | 7 | 0 | 3 | 0 |

Top-1 of the MCP searches: personal-doc 29, notes-entities 29, session 22, ocr-cache 3, import 1 (of 84 live).

Readings:

- **Real MCP searches do reach personal documents**: 42% of what they returned, against 2.8% of v3's top-10 slots
  (diagnostic). A ruler without that stratum measures a different workload.
- This is **exposure, not demand**: a returned chunk is not a relevant one, and 86 searches in 26 days, all before the
  MCP instructions were lost on 2026-11-17, are a small and dated sample. It is used only as a sensitivity weighting
  (§5.3).
- **Real-query volume is tiny**: 86 MCP + 29 CLI + 3 answer searches with ids in ~7 weeks. A ruler of real queries would
  take months to reach a few hundred and would need the query text, which rule 12 forbids storing (§3.2).

## 5. Data flows: which providers already receive this content

| provider | already receives | evidence |
|---|---|---|
| Google, Gemini API, embeddings | **every chunk's text** (`gemini-embedding-001`; 100% of personal-doc, OCR and notes chunks have a vector) | §3 table; CLAUDE.md (hybrid search) |
| Google, Gemini API, generation | chunk text for KG extraction (74.7% of a KG evidence sample was personal documents) and the answer path (`gemini-2.5-flash-lite`, default) | `audits/2026-10-22-kg-s1-precision.md`; nox-mem `src/lib/answer/config.ts` |
| Google, Document AI | OCR of documents (4,694 chunks with `ocr_engine = google_doc_ai`; 5,728 local tesseract) | aggregate on the frozen copy, 2026-12-14 |
| Anthropic | the chunks an MCP search delivers to the owner's sessions, at use time | §4 table |
| any other | nothing in this design | — |

**Plan:** generation, validity filtering and the pooled judge use **Gemini only** (the same API, already sent this text
for embeddings, KG extraction and answers). No new provider. Using the generation endpoint on personal documents in bulk
is still a new *use*, so it is owner decision D1 (`PROTOCOL.md` §11).

## 6. Owner time: feasible within 2 h

| item | minutes | why it cannot be skipped |
|---|---|---|
| decisions table (§11) | 15 | the open choices are the owner's |
| pilot validity audit, 40 items | 30 | estimates the verifier's precision; the gate before full generation |
| judge calibration, 50 items | 38 | the secondary score's judge must be calibrated against a human |
| owner-written queries, 12 (optional) | 24 | a natural-query face-validity check, reported apart |
| freeze approval | 10 | approve the frozen ruler before the confirmation set is sealed |
| **total** | **117** (93 without the optional item) | |

Feasible because no gold is labelled by a human: the span that generated a question is its gold. A design that needed
the owner to locate gold for owner-written or real queries would not fit: v3's 57 queries needed pooled judging of
40 candidates each. **No objection is raised.**

## 7. To measure in stage 0 (needs private text or a new snapshot)

| quantity | why it matters | where |
|---|---|---|
| document families per stratum (near-duplicate clusters of files) | the split unit and the effective n | research host, private |
| boilerplate rate (spans found in > 3 families) | resampling cost | research host, private |
| generation compliance with the lexical levels, and verifier drop rate | attrition (planned 30%) and the generation size | Gemini, dev pool only |
| verifier precision against the owner (40 items) and judge agreement (50 items) | gates G2 and G3 | owner, private |
| span reachability per chunker (share of spans no single chunk contains) | the chunker comparison's ceiling | research host |
| engine parity on the new snapshot (production `dist` vs 3.11.6 with salience `shadow`: identical lists) | the engines are interchangeable where they should be | research host |
| salience recency fallback when `last_accessed_at` is NULL (arm C4) | the reset arm is defined by it | engine source, then the copy |
| latency spread over 5 repetitions | the p95 guard of C2 | research host |
| `top_chunk_ids` of MCP searches after 2026-12-13 (instructions restored) | an up-to-date exposure weighting | the stage-0 snapshot, ids only |

## 8. Files

| file | what |
|---|---|
| `feasibility_counts.py`, `run_feasibility.sh` | §3, with the sha256-before/after check |
| `exposure_counts.py` | §4 |
| `feasibility-counts.json`, `exposure-counts.json` | the aggregates above; pass the privacy guard in CI |
| `plan_sizing.py`, `sizing-2026-12-14.json` | `PROTOCOL.md` §6.4; CI re-runs and diffs it |
| `tests/test_ruler_v4.py` | fixture tests: the kind rule equals the diagnostic's, the privacy guard rejects text and paths, the scripts never print fixture text or read `query_text`, sizing check values |
