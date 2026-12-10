# Protocol: confirming a nox-mem retrieval configuration on BEAM (conversations independent of rc5 and LongMemEval)

Status: **v0, draft for review. Not approved, nothing run.** Owner's decision: prepare the confirmation of §10 of
`../leg-ablation/PROTOCOL.md` ("2. ok", 2026-12-09 23:05 BRT). Open decisions are marked **[OWNER]**.

## 0. Why

The diagnostic study on the 500 LongMemEval_S questions (`../leg-ablation/STAGE-D.md`, exploratory, post-selection)
found that nox-mem 3.11.3 lost rank to Mem0 2.0.10 raw turns (`infer=False`, hybrid) through the unit stored and the
fusion, not through its legs: the dense leg alone was +0.037 over the hybrid default; RRF with k = 10, +0.032; one
unit per turn under the dense leg, +0.015, and level with Mem0's dense leg on turns (+0.002, no difference shown).
Those numbers come from questions used to choose and to diagnose. This protocol tests **one** configuration, frozen
before any BEAM data is ingested or scored, against nox-mem defaults on conversations that took no part in either.

## 1. Question and what it can support

**Q1 (primary).** On BEAM (100K, 500K and 1M splits), with one store per conversation, does nox-mem 3.11.6 with
configuration **C** retrieve the annotated evidence messages better than nox-mem 3.11.6 defaults (**B**)?

A shown difference supports only that C beats B on this population (synthetic, LLM-generated English conversations
about coding, math and writing). It does not show that the gap with Mem0 closes (Mem0 is not an arm), which part of C
causes the gain, or anything about answer quality, PT-BR, or production corpora.

## 2. Data and blind input

- **Source.** `Mohammadta/BEAM` on Hugging Face, CC BY-SA 4.0 (Tavakoli et al., arXiv 2510.27246), splits 100K
  (20 conversations), 500K (35), 1M (35); the 10M split is excluded (separate repository, ~420 M characters, a
  different multi-plan structure). The dataset revision (commit sha) and the sha256 of every file are recorded at
  download, before anything is read beyond the schema.
- **Questions.** The 20 probing questions per conversation, minus the 2 `abstention` questions (no evidence by
  design) and any question whose `source_chat_ids` is empty, malformed, or names an id absent from the conversation
  (counted and reported per type). Expected: ~18 per conversation, ~1,600 in all. The parse rules for the
  `source_chat_ids` shapes (list, nested list, dict by role, string) are written and tested on fixtures before the
  first real row is parsed.
- **Allow-list for ingestion.** Per message only `role`, `content`, and the block (batch) index and the message's
  `time_anchor` as a date line. Never ingested: message `id`, `index`, `question_type`; `conversation_plan`,
  `narratives`, `user_questions`, `user_profile`, `conversation_seed`, `probing_questions`. Store keys and file names
  are opaque, seeded keys; the message-id → unit map and the gold live only in the scorer table (LME_S §2 pattern).
  Gate **G0**: no ingested byte contains a message id, a question text, an answer or a rubric (checked against the
  scorer table, not by string search for a fixed pattern).

## 3. Arms

Both on **nox-mem 3.11.6** from npm (tarball sha1 `efa54660…`), one store per conversation, the package's own
ingest and search, query vectors from the package's call (no replay: this is a fresh population).

| Arm | Unit written by the driver | Search |
|---|---|---|
| **B** | one file per block (batch) of the conversation, messages in order as `<role>: <content>` lines after a date line; the package chunks it (≤ 4,000 characters) | defaults |
| **C** | one file per message (date line + `<role>: <content>`) | **[OWNER] one of:** C-k10: `NOX_RRF_K=10`, `NOX_FUSION_KEY=id`; or C-dense: `NOX_RRF_W_FTS=0`, `NOX_FUSION_KEY=id` |

The choice between C-k10 and C-dense is made by the owner before the freeze and recorded here. Evidence for each from
the diagnostic study: C-dense (dense list alone +0.037; stability share ~0.4; U1-raw level with Mem0's dense leg);
C-k10 (+0.032, keeps the lexical leg, which matters for exact identifiers in production use). The other one is not
run.

Search depth: `limit = 10` per query (the product's normal use; no vec0 k limit is reached). Each search is one
process on a disposable copy of the closed store; the trace (`NOX_SEARCH_TRACE`) is on; leg states as in
`../leg-ablation/PROTOCOL.md` §3.

## 4. Outcomes

The unit lists of B and C have different granularity (a B unit holds many messages), so the primary outcome is
granularity-neutral:

- **Primary: evidence recall at a fixed context budget (ER@4k).** Walk the returned units in order, concatenating
  their text until 4,000 characters (the last unit truncated); a gold message counts as retrieved if its full
  `content` lies inside that text; ER@4k = retrieved gold messages / gold messages of the question. The budget is
  frozen here; **[OWNER]** 4,000 characters (~1k tokens) proposed.
- **Secondary**: ER@2k and ER@8k; message-view nDCG@10 (each unit expanded to the messages it contains, in order,
  first occurrence of each message, binary gain on gold messages, ideal over min(|gold|, 10)); Hit (any gold
  message inside the 4k budget); per question type, descriptive.
- Technical failures score zero; complete-pairs sensitivity.

## 5. Analysis and decision rule

- **Primary contrast:** C − B on ER@4k, paired by question, all eligible questions.
- **Interval:** cluster bootstrap by **conversation** (questions in one conversation share a store and are
  correlated): `rng = numpy.random.default_rng(42)`, 10,000 resamples of the conversations with replacement, each
  drawn conversation contributing all its questions, mean over questions; 95% interval by `numpy.percentile(...,
  method="linear")`. Sensitivity: question-level bootstrap; split-stratified resampling.
- **Decision rule** (as LME_S §5): C better only if the whole interval is above zero, worse only if below;
  otherwise "no difference shown", never equivalence. **Practical importance: 0.03 ER@4k [OWNER]**; called
  practically important only if the lower bound exceeds +0.03.
- **Size and power.** The population is fixed (~1,600 questions in 90 clusters), so the protocol states the minimum
  detectable effect instead of choosing n. A smoke (§7) on 6 conversations (2 per split, drawn by seed 42, excluded
  from the primary analysis) estimates the paired SD and the intra-conversation correlation; MDE at 80% power is
  computed from them. **Gate G-MDE:** if the MDE exceeds 0.05, the owner decides whether to run before the full
  ingest.

## 6. Gates

G0 (blind input) · parse gate (fixture tests of every `source_chat_ids` shape; counts of dropped questions per type) ·
G1-G4 of LME_S for each ingest (types, dates, preparation equals the package's, finite vectors, no stray files) ·
G5 (every unit → file → message chain resolves, bijection of C's files with the input messages, swap fixture) ·
G8 (leg states per search; fallback or SQL error = technical failure) · store identity before/after each search ·
ledger (one reserving ledger, reservation before every call) · G-MDE.

## 7. Cost and time

Two ingests (B and C) of ~227 M characters each. On the LME_S/U1 ledgers (reservation-based: 4 characters per
token, list price, ×1.2) that is ~US$ 10 per ingest, ~US$ 20 for both, plus ~1,600 × 2 query embeddings. **Cap:
US$ 35 [OWNER]**, smoke included. Time: projected from the smoke before the full ingest; the owner sees money and
time before it starts. Disk: projected from the smoke.

## 8. Reporting and preservation

Reported whatever the outcome; every sentence names its arm; Mem0 is not compared here; the population caveat of §1
goes with every number. Stores, traces, logs and the scorer table preserved outside git, two copies, sha256
manifest. The BEAM licence (CC BY-SA 4.0) applies to derived data that reproduces its text; per-question scores and
ids are published, no conversation text.

## 9. What this study cannot show

That C beats B on real conversations, PT-BR, or production corpora; anything about Mem0; which part of C (unit, fusion
key, RRF setting) causes a difference; answer quality.

## 10. Changes

(none: v0)
