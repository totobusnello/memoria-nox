# Protocol: a transfer test of one nox-mem configuration (C-k10) against its defaults on BEAM conversations

Status: **v2.1, approved by the owner on 2026-12-10 at 12:06 BRT ("pode seguir") and frozen on `main` before any
BEAM data is downloaded beyond the schema sample, ingested or scored. Nothing run.** Any later change is a dated
amendment in §12. Owner's decisions: prepare the confirmation of §10 of
`../leg-ablation/PROTOCOL.md` ("2. ok", 2026-12-09 23:05 BRT); C = C-k10, budget 4,000 characters, practical
importance 0.03, cap US$ 35 ("aceito as 4 recomendações", 2026-12-09 23:28 BRT); after the first review round,
primary outcome EC@4k (proportional coverage) and three exploratory query-only arms ("seguir sua recomendação",
2026-12-10 06:57 BRT). v0 was challenged by Codex and Kimi (both "approve after changes"; opinions and receipts
outside the repository, `~/Backups/prereg-confirm-beam-2026-12-09/voices-v0/`); §11 lists what changed.

## 0. Why

The diagnostic study on the 500 LongMemEval_S questions (`../leg-ablation/STAGE-D.md`; exploratory, post-selection;
run on nox-mem 3.11.5, whose defaults reproduced 3.11.3 500/500) measured, in session-view nDCG@10 at maximum
depth: the dense list as it enters the hybrid fusion, scored alone, +0.0365 over the hybrid default (A0); the same
list passed through A0's fusion and dedupe, −0.0358; RRF with k = 10 recomputed offline on A0's lists, +0.0318;
one file per turn, scored by exact dense scan over its chunks, +0.0151 over the same scan on session chunks, and +0.0022
[−0.0034; +0.0080] against Mem0 2.0.10's dense leg on raw turns (no difference shown); the hybrid on turns, +0.0220
on the 372 complete pairs and −0.2198 on all 500 (128 searches lost their dense leg to the vec0 k limit, fixed in
3.11.6). The traces also showed a fusion key that merges distinct chunks of one file. None of these measured the
configuration tested here, and the questions were used to choose and to diagnose.

## 1. Question and what it can support

**Q1 (primary).** On BEAM conversations (100K, 500K and 1M splits), one store per conversation, `limit = 10`, does
the bundle **C-k10** (one file per message, `NOX_RRF_K=10`, `NOX_FUSION_KEY=id`) deliver more of the annotated
evidence inside a 4,000-character context than nox-mem 3.11.6 defaults with one file per block (**B**)?

A shown difference supports only that C-k10 beats B on this population (LLM-generated English conversations about
coding, math and writing) at this operating point. It does not reproduce or validate the diagnostic effect sizes;
it does not show which component (unit, RRF k, fusion key) causes a difference, that C-k10 was the best candidate,
that any gap with Mem0 closes (Mem0 is not an arm), or anything about answer quality, PT-BR or production corpora.
The exploratory arms of §3 describe, without a decision rule, what the components and the discarded alternative
(C-dense) do on the same stores.

## 2. Data, independence and blind input

- **Source.** `Mohammadta/BEAM`, CC BY-SA 4.0 (Tavakoli et al., arXiv 2510.27246), splits 100K (20 conversations),
  500K (35), 1M (35); the 10M split is excluded (separate repository, ~420 M characters, multi-plan structure). The
  dataset revision (commit sha) and the sha256 of every downloaded file are recorded before any row is parsed.
- **Independence audit (before the smoke).** Text normalization: Unicode NFKC, lower-case, whitespace collapsed,
  words split on `\W+`. Two texts *match* if (a) their sha256 after normalization are equal, (b) the shorter one's
  word 8-gram set is ≥ 80% contained in the longer one's (containment, which catches prefixes and excerpts), (c) the
  Jaccard of the two 8-gram sets is ≥ 0.5, or (d) for texts under eight words, exact normalized equality. Checked: every BEAM question and gold-message text against
  every question and evidence text of rc5 (LoCoMo, LongMemEval oracle) and LongMemEval_S; and BEAM conversations
  against each other, within and across splits (a conversation pair matches if ≥ 20% of the shorter one's
  messages match). Consequences (recorded with reason and count before the smoke draw): a BEAM question matching an external
  question, or whose gold message matches external evidence, is excluded; a BEAM conversation meeting the
  conversation-reuse criterion against an external conversation is excluded whole; BEAM conversations linked by matches form families (connected
  components), and **only one representative per family is kept**, the lowest (split order 100K, 500K, 1M; then
  conversation id), before the smoke draw; removals are reported. Cluster counts are computed from the final
  manifest (84 conversations, 18/33/33, hold only if nothing is removed).
- **Questions.** The 20 probing questions per conversation minus the 2 `abstention` questions. Gold = the set of
  distinct integer message ids in `source_chat_ids`, parsed by a frozen recursive grammar: an int (not a bool); a
  list of grammar values; a string holding a Python/JSON list literal of grammar values; a dict whose keys are in
  {`first_statement`, `second_statement`, `first_event`, `second_event`, `original_info`, `updated_info`} and whose
  values are grammar values. Duplicates collapse; id 0 is valid; every id must exist, uniquely, in the full
  conversation. **Unknown shape or key → the manifest build stops for review before any search; valid shape with an
  id outside the conversation → the question is excluded with its reason.** After expansion and deduplication, and
before any search: `|G| = 0` → excluded as `empty_gold`; an id with no message → `missing_gold_id`; an id resolving
to more than one message → `ambiguous_gold_id`; a gold message with empty eligible content → `empty_gold_content`. Fixtures: the duplicated `66`, the
  repeated `118`, id `0`, each dict family. Excluded questions are counted per split and type. Stratification uses the outer question type.
- **Canonical message stream (both arms).** One stream per conversation: block index, order, `role`, `content`.
  `content` is sanitized by one rule only: a terminal generator marker matching the regular expression
  `\s*->->\s*(\d+),(\d+)\s*$` is removed when the two numbers equal the message's own structured `index`; a terminal
  marker that does not match its own `index` is also removed and counted separately; removals of each kind are
  counted. `time_anchor` is **not ingested in either arm** (in the sample it is present on some generator main
  questions and absent on others, so it can carry generation structure); anchors absent, multiple per block and
  divergent within a block are counted. Dates narrated in the text stay. Never ingested: message `id`,
  `index`, `question_type`; `conversation_plan`, `narratives`, `user_questions`, `user_profile`,
  `conversation_seed`, `probing_questions`. File names and store keys are opaque seeded keys.
- **Gate G0 (structural), two fixtures.** (a) Sanitizer: matching, divergent and absent markers, the whitespace
  removed, and the counts. (b) Drivers: holding the sanitized stream fixed (or changing `index` and its marker
  together so the stream is unchanged), permuting message ids and changing `question_type`, `time_anchor`,
  `source_chat_ids`, questions, answers and rubrics leaves both arms' **ingest** inputs byte-identical (the search
  legitimately receives the question text). Paths, metadata,
  payloads and command arguments are rebuilt only from the allowed fields; the search receives only the question
  text and the opaque store; an id injected into a path, file name, metadata or payload is detected. Arm inputs and the scorer table carry their own sha256; only the
  scorer table holds the message-id → (file, offset) map and the gold.

## 3. Arms

All on **nox-mem 3.11.6** from npm, pinned by the registry `integrity` (sha512) and tarball sha1
`efa54660e7c4fa1c4ac91e6177f87d8e9ae46867`; per-arm allow-list of `NOX_*`; one store per conversation; the package's
own ingest and search; `limit = 10`; one process per search on a disposable copy of the closed store; trace on.
**One query vector per question:** the query is embedded once (`RETRIEVAL_QUERY`, the package's own request body,
recorded with model, endpoint and dimension) and the same vector is replayed to all five arms through an offline
interceptor that checks the request body equals the recorded one; any other provider call during search is a
technical failure. Arms therefore differ only by store and search configuration, not by provider drift.

| Arm | Store | Search | Role |
|---|---|---|---|
| **B** | B: one file per block, `<role>: <content>` lines in order | defaults | primary |
| **C-k10** | C: one file per message, `<role>: <content>` | `NOX_RRF_K=10`, `NOX_FUSION_KEY=id` | primary |
| C-dense | C | `NOX_RRF_W_FTS=0`, `NOX_FUSION_KEY=id` | exploratory |
| C-default | C | defaults | exploratory (unit alone) |
| B-k10id | B | `NOX_RRF_K=10`, `NOX_FUSION_KEY=id` | exploratory (search alone) |

The exploratory arms cost query embeddings only. **Version note:** 3.11.6 differs from 3.11.5 by the vec0 k clamp
(inactive at `limit = 10`) and the opt-in fusion key (off in B and C-default). Two distinct records support this:
the stage D H0 gate (3.11.5 defaults = 3.11.3, 500/500, `../leg-ablation/stageD-results/gates-h0.json`) and the
package's own frozen-output parity test (3.11.4 output, `nox-mem/src/__tests__/research-switches-parity.test.ts`),
which passes on 3.11.6 in its CI run for nox-mem#82.

## 4. Outcomes

**Renderer (frozen).** The context delivered by a search is the `chunk_text` field of each returned result, in
the returned order, with line endings normalized to `\n`, joined by `"\n\n"`, counted in Unicode code points and
cut at the budget; the separator and any file header or role prefix inside a chunk count against the budget and
have no origin. A code-point cut never splits a UTF-8 character.

**Eligible content.** Each message's eligible content is its sanitized `content` with CRLF and CR normalized to
`\n`, the same string in both arms. It is the denominator of the message's coverage and the coordinate system of
the origin map, the strata and the empty test. The written line is `<role>: <eligible content>`; the role prefix
is delivered text and consumes budget, but has no origin and is never part of the denominator. Fixtures: delivering
`user: X` whole gives EC = ER = 1 for gold message X; a gold message whose eligible content is empty excludes its
question.

**Origin map.** Built by the scorer, never by the arms: for every persisted chunk, the half-open code-point
intervals mapping a position in `chunk_text` to (message, position in its eligible content), derived from the
driver's file layout and the package's chunking and validated character by character against the persisted
`chunk_text` (any mismatch is an integrity failure). The delivered context maps position → chunk → message through
it. Credit goes only through this map, never by searching gold text in the context; overlapping deliveries consume
budget each time and cover each character once. The arms differ in how much context a search delivers per call;
that is part of Q1.

- **Primary: EC@4k**, for question q with distinct gold set G: the mean over m ∈ G of (characters of m's eligible
  content covered inside the 4,000-character context) / (length of m's eligible content). Gold messages of any
  length stay in the denominator.
- **Secondary**: ER@4k (a gold message counts only if fully covered); EC@2k, EC@8k; Hit (any gold character inside
  the budget); message-view nDCG@10 (units expanded to the messages they cover, first occurrence, binary gain,
  ideal over min(|G|, 10)); all by gold-length stratum (≤ 2k, 2k-4k, > 4k characters), by split and by question
  type, descriptive; per split, the share of gold messages longer than the budget.
- Message-view nDCG@10 expands each unit to the messages it covers in offset order; a partially covered message
  counts at its first position; the first ten distinct message ids are scored. Length strata: a gold message
  belongs to the stratum of its eligible-content length (≤ 2,000; 2,001-4,000; > 4,000); a question contributes to each
  stratum the mean coverage of its gold messages in that stratum. Also reported: the distribution of gold lengths
  and, per question, the optimistic ceiling of ER@4k (how many of its shortest gold messages fit if only they were
  delivered).
- Scorer tests before the first real score: message > 4k, message split across units, overlap, repeated text
  inside one block, CRLF, preparation of role and content, an emoji exactly at the budget boundary, duplicate gold
  id, identical content in a non-gold message, sanitized content, swapped origin.

## 5. Analysis and decision rule

- **Estimand.** The mean over questions (each question weighted equally) of C-k10 − B, for conversations of the
  BEAM generation process in the split mix observed.
- **Primary interval:** cluster bootstrap **by conversation, stratified by split**: `numpy.random.default_rng(42)`,
  10,000 resamples; in each, conversations are drawn with replacement within each split (same count as observed),
  each contributing all its questions; the statistic is the sum of differences over the number of questions; 95%
  interval by `numpy.percentile(..., method="linear")`. Sensitivities: wild cluster bootstrap on the centred
  per-conversation sums (d_c − n_c·d̄, Rademacher weights, 10,000 draws, seed 42, percentile-t not used: percentile
  of d̄ + Σ_c w_c(d_c − n_c·d̄)/N); question-level bootstrap, descriptive only.
- **Decision rule** (as LME_S §5): C-k10 better only if the whole interval is above zero, worse only if below;
  otherwise "no difference shown", never equivalence. **Practical importance 0.03 EC@4k** (owner): called
  practically important only if the lower bound exceeds +0.03.
- **Exploratory**: each exploratory arm − B and − C-k10, same interval, unadjusted, no decision.
- **Power, after the smoke and before the full ingest (planning, informative, not a stopping rule).** Normal approximation, two-sided 95%
  interval, target power 80%, σ = SD of the per-question paired differences, ρ = common correlation within a
  conversation. With n_c eligible questions in conversation c of the final manifest and N = Σ n_c:
  SE = σ·sqrt(Σ_c [n_c + ρ·n_c·(n_c − 1)]) / N; MDE₀ = (1.96 + 0.842)·SE; power to certify the threshold at true
  effect δ: P(L > 0.03) = Φ((δ − 0.03)/SE − 1.96) (2.5% at δ = 0.03). Grid: σ ∈ {0.10, 0.20, 0.30} ×
  ρ ∈ {0, 0.1, 0.3, 0.5}, δ ∈ {0.03, 0.05, 0.08}. The owner reads it before the full ingest; no score from this
  study enters it.

## 6. Smoke, gates and states

- **Smoke (operational only, no score computed).** 6 conversations, 2 per split: within each split (order 100K,
  500K, 1M) the conversation ids sorted numerically, `rng = numpy.random.default_rng(42)` reused across splits,
  `rng.choice(ids, 2, replace=False)`; the manifest is committed before any ingest; these conversations (and their
  families, §2) are excluded from the primary analysis. It measures characters sent, calls, retries, ingest time,
  search time, chunks per file and disk, and projects money, time and disk for the full run (with two preserved
  copies); the owner approves before the full ingest.
- **Gates.** G0 (§2) · parse gate · independence audit (§2) · ingest integrity per store: expected vs persisted
  chunk ids and prepared content, chunks per file inventoried (the inline embedding cap of 20 per file is checked
  on 3.11.6; any chunk left without a vector is vectorized by the package's supported path, costed in the ledger,
  then rechecked), exactly one finite 3,072-d vector per chunk · G5 (unit → file → message chain resolves; C's
  files are in bijection with the canonical messages; swap fixture) · switch fixtures (k = 10 and
  `NOX_FUSION_KEY=id` change planted cases; `NOX_RRF_W_FTS=0` removes the lexical contribution) · trace on = off ·
  G8 (leg states per search; fallback or SQL error = technical failure) · store identity before/after each search ·
  disk floor 20 GB · ledger: one reserving ledger, the next call is refused before the cap is crossed (retries and
  timeouts included).
- **States.** `valid`; `technical_failure` after at most three attempts in fresh processes, each with a 120 s
  timeout, waiting 10 s before the second and 60 s before the third (as LME_S); the first valid attempt is scored; scored zero, with a complete-pairs sensitivity; an integrity violation stops the study at once;
  `not_executed` (stopped by cap, gate, owner or any external interruption; never imputed). If any primary pair is
  left `not_executed`, no primary decision is made.
- **Frozen before the smoke:** embedding model and dimension (`gemini-embedding-001`, 3,072), the effective `NOX_*`
  environment per arm, the package `integrity` (sha512) and a manifest of the installed files; fixtures: a file of
  more than 20 chunks (the package's `vectorize()` without `force` is the path that completes its vectors, tested),
  and for C-dense a planted candidate reachable only lexically, checked on the final list (the fusion can still
  insert it with score zero). Per question, the sha256 of the served query vector (3,072 finite components,
  float64 little-endian, as in STAGE-D) is recorded.

## 7. Cost and time

Two disjoint parts, each counted once: the **smoke** (its 6 conversations) and the **remaining population**. In
each, the payloads actually sent are measured locally per arm (B, C) and split before any reservation, including
chunk overlap; plus one query embedding per executed question (replayed to the five arms) and the reservations of
retries. Reservation basis as in LME_S (4 characters per token, list price, ×1.2): ~227 M characters per ingest,
~US$ 10.2 per ingest, ~US$ 20.4 for both. **Cap: US$ 35** (owner). These are reservations, not bills. Time counts
the five searches per question locally; peak disk includes the concurrent disposable copies.

## 8. Reporting and preservation

Reported whatever the outcome; every sentence names its arm and carries the §1 scope; exploratory arms labelled as
such. Stores, traces, logs, manifests and the scorer table preserved outside git, two copies, sha256 manifest. CC
BY-SA 4.0 applies to derived data that reproduces BEAM text: per-question scores and opaque ids are published, no
conversation text.

## 9. What this study cannot show

That C-k10 beats B on real conversations, PT-BR or production corpora; the diagnostic effect sizes; which component
causes a difference; that C-k10 was the best choice (C-dense is exploratory only); anything about Mem0; the
maximum-depth behaviour studied in the diagnostic; answer quality.

## 10. Code to write before the smoke (each on `main`, with tests)

Downloader and manifest (revision, hashes) · independence audit · parser of `source_chat_ids` · canonical stream and
sanitizer · drivers for B and C files · scorer (renderer, origin map, EC/ER/Hit/nDCG) · analysis (stratified cluster
bootstrap, wild bootstrap, power grid) · gates of §6.

## 11. Changes from v0, with the voice that asked

| Change | Voice |
|---|---|
| Q1 restated as a transfer test of the C-k10 bundle vs B at `limit = 10`; causal wording removed; diagnostic numbers attributed to the right arms and version | Codex, Kimi |
| Independence audit (questions and evidence vs rc5/LME_S; across BEAM splits); dataset revision and hashes | Codex, Kimi |
| Parser rules for every `source_chat_ids` shape; distinct ids; unknown shape stops the build | Codex, Kimi |
| Canonical stream for both arms; generator marker removed; `time_anchor` not ingested in either arm; G0 structural with fixtures | Codex, Kimi |
| Primary EC@4k (proportional coverage) via an origin map; ER@4k secondary; length strata; scorer fixtures (owner's choice) | Kimi, Codex |
| Stratified cluster bootstrap primary; wild bootstrap sensitivity; estimand declared | Kimi, Codex |
| Smoke operational only; power from an SD × correlation grid, both for direction and for the practical threshold | Codex, Kimi |
| Ingest integrity per chunk (inline cap), switch fixtures, trace parity, full package hash, `not_executed` blocks a primary decision | Codex, Kimi |
| Exploratory query-only arms C-dense, C-default, B-k10id (owner's choice) | Kimi |

v1 → v2 (round 2):

| Change | Voice |
|---|---|
| §0: "one file per turn, scored by exact dense scan"; parity claims pointed to their own records | Codex, Kimi |
| Family rule: containment test for prefixes, short-text rule, within- and cross-split pairs, connected components, one representative per family before the draw; cluster counts from the final manifest | Codex, Kimi |
| G0 split into a sanitizer fixture and a driver-invariance fixture; invariance restricted to ingest inputs; blind search interface declared; `time_anchor` description qualified and counted | Codex, Kimi |
| Renderer field, line endings and code-point intervals; prepared message as common denominator; empty gold excludes the question; origin map validated against `chunk_text` | Codex, Kimi |
| Recursive gold grammar with the observed key families; stop vs exclude rule; unique ids; nDCG expansion order and strata boundaries; gold-length distribution and ER ceiling | Codex, Kimi |
| Power formulas, timing (after the smoke, before the full ingest), informative status; wild bootstrap specified | Codex, Kimi |
| Attempts (3, as LME_S), integrity stop, `not_executed` from any interruption blocks the primary decision; frozen model, environment, package files; >20-chunk and C-dense fixtures; costs counted once | Codex |
| One query vector per question replayed to every arm | Kimi |

v2 → v2.1 (round 3, operational; both voices "freeze after the listed changes"):

| Change | Voice |
|---|---|
| Eligible content (sanitized `content`) as denominator and coordinates; role prefix consumes budget but never counts; fixtures `user: X` and empty content | Codex, Kimi |
| Empty gold, missing and ambiguous ids, empty gold content: excluded with named reasons before search | Codex, Kimi |
| Jaccard ≥ 0.5 restored beside containment ≥ 80%; external consequences closed (question, evidence, whole conversation) | Codex |
| Attempts transcribed from LME_S (120 s timeout; waits 10 s and 60 s; first valid scored) | Codex, Kimi |
| Cost in two disjoint parts; one query embedding per question; disposable copies in peak disk | Codex, Kimi |
| `vectorize()` without `force` named for the >20-chunk fixture; query-vector sha256 per question; C-dense checked on the final list | Codex |

## 12. Amendments

### Amendment 1 (2026-12-10, approved by the owner at 14:28 BRT, "aprovo os 2")

Raised by the code agent before the smoke (PR #810), with no provider call made, no store searched and no score
computed on real data. Population and cost facts known at the time: 1,568 eligible questions parsed, 83 primary
conversations after the audit; no outcome value of any arm.

1. **Missing gold field.** A probing question without the `source_chat_ids` key (5 found: 500K:1, 1M:8, 1M:16 ×2,
   1M:20; none in the smoke) is excluded with reason `missing_gold_field` instead of stopping the build. Any other
   unknown shape or key still stops the build (§2).
2. **Redaction by the package.** nox-mem 3.11.6 applies its privacy filter (`redact()` in `src/privacy/filter.ts`,
   called unconditionally by `ingest.ts` before chunking) and replaces secret-like spans with a marker (165 messages
   affected; 2 smoke conversations, 12 primary). The persisted text is therefore not the sanitized `content`, and the
   §4 origin map cannot validate against it. Rule: a message's **eligible content** (§4) is the output of the pinned
   package's own `redact()` applied to the sanitized, line-normalized `content`; it is the denominator, the
   coordinate system of the origin map, the basis of the strata and of the empty test. A replacement marker is
   eligible content of its message. **Redaction gate (before any search):** for every C file, `redact("<role>: " +
   content)` must equal `"<role>: " + redact(content)`; for every B file, `redact(file)` must equal the B layout
   rebuilt from the per-message redacted contents. Any mismatch is reported and stops the study for review (a span
   crossing a message boundary or the role prefix would make the arms differ in what is redacted). Counts of
   redacted messages and markers are reported per split and arm. Fixtures: a secret inside one message; a secret at
   the start of a content line; a gold message with a redacted span delivered whole (EC = ER = 1).

These two rules apply to both arms identically and were fixed before any outcome was observed.
