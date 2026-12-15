# BEAM confirmation: code of §10, Amendment 1 and the operational smoke

Protocol: `PROTOCOL.md` v2.1, frozen 2026-12-10 12:06 BRT, with §12 Amendment 1 (approved 14:28 BRT). The owner
approved continuing to the smoke at 16:05 BRT ("segue"). This file reports the code, the implementation of
Amendment 1, every gate, the smoke measurements, the projection for the remaining population (§7) and the power
grid (§5). **No outcome score (EC, ER, Hit, nDCG) was computed on real data. The full ingest was not started; it
waits for the owner.** Small results are in `results/` (ids and counts only, no BEAM text, no host name).

**Outcome: every smoke gate passes** (final run, code at `296c2139`): preflight (package pin, disk floor, G0 (a)),
redaction gate, ingest integrity of the 12 stores, origin map of the 12 stores, query embeddings, 1,070 searches
(all `valid` at the first attempt, G8 legs `ran/ran`, store identity, trace parity, G5 chain). **Smoke ledger: US$
1.5051** (reservations, not a bill), every attempt included. The smoke needed three runs: two harness bugs, found
by the smoke, stopped the first two; §7 below lists them. **Projection for the remaining population: ~US$ 20.6
and ~11.6 h of ingest at 4 workers** (the package's inline path makes one embedding call per chunk, in series
inside a store), ~1.4 h of searches, ~12.6 GB of stores.

## 1. Amendment 1, as implemented

| rule | code | test |
|---|---|---|
| A question without the `source_chat_ids` key is excluded as `missing_gold_field`; any other unknown shape still stops the build | `parse_gold.parse_conversation` (checked before the grammar) | `test_core.test_parse_conversation_reasons`: an absent key is excluded, a `None` value still goes to review |
| Eligible content = the pinned package's `redact()` on the sanitized, line-normalized `content` | `redact_batch.mjs` loads `dist/privacy/filter.js` of the installed nox-mem 3.11.6 (the function `ingest.js` calls); `beam_core.canonical_stream(chat, redactor)` keeps `raw` (what the files carry) and the redacted `content` | `test_redaction.py` (stand-in), `test_arm_integration.py` (real package) |
| Denominator, origin-map coordinates, strata and empty test use it | store files keep the unredacted lines (the package redacts at ingest); each file also has its `eligible_text` (the same layout over the redacted contents), the layout indexes it, and the scorer table holds the redacted contents; `run_smoke.check_map` builds the origin map on the eligible text; `parse_gold` runs the empty test on it | fixture 3 below; `test_redaction.test_empty_gold_content_uses_the_redacted_content` |
| Redaction gate before any search: per C file `redact("<role>: " + content) == "<role>: " + redact(content)`; per B file `redact(file) ==` the layout rebuilt from the per-message redacted contents; any mismatch stops | `redaction.gate`, run by `prepare.py` on every written store (exit 6 on a mismatch) and again by `run_smoke.py` before any ingest, from the files on disk. Two extra checks in the same gate: the C check on the whole file (trailing newline included), and the package's `sanitizeUtf8` (applied before `redact()`) must leave every file unchanged | stand-in: a span that depends on the role prefix, a span across a message boundary, a `sanitizeUtf8` change all stop |
| Counts of redacted messages and markers per split and arm | `prepare.redaction_report` → `results/redaction-gate.json` | |
| Fixtures | (1) a secret inside one message; (2) a secret at the start of a content line; (3) a gold message with a redacted span delivered whole | real package: `test_amendment1_secret_inside_one_message` (redacted, gate passes, origin map validates against the persisted `chunk_text`); `test_amendment1_secret_at_the_start_of_a_content_line` (on a later line the gate passes and the map validates; on the first content line the role prefix hides it from the line-start `env-secret` pattern in both files, and the gate stops); `test_amendment1_redacted_gold_delivered_whole` (EC@4k = ER@4k = 1 from the persisted chunks) |

Tests: `python3 -m pytest eval/q4-comparison/confirm-beam -q` gives 61 passed, 6 skipped on the Mac without the package;
with `BEAM_PKG` set to an installed nox-mem 3.11.6 (registry `integrity` checked), 67 passed on the Mac (Node 26)
and on the research host (Node 22, pinned tarball).

## 2. Data and manifest (`results/data-manifest.json`)

`Mohammadta/BEAM` at revision `3205395e897e7318c7b094ef4e6047b9b82dbb03`, licence CC BY-SA 4.0. sha256: README
`30b9ff56…`, 100K `c0519be2…`, 500K `af05921c…`, 1M `41b5acbb…` (full hashes in the manifest, written before any row
was parsed).

## 3. Parse gate (`results/parse-summary.json`), with Amendment 1

1,620 questions (90 conversations × 18; the 180 `abstention` questions are dropped by §2). Decision: **pass**
(0 in review).

| status | 100K | 500K | 1M | total |
|---|---:|---:|---:|---:|
| eligible | 355 | 629 | 584 | 1,568 |
| `missing_gold_field` | 0 | 1 | 4 | 5 |
| `empty_gold` (list `[]`) | 5 | 0 | 1 | 6 |
| `ambiguous_gold_id` | 0 | 0 | 41 | 41 |
| `missing_gold_id` | 0 | 0 | 0 | 0 |
| `empty_gold_content` (on redacted content) | 0 | 0 | 0 | 0 |

By type: `missing_gold_field` = summarization 4, knowledge_update 1 (`500K:1:knowledge_update:0`,
`1M:8:summarization:1`, `1M:16:summarization:0`, `1M:16:summarization:1`, `1M:20:summarization:1`); `empty_gold` =
summarization 4, preference_following 2; `ambiguous_gold_id` (four 1M conversations reuse message ids: 1M:5, 1M:26,
1M:33, 1M:34) = summarization 8, event_ordering 8, multi_session_reasoning 7, information_extraction 6,
contradiction_resolution 3, preference_following 3, temporal_reasoning 3, instruction_following 2, knowledge_update 1.
Canonical stream: 118,420 messages in 790 blocks; 45,484 terminal markers equal to the message's own `index`
removed, 189 divergent ones removed and counted apart; `time_anchor`: 0 blocks absent, 0 multiple, 0 divergent.
Redaction over all 90 conversations: 165 messages, 292 markers.

## 4. Independence audit (`results/audit.json`), unchanged

0 question exclusions; 0 families (90 singletons); **1 conversation removed, 1M:22** (its 13-word assistant turn
matches 1 of the 3 turns of LongMemEval_S session `sharegpt_D5vldxd_21`, 33% > 20%; the literal rule). The audit
reads the unredacted text; Amendment 1 does not touch it.

## 5. Manifests (`results/smoke-manifest.json`, `results/primary-manifest.json`, `results/cluster-sizes.json`)

Rebuilt after Amendment 1 and committed (7cefa498) before any ingest. The only change from the earlier build is the
5 questions now `missing_gold_field` instead of review; build status `ready`. Smoke draw (§6, `default_rng(42)`
reused in split order, over the conversations the audit kept): **100K 2, 16; 500K 15, 16; 1M 25, 3**, 107 eligible
questions. Primary: **83 conversations (18 / 33 / 32), 1,443 eligible questions**; cluster sizes 72 × 18, 4 × 17,
3 × 16, and one each of 12, 10, 7 and 2.

## 6. Redaction gate (`results/redaction-gate.json`)

**Pass on all 89 kept conversations** (6 smoke, 83 primary): every C line, every C file, every B file equal to its
rebuilt eligible text; `sanitizeUtf8` changes no file. Counts (markers = replacements; the per-message sum equals the
C sum and the B sum in every split):

| part | split | conversations with redaction | redacted messages | markers | C files redacted | B files redacted |
|---|---|---:|---:|---:|---:|---:|
| smoke | 100K | 1 of 2 | 3 | 3 | 3 of 522 | 3 of 8 |
| smoke | 500K | 0 of 2 | 0 | 0 | 0 of 2,178 | 0 of 20 |
| smoke | 1M | 1 of 2 | 22 | 47 | 22 of 4,564 | 7 of 20 |
| primary | 100K | 1 of 18 | 2 | 2 | 2 of 5,210 | 1 of 82 |
| primary | 500K | 5 of 33 | 58 | 138 | 58 of 35,880 | 18 of 330 |
| primary | 1M | 6 of 32 | 80 | 102 | 80 of 67,864 | 25 of 320 |

Kinds (C files in which each fired): smoke `env-secret` 23, `slack-token` 1, `auth-header` 1; primary `env-secret`
108, `jwt` 11, `credit-card` 10, `auth-header` 7, `aws-access-key-id` 4, `pem-private-key` 1.

## 7. The smoke runs (`results/smoke-report.json`)

Root prepared by `prepare.py --part smoke` from the committed manifest; one reserving ledger, cap US$ 35 (§6), the
Gemini key only in the process environment of the ingest and query-embedding processes; stores ingested in
parallel, one process each, 4 workers (as the LME_S U1 ingest); searches with 6 workers.

| run | code | outcome | ledger after |
|---|---|---|---:|
| 0 | `7cefa498` (stores in series) | stopped by the agent after 107 reservations of the first store: one store at a time would have taken ~3 h. Root discarded and re-prepared from the same manifest and seed (ingest inputs byte-identical) | US$ 0.0140 |
| 1 | `efbd9723` | **stopped at the ingest gate** on the largest store (1M:25, C, 12,871 chunks): the driver's `identity()` passed whole tables to `JSON.stringify`; `Buffer.toJSON` runs before the replacer, so vec0 blobs became number arrays and the string overflowed V8's limit. It happened **after** the package's ingest finished, before the snapshot. The other 11 stores passed | US$ 1.5041 |
| 2 | `03530ce9` | identity format 2 (streamed, each blob hashed before serialization). The 11 stores were reused: their identity was recomputed from `snapshot.db` (sha256 checked against the ingest report) through a disposable copy, as a search opens it. The failed store was finished by `ingest --resume` on its `nox.db`: every G3 check ran again (12,871 chunks equal to the package's preparation, one finite 3,072-d vector each), no provider call. **Stopped at the search gate**: `--out` was relative and the arm refuses a `NOX_SEARCH_TRACE` that is not the absolute trace path (integrity exit) on all 535 trace-on searches; the 535 trace-off searches were `valid` | US$ 1.5046 |
| 3 | `296c2139` | paths resolved to absolute. **All gates pass** | **US$ 1.5051** |

The query embeddings ran in runs 2 and 3 (107 each); run 3 replayed its own vectors. Every disposable search copy
is now removed when its attempt ends (the earlier code kept them, which would have needed ~75 GB for the smoke).

| gate (run 3) | result |
|---|---|
| package pin | version 3.11.6, tarball sha1 `efa54660…` and registry `integrity` `sha512-r2HJjSPd…3A==` equal to the pin; installed files equal to the tarball |
| disk floor 20 GB | pass (126 GB free) |
| G0 (a) | pass |
| redaction (§12) | pass on the 6 conversations, recomputed from the files on disk |
| ingest integrity | 12 / 12 stores: persisted chunk texts equal the package's own preparation file by file; exactly one finite 3,072-d vector per chunk; no stray file; every task `RETRIEVAL_DOCUMENT`. Inline cap: B 48 / 48 files over 20 chunks, 19,807 chunks completed by `vectorize()` (batch path); C 5 files over 20 chunks |
| origin map | 12 / 12 stores, built on the eligible text and validated character by character against `chunk_text`; 0 uncovered non-whitespace eligible characters; C files in bijection with the messages |
| query embeddings | 107, `models/gemini-embedding-001` at `/v1beta/models/gemini-embedding-001:embedContent`, 3,072-d, sha256 per vector |
| searches | 1,070 = 107 questions × 5 arms × (trace on, trace off): 1,070 `valid` at the first attempt, 0 technical failures, 0 integrity; G8 legs `ran/ran` in all; store identity equal at open and unchanged after each search; trace on = off for every pair; every returned unit resolves to a mapped chunk (G5) |
| outcome scores | none computed (the report has no EC, ER, Hit or nDCG) |

### Measurements

| | B (one file per block) | C (one file per message) | queries |
|---|---:|---:|---:|
| stores / files | 6 / 48 | 6 / 7,264 | 107 questions |
| chunks | 20,767 | 27,756 | |
| chunks per file | all 48 files > 20 | 3,826 files with 1; 5 files > 20; histogram in the report | |
| embedding calls | 1,359 (960 inline + batches) | 27,746 | 107 per run |
| retries / 429 / 5xx / errors | 0 / 0 / 0 / 0 | 0 / 0 / 0 / 0 (\*) | 0 |
| characters sent (text) | 16,537,552 | 16,530,831 | 11,473 |
| reserved | US$ 0.7443 | US$ 0.7458 | US$ 0.0005 per run |
| ingest process time | 1,535 s (13.5 chunks/s) | 9,619 s (2.9 chunks/s) | |
| stores on disk | 0.34 GB | 0.45 GB | |

(\*) HTTP statuses of the store finished by `--resume` (12,861 calls) were lost with its process; its calls,
characters and reservations come from the ledger, and its call count equals the expected one (12,860 inline + 1
batch), so no call was retried.

Ingest wall time (run 1): **4,206 s with 4 workers**, set by the 1M:25 C store alone (~70 min for 12,871 calls, ~300
ms median per call). Search: 378 s wall with 6 workers, 119 ms median search (p95 278 ms), ~2.1 s per process
including the copy and the identity hashing. Search outputs (traces, results, vectors): 44 MB. Ledger total
US$ 1.5051 = run 0 US$ 0.0140 + ingest US$ 1.4901 + query embeddings 2 × US$ 0.0005.

## 8. Projection for the remaining population (§7; `results/projection.json`)

The ingest inputs of every store were checked byte-identical (sha256) to the ones whose payload was measured
locally before the smoke (`measure_payload.mjs`). Money is that local projection scaled by the smoke's ratio of
actual to projected reservations per arm (B 0.998, C 1.000); time and disk are scaled per chunk and per search
from the smoke.

| | B | C | queries | total |
|---|---:|---:|---:|---:|
| stores / chunks | 83 / 310,677 | 83 / 417,308 | 1,443 | |
| calls | ~20,300 | ~417,200 | 1,443 | ~439,000 |
| characters | ~247 M | ~249 M | ~0.16 M | ~496 M |
| money (reservation) | US$ 10.31 | US$ 10.33 | US$ 0.007 | **US$ 20.64** (upper bound 20.66) |
| ingest process time | 6.4 h | 40.2 h | | 46.5 h |
| ingest wall at 4 workers | | | | **~11.6 h** (largest store ~1.2 h) |
| searches | | | 14,430 (5 arms × trace on/off) | **~1.4 h** at 6 workers |
| stores on disk | 5.1 GB | 6.7 GB | | 11.8 GB (+0.8 GB smoke) |

With the smoke, the study reaches **~US$ 22.2 of the US$ 35 cap**, before retries. Disk: ~12.6 GB of stores
live, **~37.7 GB with two preserved copies**, disposable search copies ~1 GB at peak, search outputs ~0.6 GB; 126
GB free against the 20 GB floor. The wall time is the owner's main lever: the C ingest is bound by one call per
chunk in series inside a store; 4 concurrent processes ran at ~10–11 calls/s with no 429, and higher concurrency
was not tested (the provider's limit there is unknown).

## 9. Power grid (§5), primary manifest (N = 1,443 questions, 83 conversations; `results/power-grid.json`)

Unchanged by Amendment 1 (the excluded questions were never eligible) and by the smoke (no score enters it).

| σ | ρ | SE | MDE₀ | P(L > 0.03) at δ = 0.03 | δ = 0.05 | δ = 0.08 |
|---:|---:|---:|---:|---:|---:|---:|
| 0.10 | 0.0 | 0.0026 | 0.0074 | 0.025 | 1.000 | 1.000 |
| 0.10 | 0.1 | 0.0043 | 0.0121 | 0.025 | 0.996 | 1.000 |
| 0.10 | 0.3 | 0.0065 | 0.0181 | 0.025 | 0.873 | 1.000 |
| 0.10 | 0.5 | 0.0081 | 0.0226 | 0.025 | 0.700 | 1.000 |
| 0.20 | 0.0 | 0.0053 | 0.0148 | 0.025 | 0.967 | 1.000 |
| 0.20 | 0.1 | 0.0086 | 0.0241 | 0.025 | 0.642 | 1.000 |
| 0.20 | 0.3 | 0.0129 | 0.0362 | 0.025 | 0.341 | 0.972 |
| 0.20 | 0.5 | 0.0161 | 0.0451 | 0.025 | 0.236 | 0.874 |
| 0.30 | 0.0 | 0.0079 | 0.0221 | 0.025 | 0.716 | 1.000 |
| 0.30 | 0.1 | 0.0129 | 0.0362 | 0.025 | 0.341 | 0.972 |
| 0.30 | 0.3 | 0.0194 | 0.0543 | 0.025 | 0.177 | 0.733 |
| 0.30 | 0.5 | 0.0242 | 0.0677 | 0.025 | 0.129 | 0.544 |

Planning information, not a stopping rule. At δ = 0.03 the power is 2.5% by construction (§5).

## 10. Code (§10)

| file | role |
|---|---|
| `download.py` | pinned revision, file hashes, `--verify` |
| `beam_core.py` | normalization, sanitizer, recursive gold grammar, canonical stream (raw and redacted content), B/C layouts (ingested text, eligible text) |
| `parse_gold.py` | parse gate (stop vs exclude, named reasons including `missing_gold_field`; empty test on redacted content) |
| `redaction.py`, `redact_batch.mjs` | the package's `redact()` and `sanitizeUtf8`, the Amendment 1 gate and counts |
| `audit.py` | independence audit |
| `manifest.py` | removals, smoke draw, exclusions, cluster sizes |
| `stores.py`, `prepare.py` | store inputs, scorer tables (outside the stores), query files, redaction gate per conversation |
| `beam_arm.mjs` | ingest (ledger, `vectorize()` completion, integrity, `--resume`), `reidentify`, one query embedding per question, search with replay, G8, identity (format 2) |
| `switch_fixtures.mjs` | k = 10, fusion key, W_FTS = 0 / C-dense planted case, trace parity |
| `scorer.py` | renderer, origin map, EC/ER/Hit/nDCG, strata, ER ceiling |
| `analyze.py` | stratified cluster bootstrap, wild cluster bootstrap, question bootstrap, decision rule, power grid |
| `gates.py`, `pre_smoke_gates.py` | G0 (a)/(b) and leak scan, smoke draw, attempt policy, disk floor |
| `run_smoke.py` | smoke orchestrator (no score; parallel ingest; `--resume`) |
| `measure_payload.mjs`, `project.py` | §7 payloads and projection (scaled from the smoke), §5 grid |
| `run_full.py` | full-run orchestrator (added after the smoke, before the full run): primary manifest check, every §6 gate (G0 (b) on every conversation, switch fixtures, redaction gate), one ledger with cap US$ 35 that starts from the smoke's US$ 1.5051 (carry line), query embeddings, parallel ingest with origin map and G5 per store, five arms with trace parity, attempt policy, journals and `--resume`, `not_executed` counts; no score |
| `score_full.py` | scoring entry point: refuses unless every primary pair is executed; §4 scorer on the trace-on results; §5 primary interval and decision, wild and question bootstraps, complete pairs, exploratory arms unadjusted, strata, gold lengths, ER ceiling |

## 11. Readings taken where the protocol is silent, and deviations

- **§10 says the code is on `main` before the smoke. It is not:** the smoke ran from commits of this PR's branch
  (`6f989773` → `296c2139`), each pushed before the run that used it; the smoke manifest was committed (`7cefa498`)
  before any ingest. The full run should start from `main` after the merge.
- Stores are ingested in parallel (4 processes, as LME_S U1); files inside a store stay in order in one process.
- The smoke took three runs and one aborted start (§7). The ledger counts all of them. A store whose package
  ingest finished before a driver crash was completed by `ingest --resume` (every check rerun, no provider call)
  instead of being ingested again; the identity of the other stores was recomputed from their snapshots after the
  identity format changed.
- The smoke questions were embedded in runs 2 and 3; within run 3 each question has one vector replayed to the five
  arms. The full run embeds each question once.
- Every search runs with trace on and with trace off (the parity gate), so 10 processes per question.
- Redaction gate: the C rule is checked literally on `"<role>: " + content` and, in addition, on the whole file
  with its trailing newline; `sanitizeUtf8` (applied by the package before `redact()`) must change no file. A
  mismatch of either extra check also stops.
- Absent `source_chat_ids` key → `missing_gold_field`; a key present with a value outside the grammar (e.g.
  `None`) still stops for review. `missing_gold_field` is tested before the other reasons.
- "Shorter" text in rule (b) is the one with fewer distinct 8-grams; "shorter" conversation is the one with fewer
  messages (tie: the larger share). External evidence: LoCoMo turns without the speaker prefix; every turn of every
  LongMemEval oracle session; the answer-session turns of LongMemEval_S. A BEAM question matching external evidence,
  or a gold message matching an external question, has no stated consequence: counted, 0.
- File layout: B joins a block's `<role>: <content>` lines with `\n`; C has one line per file; both end with `\n`.
  The query text sent for embedding is `question.trim()`. Code-point budget = Python string positions. In the
  origin map, whitespace that the chunker inserts or drops has no origin; every non-whitespace character aligns.
- Projection: money scaled by the smoke's actual/projected reservation ratio per arm; time per chunk and per search
  as measured; disposable-copy peak = workers × twice the mean store size.

