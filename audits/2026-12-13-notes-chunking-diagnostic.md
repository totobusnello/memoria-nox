# Notes chunking diagnostic: does the BEAM mechanism exist in the production corpus?

2026-12-13. Diagnosis only: read-only on production, no product code changed, no deploy, no default changed.
Owner's request (2026-12-13 09:39 BRT): «vamos comecar pelo diagnostico».

**Question.** The BEAM confirmation (`eval/q4-comparison/confirm-beam/RESULTS.md`) found that block files gave chunks of
median 886 characters (p90 2,009) mixing several messages, against median 308 for one file per message, and that the
EC@4k gain of one file per message was concentrated in gold of 2,000 characters or less. The proposed mechanism: one
chunk mixing several unrelated items dilutes its embedding and fills the context budget, so retrieval of one short item
fails. This audit asks whether that mechanism exists in nox-mem's production corpus of notes and entities, and how large
it is. It describes; it does not test a hypothesis and recommends nothing beyond what the numbers show.

**Privacy.** The corpus is the owner's private notes and this repository is public. Everything below is aggregates,
directory-level kinds and `query_id`s. Per-chunk working files stay on the research host and on the owner's Mac.

## Definitions (fixed and committed before any number was computed)

### Corpus and search path

- **Snapshot**: the newest `daily-main` backup of the production database at the time of the run, copied off the
  production host (read-only there), decompressed on the research host. Every number in this audit is on that snapshot.
- **Search path**: `searchHybrid` from the production `dist/` (copied from the production host, all 814 files
  byte-identical by sha256), driven by the unchanged harness of the 2026-11-30 gate (D78, `run-gold-eval-v3.mjs`,
  sha256 `d52eff9a…`): `trackAccess = false`, search switches copied from the running production process
  (`NOX_SALIENCE_MODE=active`, `NOX_SECTION_BOOST_MODE=active`, `NOX_MUTEX_QUERY_ENTITY_THRESHOLD=2`,
  `NOX_RERANKER_MODE=off`; the other `NOX_*` switches of the process have no consumer in the search path), `env -i`,
  explicit `NOX_DB_PATH` and `OPENCLAW_WORKSPACE` on the research host.
- **Two runs**, each on its own copy of the snapshot: `limit = 10` (the scored run) and `limit = 100` (the deep list,
  for diagnosis only; `searchHybrid` sizes its candidate pools from `limit`, so its first ten need not equal the
  `limit = 10` list, and the share where they agree is reported).

### Ruler

PT-BR golden set v3 (`eval/golden-queries-v3.jsonl`, private, sha256 `bf278f93…`), gold keyed by `source_file` +
verbatim anchor, resolved on the snapshot by `eval/resolve-gold-anchors.py` (sha256 `add09e2c…`). If the resolver exits
non-zero the ruler no longer resolves and the audit stops. Scored queries: status `accepted` (strict) plus
`accepted_marginal` (reported separately), as in D78. The gold of a query is the union of the ids its gold entries
resolve to.

### Part A: kinds, length, items

- **Kind** of a chunk: derived from the directory part of `source_file` and from `section`, by the rule in
  "Kinds" below (fixed after listing the directory vocabulary and before computing any length or item count).
- **Length**: characters (Unicode code points) of `chunk_text`.
- **Item-start line**: a line of the chunk matching one of: a markdown heading (`^ {0,3}#{1,6}\s+\S`); a top-level list
  item (indentation 0 or 1 space, bullet `-*+•` or `N.`/`N)`); a line that begins, after an optional bullet, `**`, `[`
  or `(`, with a date (`YYYY-MM-DD`, `D/M`, `D/M/YY(YY)`) or a clock time (`H:MM`); a table row that is neither the
  separator row nor the header row; a speaker turn (`user:`, `assistant:`, `human:`, `system:`, case-insensitive,
  optionally in bold). Each line counts once.
- **items(chunk)** = max(1, number of item-start lines). A chunk with no marker is one prose item.
- **Multi-item chunk**: items ≥ 3.
- Sensitivities, reported next to the primary rule and never instead of it: *all markers* (list items at any
  indentation, so nested bullets count) and *paragraphs* (non-empty blocks separated by blank lines).
- The rule counts structure, not topic. It cannot tell three bullets about one subject from three unrelated ones; it is
  an upper bound on "mixes several unrelated items".

### Kinds

Fixed after listing the snapshot's directory vocabulary (directory prefixes, `section`, `chunk_type`, `source_type`
counts) and before computing any length or item count. First matching rule wins
(`2026-12-13-notes-chunking-diagnostic/kinds.py`):

| kind | rule |
|---|---|
| `entity-compiled`, `entity-frontmatter`, `entity-timeline` | `section` is that value (entity files under `memory/entities/`) |
| `personal-doc` | under `memory/mac-docs/` (personal documents synced from the Mac) |
| `ocr-cache` | under `tools/nox-mem/cache/` (OCR text of documents) |
| `import` | under `shared/imports/` (static imports of repositories) |
| `session` | under `sessions/` (distilled agent session transcripts) |
| `event-log` | under `events/` (event logs from the Mac and the hosts) |
| `daily-note` | a file directly in `memory/` or `agents/<a>/memory/` whose name starts with `YYYY-MM-DD` |
| `lesson` | `chunk_type = 'lesson'`, or under `shared/lessons/` or `memory/lessons/` |
| `decision` | `chunk_type = 'decision'`, or under `shared/decisions/` or `memory/decisions/` |
| `typed-memory` | any other file directly in `memory/` or `agents/<a>/memory/`, or under `memory/feedback/` |
| `report-digest` | under `memory/{reports,digests,dreaming,archive,_archive,.dreams}/` |
| `graph-node` | `chunk_type = 'graph_node'` |
| `doc` | under `docs/` |
| `shared-other` | any other path under `shared/`, or a root-level file with `chunk_type = 'shared'` |
| `other` | everything else |

### Part B: outcomes per query

- **Rendering** (the BEAM renderer): the `chunk_text` of the `limit = 10` results joined by `"\n\n"`, in rank order;
  the context budget is its first 4,000 characters.
- **Anchor position**: the gold anchor located inside its chunk with the resolver's normalisation (NFKD, accents
  dropped, whitespace collapsed, lower case), mapped back to raw character offsets; when only the resolver's
  160-character prefix matches, the prefix span is used and the count of such entries is reported.
- **hit@10 delivered**: some gold id is in the top 10 and its anchor ends within the first 4,000 characters of the
  rendering.
- **Budget failure**: some gold id is in the top 10 but no gold anchor ends within the first 4,000 characters.
  Sensitivity: the looser criterion "the gold chunk *starts* within the first 4,000 characters".
- **Ranking failure**: no gold id in the top 10; split into *beyond 10* (present in the `limit = 100` list) and
  *absent from the deep list*.
- **nDCG@10 strict**: as D78 computed it (the harness's own formula: binary relevance of the gold ids, ideal =
  min(|gold|, 10) ones), mean over the strict queries; recomputed independently from the ranked ids and required to
  equal the harness's per-query value.
- Breakdowns, at the level of gold entries (one ruler gold entry, represented by its best-ranked resolved id): by kind
  of the gold chunk, by whether the gold chunk is multi-item, by gold-chunk length, and anchor length against
  gold-chunk length (the share of the chunk the anchor occupies).

### Isolation and acceptance

- The search runs only against copies under the research host's working directory; production's database is never
  opened. Every ordinary table of each copy is row-counted before and after its run; the only delta allowed is the one
  the harness documents (`search_telemetry`, one row per search; `reflect_cache` if touched).
- No chunk text, anchor text, file name below directory level, or query text enters this repository. The diff is
  grepped for every anchor string of the ruler before the PR; the count of hits is reported.

## Run

| | |
|---|---|
| Snapshot | `daily-main` of 2026-12-13 03:00:01 UTC, 66,207 chunks, `user_version` 18; sha256 of the `.gz` checked at the destination against the source; the decompressed copy's sha256 unchanged after all runs |
| Search build | production `dist/`, 814 files byte-identical by sha256; `better-sqlite3` 12.11.1 and `sqlite-vec` 0.1.10-alpha.1 as in production; Node v22.23.2 on the research host (production runs v24.22.1) |
| Runs | 2026-12-13 13:01:54–13:04:08 UTC; `limit = 10` on `NOX_DB_PATH=/root/diag-notas/db-k10.db`, `limit = 100` on `NOX_DB_PATH=/root/diag-notas/db-k100.db` (research host); 0 errors; median latency 786 ms (`limit = 10`) |
| Provider calls | 57 query embeddings per run (`gemini-embedding-001`), 57 of 57 succeeded in each run, so the semantic leg ran; estimated cost US$ 0.0002 in total |
| Ruler | `resolve-gold-anchors.py` **exit 0**: 85 gold entries, 81 resolved, 2 moved, 1 structural, 1 duplicate, 0 ambiguous, 0 unresolved; `--selftest` PASS; the resolved gold ids equal those of the D78 snapshot for 57 of 57 queries |
| Anchors located | 82 by the full normalised anchor, 3 by the 160-character prefix, 0 not found; cross-check: for the 60 top-10 gold entries whose anchor occurs verbatim in the raw chunk, the offset and the delivered flag agree with a plain string search in 60 of 60 |

**Isolation.** Production's database was never opened; on the production host this audit only read: the backup file
(hash and copy), the `dist/` tree (copy), the gate document, the running process's `NOX_*` environment, and
`git log`/`rev-parse`. Each run had its own copy. Row counts of all 38 ordinary tables before and after, per copy:

| copy | table | rows added |
|---|---|---|
| `db-k10` | `search_telemetry` | 57 (one per search, documented by the harness) |
| `db-k10` | `provider_telemetry` | 57 (one per embedding call; not in the harness's comment; read only by the observability collectors and the API, not by search) |
| `db-k100` | `search_telemetry` | 57 |
| `db-k100` | `provider_telemetry` | 57 |

No other table changed, `access_count` included (`trackAccess = false`).

## A. Corpus composition

Primary item rule; the last two columns are the sensitivities. Length in characters, medians rounded.

| kind | chunks | % chunks | % chars | length median | length p90 | items median | multi-item % chunks | multi-item % chars | all markers % chunks | paragraphs % chunks |
|---|---|---|---|---|---|---|---|---|---|---|
| `daily-note` | 1,763 | 2.7% | 0.7% | 361 | 862 | 4 | 75.0% | 85.5% | 75.9% | 30.9% |
| `event-log` | 2,173 | 3.3% | 2.9% | 847 | 3,900 | 4 | 67.0% | 94.4% | 67.0% | 20.9% |
| `session` | 9,313 | 14.1% | 1.2% | 144 | 250 | 1 | 0.0% | 0.0% | 0.0% | 0.0% |
| `lesson` | 322 | 0.5% | 0.6% | 1,488 | 3,974 | 8 | 70.8% | 90.5% | 70.8% | 23.6% |
| `decision` | 123 | 0.2% | 0.2% | 1,052 | 3,973 | 6 | 71.5% | 90.7% | 71.5% | 24.4% |
| `typed-memory` | 1,002 | 1.5% | 1.4% | 750 | 3,969 | 6 | 65.4% | 90.8% | 65.4% | 23.5% |
| `report-digest` | 360 | 0.5% | 0.8% | 3,863 | 3,960 | 17 | 83.1% | 95.1% | 86.1% | 14.2% |
| `entity-compiled` | 239 | 0.4% | 0.1% | 421 | 857 | 3 | 50.2% | 74.5% | 50.2% | 76.6% |
| `entity-frontmatter` | 239 | 0.4% | 0.0% | 198 | 263 | 1 | 0.0% | 0.0% | 0.0% | 0.0% |
| `entity-timeline` | 387 | 0.6% | 0.0% | 75 | 101 | 1 | 0.0% | 0.0% | 0.0% | 0.0% |
| `import` | 9,363 | 14.1% | 6.0% | 453 | 1,940 | 5 | 70.3% | 71.6% | 72.9% | 59.3% |
| `personal-doc` | 27,166 | 41.0% | 59.2% | 3,080 | 3,930 | 1 | 27.0% | 30.2% | 27.6% | 64.8% |
| `ocr-cache` | 10,806 | 16.3% | 25.5% | 3,133 | 3,984 | 1 | 21.6% | 23.7% | 21.6% | 51.2% |
| `doc` | 680 | 1.0% | 0.8% | 1,346 | 2,723 | 1 | 20.4% | 31.9% | 20.4% | 83.5% |
| `shared-other` | 1,123 | 1.7% | 0.4% | 331 | 858 | 5 | 69.9% | 75.5% | 70.3% | 61.7% |
| `graph-node` | 1,046 | 1.6% | 0.1% | 134 | 252 | 1 | 0.0% | 0.0% | 0.0% | 0.0% |
| `other` | 102 | 0.1% | 0.1% | 406 | 1,065 | 5 | 69.6% | 85.1% | 70.6% | 37.2% |
| **all** | 66,207 | 100% | 100% | 1,645 | 3,912 | 1 | 32.4% | 34.9% | 33.0% | 47.6% |

Reading of A:

- **Notes and entities are mostly multi-item; the bulk of the corpus is not notes.** Grouping, after the census and
  for description only, the kinds `daily-note`, `event-log`, `lesson`, `decision`, `typed-memory`, `report-digest`,
  `entity-*` and `shared-other`: 7,731 chunks (11.7% of the corpus), length median 442 and p90 3,895, **64.1% of the
  chunks and 90.2% of the characters multi-item**. Personal documents and OCR text are 57.3% of the chunks and 84.7% of
  the characters; under this rule they are mostly prose (27.0% and 21.6% multi-item).
- **Some kinds are already one item per chunk.** Sessions (median 144 characters), entity timelines (75), entity
  frontmatter and graph nodes: 0.0% multi-item.
- **Long chunks sit at a ceiling near 4,000 characters.** p90 is 3,900–3,984 in seven kinds; 6,944 chunks are 3,900
  characters or longer and 52 exceed 4,000 (maximum 15,517). One such chunk fills the BEAM context budget alone.
- Against BEAM's block files (median 886, p90 2,009): daily notes are shorter (361 / 862), event logs are similar at
  the median and much longer at p90 (847 / 3,900), lessons, decisions and typed memory are longer (median 750–1,488,
  p90 ~3,970).
- The *all markers* sensitivity moves no kind by more than 3 points; *paragraphs* gives a different picture for notes
  (daily notes 30.9%: their items are bullets without blank lines between them), which is why it is not the primary
  rule.

## B. Ruler run

nDCG@10 strict **0.4664** over 56 queries (0.4645 with the marginal one), recall@10 0.7076, MRR 0.4347, 10 zero-hit
queries; the independent recomputation equals the harness's value for every query. For reference, D78's candidate arm
on the 2026-11-29 snapshot: 0.4700, 0.7076, 0.4370, 10 zero-hit. Strict nDCG counts only the ruler's gold as relevant,
so it is a lower bound (an unjudged result is not a miss; see `audits/2026-11-30-expansion-pooled-recheck.md`); every "failure" below means *the gold was not
delivered*, not that nothing relevant was.

### Outcomes per query

| outcome | strict (56) | with marginal (57) | query_ids |
|---|---|---|---|
| hit delivered | 39 | 40 | 45, 46, 47, 48, 50, 52, 53, 54, 56, 57, 58, 59, 61, 62, 65, 66, 70, 71, 73, 75, 76, 77, 78, 80, 81, 84, 86, 87, 88, 90, 92, 95, 98, 102, 103, 105, 106, 107, 109, 110 |
| budget failure | 7 | 7 | 60, 64, 67, 69, 91, 96, 104 |
| ranking beyond 10 | 4 | 4 | 63, 97, 100, 108 |
| ranking absent from deep | 6 | 6 | 51, 55, 72, 74, 82, 101 |

Sensitivity: with the looser budget criterion (the gold chunk *starts* within 4,000 characters), budget failures are 5
instead of 7 (Q67's chunk starts at 3,832 and its anchor crosses the boundary; Q91's anchor is 3,183 characters inside
its own chunk).

**The context budget binds.** The median top 10 renders to 10,601 characters (p90 15,792); a median of 4 results (range
1–10) fit whole in the first 4,000. Top-10 chunks: length median 505, p90 3,763; 53.3% multi-item.

### By kind of the gold chunk (gold entries)

One row per ruler gold entry (85), represented by its best-ranked resolved id. "Beyond 10": absent from the `limit = 10`
list, present in the `limit = 100` list.

| gold-chunk kind | gold entries | delivered | budget failure | beyond 10 | absent from deep | gold-chunk length median | anchor length median | anchor share of chunk (median) | multi-item entries |
|---|---|---|---|---|---|---|---|---|---|
| `daily-note` | 6 | 3 | 1 | 2 | 0 | 292 | 128 | 33.9% | 4 |
| `decision` | 1 | 0 | 0 | 1 | 0 | 578 | 400 | 69.2% | 0 |
| `doc` | 1 | 1 | 0 | 0 | 0 | 1,383 | 199 | 14.4% | 0 |
| `entity-compiled` | 3 | 3 | 0 | 0 | 0 | 958 | 96 | 10.0% | 3 |
| `entity-timeline` | 7 | 6 | 0 | 1 | 0 | 126 | 124 | 100.0% | 0 |
| `event-log` | 16 | 7 | 4 | 1 | 4 | 3,508 | 200 | 5.7% | 16 |
| `import` | 22 | 16 | 1 | 3 | 2 | 650 | 154 | 14.1% | 19 |
| `lesson` | 5 | 1 | 1 | 1 | 2 | 1,015 | 104 | 12.3% | 4 |
| `other` | 2 | 2 | 0 | 0 | 0 | 1,455 | 208 | 19.8% | 2 |
| `session` | 4 | 3 | 0 | 0 | 1 | 238 | 129 | 52.6% | 0 |
| `shared-other` | 13 | 6 | 4 | 0 | 3 | 470 | 200 | 41.6% | 9 |
| `typed-memory` | 5 | 2 | 1 | 2 | 0 | 1,641 | 52 | 6.9% | 4 |

### By whether the gold chunk is multi-item

| gold chunk | gold entries | delivered | budget failure | beyond 10 | absent from deep | gold-chunk length median | anchor length median | anchor share of chunk (median) | multi-item entries |
|---|---|---|---|---|---|---|---|---|---|
| `multi_item (items>=3)` | 61 | 36 | 9 | 6 | 10 | 958 | 161 | 10.7% | 61 |
| `single (items<3)` | 24 | 14 | 3 | 5 | 2 | 376 | 143 | 61.2% | 0 |

Queries, by whether any of their gold chunks is multi-item:

| queries | n | delivered | budget failure | beyond 10 | absent from deep | nDCG@10 mean (incl. marginal) |
|---|---|---|---|---|---|---|
| any gold chunk multi-item | 42 | 30 | 5 | 1 | 6 | 0.4724 |
| no gold chunk multi-item | 15 | 10 | 2 | 3 | 0 | 0.4423 |

### By gold-chunk length

| gold-chunk length | gold entries | delivered | budget failure | beyond 10 | absent from deep | gold-chunk length median | anchor length median | anchor share of chunk (median) | multi-item entries |
|---|---|---|---|---|---|---|---|---|---|
| `chunk_len<=1000` | 53 | 32 | 6 | 10 | 5 | 440 | 136 | 42.5% | 32 |
| `1001-2000` | 15 | 10 | 1 | 1 | 3 | 1,322 | 161 | 12.2% | 12 |
| `2001-4000` | 17 | 8 | 5 | 0 | 4 | 3,697 | 200 | 5.6% | 17 |

### Anchor against chunk, by outcome

| entry outcome | gold entries | gold-chunk length median | anchor length median | anchor share median | multi-item share |
|---|---|---|---|---|---|
| hit delivered | 50 | 559 | 144 | 21.2% | 72.0% |
| budget failure | 12 | 892 | 200 | 11.0% | 75.0% |
| ranking beyond 10 | 11 | 578 | 124 | 25.3% | 54.5% |
| ranking absent from deep | 12 | 1,284 | 194 | 13.2% | 83.3% |

### Who fills the budget (descriptive extra, added after the first pass)

Composition of the 570 top-10 slots of the `limit = 10` run, ordered by share of the first 4,000 rendered characters:

| kind | top-10 slots | % of slots | share of the first 4,000 characters | length median | multi-item share |
|---|---|---|---|---|---|
| `import` | 93 | 16.3% | 20.5% | 584 | 73.1% |
| `event-log` | 47 | 8.2% | 16.6% | 3,697 | 95.7% |
| `entity-compiled` | 59 | 10.3% | 11.9% | 558 | 57.6% |
| `daily-note` | 55 | 9.7% | 10.4% | 365 | 61.8% |
| `typed-memory` | 28 | 4.9% | 7.9% | 1,669 | 85.7% |
| `shared-other` | 64 | 11.2% | 7.5% | 443 | 70.3% |
| `lesson` | 40 | 7.0% | 6.1% | 946 | 62.5% |
| `decision` | 17 | 3.0% | 5.8% | 3,946 | 88.2% |
| `personal-doc` | 16 | 2.8% | 3.7% | 3,036 | 37.5% |
| `session` | 82 | 14.4% | 2.6% | 157 | 0.0% |
| `doc` | 8 | 1.4% | 2.5% | 1,056 | 0.0% |
| `other` | 4 | 0.7% | 1.6% | 1,455 | 100.0% |
| `entity-timeline` | 28 | 4.9% | 1.2% | 132 | 0.0% |
| `entity-frontmatter` | 16 | 2.8% | 1.1% | 246 | 0.0% |
| `report-digest` | 6 | 1.1% | 0.7% | 3,490 | 66.7% |
| `graph-node` | 7 | 1.2% | 0.0% | 123 | 0.0% |

Event logs hold 8.2% of the slots and 16.6% of the budget; sessions hold 14.4% of the slots and 2.6% of the budget.

The seven budget failures, with what sits above the gold:

| query_id | gold rank (limit 10) | gold kind | gold multi-item | characters before the gold chunk | anchor offset inside the gold chunk | chunks above | of which multi-item | their length median |
|---|---|---|---|---|---|---|---|---|
| 60 | 10 | `event-log` | yes | 8,945 | 1,384 | 9 | 2 | 524 |
| 64 | 3 | `event-log` | yes | 4,492 | 0 | 2 | 2 | 2,244 |
| 67 | 9 | `import` | no | 3,832 | 0 | 8 | 5 | 366 |
| 69 | 10 | `lesson` | yes | 8,620 | 40 | 9 | 5 | 673 |
| 91 | 3 | `typed-memory` | yes | 1,795 | 3,183 | 2 | 0 | 896 |
| 96 | 8 | `shared-other` | no | 9,852 | 0 | 7 | 4 | 480 |
| 104 | 6 | `shared-other` | yes | 4,694 | 28 | 5 | 3 | 457 |

Across the seven: gold median rank 8, median 4,694 characters before the gold chunk, 42 chunks above it, 21 of them
multi-item, length median 491. Five failures are the gold ranked 6–10 behind ordinary chunks; Q64 is the gold at rank 3
behind two long multi-item chunks (one event log); Q91 is an anchor 3,183 characters deep inside its own multi-item
chunk at rank 3.

### `limit = 10` against `limit = 100` (descriptive extra)

The first ten of the `limit = 100` list share a mean 68.4% of their ids with the `limit = 10` list (median 70%, range
30–100%); no query has the same ordered list. `searchHybrid` takes `2 × limit` FTS and `4 × limit` semantic candidates
before fusion, so deeper pools change the fused order. Gold entries found: 62 of 85 in the `limit = 10` list, 66 in the
first ten of the `limit = 100` list, 73 anywhere in it. Of the 11 gold entries classed *beyond 10*, 6 sit at rank ≤ 10
of the `limit = 100` run (ranks 2, 3, 5, 6, 9, 10; the others 16, 17, 28, 33, 43). That part of the ranking failures
comes from the candidate pool depth at `limit = 10`, not from chunking.

## C. Does the BEAM mechanism appear here?

**Partially.** Multi-item chunks are the norm in the note kinds (64.1% of the 7,731 notes-and-entities chunks and 90.2%
of their characters; daily notes 75.0%, event logs 67.0%, lessons 70.8%, decisions 71.5%), and 61 of the 85 gold
entries sit in a multi-item chunk. But failures are not concentrated in multi-item gold: 36 of 61 multi-item gold
entries are delivered (59%) against 14 of 24 single-item ones (58%); ranking failures are 16 of 61 (26%) against 7 of
24 (29%); budget failures 9 of 61 (15%) against 3 of 24 (12.5%); queries with a multi-item gold score nDCG@10 0.4724
against 0.4423 without. The BEAM shape shows up where multi-item chunks are also long. Event-log gold (16 entries,
chunk median 3,508 characters, anchor 5.7% of the chunk, all multi-item) is delivered in 7 of 16, with 4 budget
failures and 4 absent from the deep list. Gold chunks of 2,001–4,000 characters (17, all multi-item) are delivered in
8 of 17 (47%), against 32 of 53 (60%) at 1,000 characters or less. Event logs take 16.6% of the first 4,000 characters
with 8.2% of the slots. The budget binds for every query (median 4 of 10 results fit whole), yet only 2 of the 7 budget
failures have the direct BEAM shape (Q64, Q91); the other 5 are gold ranked 6–10 behind chunks of median 491
characters. And 6 of the 11 entries ranked beyond 10 come back into the first ten with deeper candidate pools, which is
not about chunking. Counts this small carry no interval here; they describe, they do not estimate.

## Limits

- **Selection of the gold.** The v3 ruler's gold was drawn from a BM25-OR top-40 ∪ KNN top-40 pool. A chunk whose
  embedding is diluted so far that neither leg reaches it at depth 40 could not have become gold. This biases the audit
  *against* finding dilution-driven ranking failures; the 12 entries absent from the deep list are the ones that came
  closest (10 of 12 multi-item, chunk median 1,284).
- **The item rule counts structure, not topic.** Three bullets about one subject count as three items. "Multi-item" is
  an upper bound on "mixes unrelated items".
- **Strict scoring.** Only the ruler's gold counts; a different relevant chunk in the top 10 is a "failure" here.
- **Small n.** 57 queries, 85 gold entries; kinds with 1–7 entries are anecdotes. The ruler over-represents imports and
  event logs (38 of 85 entries) and has no personal-document or OCR gold, though those are 57.3% of the corpus.
- **Runtime.** Same JS and same native modules as production; Node differs (v22 here, v24 in production).
- **Deviations from the committed definitions.** Two descriptive sections were added after the first pass and are
  labelled so: who fills the budget and `limit = 10` against `limit = 100` (`analyze_extra.py`). The notes-and-entities
  subtotal in A is a grouping chosen after the census. The `provider_telemetry` delta was not anticipated in the
  definitions (which named `search_telemetry` and `reflect_cache`); it is the embedding-call ledger and is reported
  above.

## Files

`audits/2026-12-13-notes-chunking-diagnostic.json` (every number above, aggregates only) and
`audits/2026-12-13-notes-chunking-diagnostic/` (`kinds.py`, `item_rule.py`, `census.py`, `analyze.py`,
`analyze_extra.py`, `render_tables.py`, `build_map.py`, `table_counts.py`, `run-diag.sh`, `vocab.py`,
`privacy_grep.py`). Per-chunk and per-query working files (ids, ranks, offsets) are on the research host under
`/root/diag-notas/` and on the owner's Mac; they are not in this repository.
