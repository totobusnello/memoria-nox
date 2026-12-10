# Protocol: a transfer test of one nox-mem configuration (C-k10) against its defaults on BEAM conversations

Status: **v1, draft for review. Not approved, nothing run.** Owner's decisions: prepare the confirmation of §10 of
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
one unit per turn under an exact offline dense scan, +0.0151 over the same scan on session chunks, and +0.0022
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
- **Independence audit (before the smoke).** (a) exact hashes and (b) a frozen near-duplicate check (lower-cased,
  whitespace-collapsed text; word 8-gram Jaccard ≥ 0.5) between every BEAM question and gold-message text and every
  question and evidence text of rc5 (LoCoMo, LongMemEval oracle) and LongMemEval_S; (c) the same between BEAM
  conversations across the three splits. Any match is reported; reused conversations form one family for the smoke
  selection and for resampling; reused questions are excluded and counted.
- **Questions.** The 20 probing questions per conversation minus the 2 `abstention` questions. Gold = the set of
  distinct integer message ids in `source_chat_ids`, parsed by frozen rules for every shape (list, nested list,
  string of a list, dict whose values are ids or lists, e.g. `first_statement`/`second_statement`,
  `first_event`/`second_event`); duplicates collapse; id 0 is valid; every id must exist in the full conversation.
  An unknown shape stops the manifest build for review **before any search**; questions with empty or invalid gold
  are excluded and counted per split and type. Stratification uses the outer question type.
- **Canonical message stream (both arms).** One stream per conversation: block index, order, `role`, `content`.
  `content` is sanitized by one rule only: a terminal generator marker `->-> <b>,<m>` is removed when `<b>,<m>`
  equals the message's own structured `index`; removals are counted. `time_anchor` is **not ingested in either
  arm** (it marks the generator's main questions); dates narrated in the text stay. Never ingested: message `id`,
  `index`, `question_type`; `conversation_plan`, `narratives`, `user_questions`, `user_profile`,
  `conversation_seed`, `probing_questions`. File names and store keys are opaque seeded keys.
- **Gate G0 (structural).** On fixtures: permuting message ids, changing `index`, `question_type`, questions,
  answers and rubrics leaves both arms' inputs byte-identical; the marker is removed; an id injected into a path,
  file name, metadata or payload is detected. Arm inputs and the scorer table carry their own sha256; only the
  scorer table holds the message-id → (file, offset) map and the gold.

## 3. Arms

All on **nox-mem 3.11.6** from npm, pinned by the registry `integrity` (sha512) and tarball sha1
`efa54660e7c4fa1c4ac91e6177f87d8e9ae46867`; per-arm allow-list of `NOX_*`; one store per conversation; the package's
own ingest and search; `limit = 10`; one process per search on a disposable copy of the closed store; trace on.

| Arm | Store | Search | Role |
|---|---|---|---|
| **B** | B: one file per block, `<role>: <content>` lines in order | defaults | primary |
| **C-k10** | C: one file per message, `<role>: <content>` | `NOX_RRF_K=10`, `NOX_FUSION_KEY=id` | primary |
| C-dense | C | `NOX_RRF_W_FTS=0`, `NOX_FUSION_KEY=id` | exploratory |
| C-default | C | defaults | exploratory (unit alone) |
| B-k10id | B | `NOX_RRF_K=10`, `NOX_FUSION_KEY=id` | exploratory (search alone) |

The exploratory arms cost query embeddings only. **Version note:** 3.11.6 differs from 3.11.5 by the vec0 k clamp
(inactive at `limit = 10`) and the opt-in fusion key (off in B and C-default); the package's frozen parity test
(3.11.4 output) passes on 3.11.6.

## 4. Outcomes

**Renderer (frozen).** The context delivered by a search is the text of its returned units, in order, joined by
`"\n\n"`, counted in Unicode code points, cut at the budget (the separator and any header count against it).

**Origin map.** For every persisted chunk the scorer holds the intervals of each message's prepared content it
contains (from the canonical stream and the package's chunking, validated against the persisted chunk text).
Credit goes only through this map, never by searching gold text in the context; overlapping deliveries consume
budget each time and cover each character once.

- **Primary: EC@4k**, for question q with distinct gold set G: the mean over m ∈ G of (characters of m's prepared
  content covered inside the 4,000-character context) / (length of m's prepared content). Gold messages of any
  length stay in the denominator.
- **Secondary**: ER@4k (a gold message counts only if fully covered); EC@2k, EC@8k; Hit (any gold character inside
  the budget); message-view nDCG@10 (units expanded to the messages they cover, first occurrence, binary gain,
  ideal over min(|G|, 10)); all by gold-length stratum (≤ 2k, 2k-4k, > 4k characters), by split and by question
  type, descriptive; per split, the share of gold messages longer than the budget.
- Scorer tests before the first real score: message > 4k, message split across units, overlap, cut inside a
  multi-byte character, duplicate gold id, identical content in a non-gold message, sanitized content, swapped
  origin.

## 5. Analysis and decision rule

- **Estimand.** The mean over questions (each question weighted equally) of C-k10 − B, for conversations of the
  BEAM generation process in the split mix observed.
- **Primary interval:** cluster bootstrap **by conversation, stratified by split**: `numpy.random.default_rng(42)`,
  10,000 resamples; in each, conversations are drawn with replacement within each split (same count as observed),
  each contributing all its questions; the statistic is the sum of differences over the number of questions; 95%
  interval by `numpy.percentile(..., method="linear")`. Sensitivities: wild cluster bootstrap (Rademacher weights
  per conversation, 10,000 draws, seed 42); question-level bootstrap, descriptive only.
- **Decision rule** (as LME_S §5): C-k10 better only if the whole interval is above zero, worse only if below;
  otherwise "no difference shown", never equivalence. **Practical importance 0.03 EC@4k** (owner): called
  practically important only if the lower bound exceeds +0.03.
- **Exploratory**: each exploratory arm − B and − C-k10, same interval, unadjusted, no decision.
- **Power, before any ingest.** With the 84 conversations left after the smoke and the cluster sizes from the
  parsed manifest, a grid of paired SD {0.10, 0.20, 0.30} × intra-conversation correlation {0, 0.1, 0.3, 0.5} gives
  the minimum detectable effect against zero and the power to certify the practical threshold (lower bound > 0.03)
  at true effects 0.03, 0.05 and 0.08. The owner reads the grid before the full ingest; no score from this study
  enters it.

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
- **States.** `valid`; `technical_failure` (after limited attempts; scored zero; complete-pairs sensitivity);
  `not_executed` (stopped by cap, gate or interruption; never imputed). If the cap or a gate stops the primary arms
  before every eligible question is executed, no primary decision is made.

## 7. Cost and time

Two ingests (B and C) of ~227 M characters each (measured locally from the canonical stream before reserving, per
arm and split). Reservation basis as in LME_S (4 characters per token, list price, ×1.2): ~US$ 10.2 per ingest,
~US$ 20.4 for both, plus queries (5 arms × ~1,600) and the smoke. **Cap: US$ 35** (owner). These are reservations,
not bills. Time and disk are projected from the smoke.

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
