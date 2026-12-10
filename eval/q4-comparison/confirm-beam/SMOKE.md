# BEAM confirmation: code of §10 and the pre-smoke gates (the smoke did not run)

Protocol: `PROTOCOL.md` v2.1, frozen 2026-12-10 12:06 BRT. This file reports the §10 code, the gates that run
before the smoke, and the local payload projection. **The operational smoke did not run.** Two findings stop
it before any ingest; each needs a decision by the owner (§2 says the build stops for review; §4/§6 say an
integrity violation stops the study). **No provider call was made, the ledger was never opened (US$ 0), and no
score was computed on real data.** Small results are in `results/` (ids and counts only, no BEAM text).

## 1. Stop findings (need the owner)

**S1. Parse gate: 5 questions have no `source_chat_ids` key** (`results/parse-summary.json`, `review`):
`500K:1:knowledge_update:0`, `1M:8:summarization:1`, `1M:16:summarization:0`, `1M:16:summarization:1`,
`1M:20:summarization:1`. An absent field is not a value of the §2 grammar, so the parser reads it as an unknown
shape: "the manifest build stops for review before any search". No reading gives these questions a gold set, so
they cannot be scored under any decision. None of them is in a smoke conversation. The manifests below exclude
them, and the build status is `blocked_for_review`.

**S2. nox-mem 3.11.6's privacy filter rewrites BEAM text before chunking, and the §4 origin map fails on it.**
The package's ingest runs `redact()` (`privacy/filter.ts`) before `chunkMarkdown()`, so a secret-shaped string
in a message is stored as a placeholder. §4 requires the origin map to be "validated character by character
against the persisted `chunk_text` (any mismatch is an integrity failure)", and §6 says an integrity violation
"stops the study at once". The census applies the package's own filter to every C file
(`redaction_kinds.mjs`, `results/redactions.json`). It finds 165 message files with redactions: 196 `env-secret`,
18 `jwt`, 11 `credit-card`, 8 `auth-header`, 5 `aws-access-key-id`, 3 `jwt+env-secret` and 1 `pem-private-key`
in the primary part, and 48 `env-secret`, 1 `slack-token` and 1 `auth-header` in the smoke. They sit in
**2 of the 6 smoke conversations** (100K:2, 1M:3) and **12 of the 83 primary conversations**. The ingest gate
still passes, because its expected content includes the redaction. The scorer's map does not: the test
`test_redaction_breaks_the_origin_map` reproduces the failure on the real package. The protocol does not say
how a redacted span is credited, for example as delivered text without origin, uncovered gold, or an excluded
question. That choice changes EC/ER, so it is an amendment for the owner. Disabling the filter would be a
package change outside the pinned 3.11.6, so the code leaves it alone.

## 2. Data and manifest (`results/data-manifest.json`)

`Mohammadta/BEAM` at revision `3205395e897e7318c7b094ef4e6047b9b82dbb03` (resolved through the HF API = pinned),
licence CC BY-SA 4.0. sha256: README `30b9ff56…`, 100K `c0519be2…`, 500K `af05921c…`, 1M `41b5acbb…`, full
hashes in the manifest, written before any row was parsed. `download.py --verify` re-hashes: ok.

## 3. Parse gate (`results/parse-summary.json`)

1,620 questions (90 conversations × 18; the 180 `abstention` questions are dropped by §2).

| status | 100K | 500K | 1M | total |
|---|---:|---:|---:|---:|
| eligible | 355 | 629 | 584 | 1,568 |
| `empty_gold` (list `[]`) | 5 | 0 | 1 | 6 |
| `ambiguous_gold_id` | 0 | 0 | 41 | 41 |
| `missing_gold_id` | 0 | 0 | 0 | 0 |
| `empty_gold_content` | 0 | 0 | 0 | 0 |
| review (S1) | 0 | 1 | 4 | 5 |

`ambiguous_gold_id` arises because four 1M conversations reuse message ids: 1M:5 has 150 duplicated ids,
1M:26 has 424, 1M:33 has 206 and 1M:34 has 940, each id at most twice. A gold id that resolves to two
messages excludes its question, as §2 says. `empty_gold` falls on preference_following (2) and
summarization (4).
Observed gold shapes: int lists (with nested lists in `event_ordering`), and dicts with the three key families.
No string literal or unknown key appeared. Canonical stream: 118,420 messages in 790 blocks. 45,484 terminal
markers equal the message's own `index` and were removed. 189 terminal markers that diverge were also removed
and are counted apart. `time_anchor` per block: 0 blocks without an anchor, 0 with more than one, 0 divergent.

## 4. Independence audit (`results/audit.json`, `audit.py`)

Inputs, by sha256 in the result:

- rc5 `queries-rc4-all.jsonl`: 2,482 questions, LoCoMo plus LongMemEval oracle.
- rc5 `locomo.jsonl`: every turn.
- `longmemeval_oracle.json`: every turn of every session, the pinned file rc5's LongMemEval corpus was built from.
- `longmemeval_s_cleaned.json`: 500 questions. Every haystack session counts as a conversation, and the turns of
  the answer sessions count as evidence.

Totals: 2,982 external questions and 20,145 external conversations with 216,257 turns, against 118,420 BEAM
messages and 1,620 BEAM questions. That is 317,544 distinct normalized texts. Candidate generation is exact:
prefix filtering on rarest grams, with a pigeonhole argument in the docstring. It is checked against brute force
in `test_audit.py`. The run took 6.9 min.

- **Question exclusions: 0.** No BEAM question matches an external question. No gold message matches external
  evidence.
- **BEAM × BEAM:** 24 near-match message pairs across conversations, and 291 texts that occur more than once among BEAM messages. No
  conversation pair reaches 20% of the shorter one, so there are **no families**: 90 singletons, and every
  conversation is its own representative.
- **External reuse: 1 conversation removed, 1M:22.** The other side is LongMemEval_S session
  `sharegpt_D5vldxd_21`, which has 3 turns. Its 13-word assistant turn is fully contained in one 5,589-character
  BEAM message, so 1 of 3 turns matches. 33% of the shorter conversation is over 20%, and the §2 rule removes
  the BEAM conversation whole. This is the literal rule. The match is a stock phrase, but the rule has no
  exception for that.
- 147 BEAM-message × external-turn near matches in total. None other reaches the conversation rule.

## 5. Manifests (`results/smoke-manifest.json`, `results/primary-manifest.json`, `results/cluster-sizes.json`)

The smoke draw follows §6 over the conversations the audit kept (100K 20, 500K 35, 1M 34), with
`default_rng(42)` reused in split order:

| split | smoke conversations |
|---|---|
| 100K | 2, 16 |
| 500K | 15, 16 |
| 1M | 25, 3 |

The smoke holds 107 eligible questions. The primary part holds **83 conversations (18 / 33 / 32)** and **1,443
eligible questions**, not the 84 (18/33/33) that §2 expects when nothing is removed, because 1M:22 is out.
Cluster sizes: 72 conversations with 18 questions, 4 with 17, 3 with 16, and one each with 12, 10, 7 and 2.
The low sizes are the four 1M conversations with duplicated ids. The draw and the cluster sizes depend only on
the conversations kept, so S1 does not move them. S2 could move them, depending on the amendment.

## 6. Gates run before the smoke

| gate | result |
|---|---|
| package pin | `npm pack nox-mem@3.11.6`: tarball sha1 `efa54660…` = pinned; sha512 `r2HJjSPd…3A==` = registry `integrity` |
| G0 (a) sanitizer fixture | pass (8 cases: own, divergent, absent index, whitespace, tabs, mid-text marker kept, counts) |
| G0 (b) driver invariance on the 6 smoke conversations | pass: message ids permuted, `question_type`, `time_anchor`, questions/answers/rubrics/gold, `index` with its marker. B and C ingest inputs stay byte-identical. The leak scan finds nothing in a clean store and finds an injected id in a path, a file and `store.json` |
| switch fixtures (`switch_fixtures.mjs`, pinned package, research host) | pass. k = 10 flips the planted pair (default: B 15th, A 16th; k10: A 11th, B 16th) and every contribution equals w/(k+r+1). `NOX_FUSION_KEY=id` splits the planted 50-character twin into two keys (default: one key, two merged ids). `NOX_RRF_W_FTS=0` gives every FTS contribution weight 0 and the lexical-only planted candidate fused 0, absent from the final list. Trace on = off for all four arms |
| parse gate | **stop for review (S1)** |
| independence audit | ran; 1 conversation removed, 0 questions, 0 families |
| ingest integrity, G5, G8, store identity, trace parity, disk floor, ledger on real stores | **not run** (blocked by S1 and S2). Every one is exercised end to end offline by `test_arm_integration.py` on the real package: 2 synthetic conversations, 4 stores including a >20-chunk file completed by `vectorize()`, origin maps validated, 80 searches valid, trace parity |

Tests: `python3 -m pytest eval/q4-comparison/confirm-beam -q` gives 53 passed and 3 skipped on the Mac. The
skipped tests need `BEAM_PKG`; with it, 56 pass on the Mac (Node 26) and on the research host (Node 22,
pinned tarball).

## 7. Projection (§7): money from local payload measurement; time and disk not measured

The payloads were measured with the package's own preparation (`measure_payload.mjs`: sanitizeUtf8, then
redact, then chunkMarkdown), without a provider or a database. The reservation basis is LME_S: ceil(chars/4)
tokens per call, US$ 0.15/M, ×1.2, rounded per chunk. That is an upper bound for the batched `vectorize()`
path. Reservations, not bills.

| part | arm store | files | chunks | files > 20 chunks (chunks over the cap) | characters embedded | reservation |
|---|---|---:|---:|---:|---:|---:|
| smoke | B | 48 | 20,767 | 48 (19,807) | 16.54 M | US$ 0.746 |
| smoke | C | 7,264 | 27,756 | 5 (11) | 16.53 M | US$ 0.746 |
| smoke | query (107) | | | | 11.5 k | US$ 0.0005 |
| **smoke total** | | | | | | **US$ 1.49** (< US$ 2) |
| remaining | B | 732 | 310,677 | 732 (296,037) | 228.9 M | US$ 10.32 |
| remaining | C | 108,954 | 417,308 | 40 (434) | 228.8 M | US$ 10.33 |
| remaining | query (1,443) | | | | 159.5 k | US$ 0.007 |
| **remaining total** | | | | | | **US$ 20.66** |
| **both parts** | | | | | | **US$ 22.15** (cap US$ 35) |

The protocol estimated ~227 M characters and ~US$ 10.2 per ingest; the measured 228.9 M is close. Every B file
has more than 20 chunks, so most B vectors come from the `vectorize()` completion path (batchEmbedContents), not
from the inline path. Retries add reservations on top of this.

**Time** (calls, retries, ingest and search time) needs the smoke ingest and was not measured.

**Disk**, as a lower bound from the vec0 allocation only (1,024 vectors × 3,072 float32 = 12,582,912 bytes per
allocation block): smoke 0.68 GB (B 0.29 + C 0.39); remaining part 9.97 GB (B 4.32 + C 5.65). Chunk text and
FTS come on top. The stores cost 0.86 GB as files. Two preserved copies and the disposable search copies
multiply this. The host had 121 GB free, against a floor of 20 GB.

## 8. Power grid (§5), cluster sizes of the primary manifest (N = 1,443, 83 conversations)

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

This is planning information, not a stopping rule, and no score from this study enters it. If the amendment
for S2 removes questions or conversations, the grid has to be recomputed.

## 9. Code (§10)

| file | role |
|---|---|
| `download.py` | pinned revision, file hashes, `--verify` |
| `beam_core.py` | normalization, sanitizer, recursive gold grammar, canonical stream, B/C layouts, opaque keys |
| `parse_gold.py` | parse gate (stop vs exclude, named reasons) |
| `audit.py` | independence audit (rules a–d, conversation rule, families, external consequences) |
| `manifest.py` | removals, smoke draw, exclusions, cluster sizes |
| `stores.py`, `prepare.py` | store inputs, scorer tables outside the stores, query files |
| `beam_arm.mjs` | ingest (ledger, `vectorize()` completion, integrity), one query embedding per question, search with replay (body equality, no network path), G8, identity |
| `switch_fixtures.mjs` | k = 10, fusion key, W_FTS = 0 / C-dense planted case, trace parity |
| `scorer.py` | renderer, origin map (alignment validated against `chunk_text`), EC/ER/Hit/nDCG, strata, ER ceiling |
| `analyze.py` | stratified cluster bootstrap, wild cluster bootstrap, question bootstrap, decision rule, power grid |
| `gates.py`, `pre_smoke_gates.py` | G0 (a)/(b) and leak scan, smoke draw, attempt policy (3 / 120 s / 10 s, 60 s), disk floor |
| `run_smoke.py` | smoke orchestrator (no score) |
| `measure_payload.mjs`, `project.py`, `redaction_kinds.mjs` | §7 payloads and projection, §5 grid, redaction census |

## 10. Readings taken where the protocol is silent

- Absent `source_chat_ids` = unknown shape (stop), not `empty_gold`. The list `[]` = `empty_gold`.
- "Shorter" text in rule (b) is the one with fewer distinct 8-grams. "Shorter" conversation is the one with
  fewer messages; on a tie, the larger of the two shares counts.
- External evidence:
  - LoCoMo: every rc5 corpus turn, with the speaker prefix removed.
  - LongMemEval oracle: every turn of every session.
  - LongMemEval_S: the turns of the answer sessions.
- External conversations are the LoCoMo conversations and every oracle and LongMemEval_S session.
- Matches of a BEAM question against external evidence, and of a gold message against an external question,
  have no stated consequence. They are counted, and the count was 0.
- File layout: B joins a block's `<role>: <eligible content>` lines with `\n`; C has one line per file; both end
  with `\n`. Eligible content is not collapsed to one line.
- The query text sent for embedding is `question.trim()`, the same string `searchHybrid` embeds.
- ER ceiling: eligible-content lengths only (no prefix, no separator), shortest first.
- Code-point budget = Python string positions.
- In the origin map, whitespace that the chunker inserts or drops has no origin. Every non-whitespace character
  must align.
- §10 says the code is "on `main`" before the smoke. This PR is not merged. Since the smoke did not run, the
  point is moot here, but the smoke must run from `main` after merge.
