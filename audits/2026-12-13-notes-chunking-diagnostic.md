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
