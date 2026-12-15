# Protocol: nox-mem 3.11.3 against Mem0 2.0.10 (raw turns) on LongMemEval_S, one store per question

Status: **v2.2, approved by the owner on 2026-12-05 at 11:28 BRT ("ok aprovo"). Nothing has been
run.** Three rounds of two voices:
round 1 challenged v0 (Codex "approve after changes", Kimi "redesign"); round 2 reviewed v1 (both
"freeze after the listed changes"); round 3 reviewed v2.1 (both again "freeze after the listed
changes", operational items only). Opinions and receipts outside the repository
(`~/Backups/prereg-lme-s-2026-12-05/voices-v0/`, `voices-v1/`, `voices-v2-1/`); v0 and v1 are in git history;
§9 lists what changed and why. Owner's decisions: the study ("1-a", 2026-12-02 23:36 BRT);
turn-level M0, session-view primary, arms, US$ 30 cap (2026-12-05 ~10:25); Q1 as pre-specified
primary with a post-selection label, maximum-depth search, lexical session baseline (~10:55);
practical importance 0.03 nDCG@10 (10:53, "pode ser e roda": "pode ser" answered the 0.03
question, "roda" the second round). Frozen on `main` before the first scored
call; any later change is a dated amendment in §10.

## 1. Questions and what they can support

**Q1 (primary, pre-specified, post-selection).** On LongMemEval_S, with one isolated store per
question and one maximum-depth search per question and arm, does nox-mem 3.11.3 (released package,
its own ingest, its default search) place the annotated evidence sessions higher than a raw-turn
hybrid retrieval configuration built with Mem0 2.0.10 (`infer=False`, Qdrant BM25 + dense)?

Q1 compares two complete retrieval configurations: unit of writing, text preparation, embedder call,
candidate limits, filters and fusion all belong to the result. It does not attribute a difference to
one component, it does not compare nox-mem with Mem0 as a product (Mem0's fact extraction is off),
and it scores locating the annotated session, not whether the retrieved text suffices to answer.

**Post-selection.** nox-mem 3.11.3 was chosen after a sequence of configurations was scored on rc5,
whose LongMemEval part used these same 500 questions (oracle split: evidence sessions only, median
2 per question). The distractor haystack is new; the questions, their vocabulary and their evidence
sessions are not. Q1's interval is therefore conditional on that prior choice and does not support a
claim about new questions. The out-of-sample check of the fix is #790 (synthetic PT-BR corpus, its
own population). No fraction of these 500 is held out, since none is independent of the choice.

Exploratory, reported beside Q1, unadjusted:

- **Q2.** N-3.11.3 − N-3.11.2: does the 3.11.3 search change (OR lexical query, expansion off)
  carry over to a haystack with distractors? (Same post-selection caveat.)
- **Q3.** M0 − M0-off: what Mem0's BM25 adds on raw turns.
- **Q4.** N-3.11.3 − N-core: the released package against the harness adapter behind the published
  Paper 1 numbers; the difference aggregates representation, truncation and search.
- **Q5.** N-3.11.3 − B-sess and M0 − B-sess: does either pipeline beat plain lexical search over
  whole sessions?

## 2. Data, and what each system is allowed to see

- LongMemEval `longmemeval_s_cleaned.json`, `xiaowu0162/longmemeval-cleaned` at revision
  `98d7416c24c778c2fee6e6f3006e7a073259d48f`, 277,383,467 bytes, sha256
  `d6f21ea9d60a0d56f34a05b609c79c88a451d2ae03597821ea3d5a9678c3a442`.
- Measured on that file (2026-12-05): 500 questions (knowledge-update 78, multi-session 133,
  single-session-assistant 56, single-session-preference 30, single-session-user 70,
  temporal-reasoning 133; 30 abstention questions `*_abs`, 29 sharing their base id with another
  question). Unique sessions per question: median 48 (38-62), 23,854 in all (18,464 distinct
  texts); 13 sessions repeat inside their own question's haystack and are kept once, first
  occurrence (the May fix, `paper/publication/results/longmemeval-scleaned-fix-notes.md`). Gold
  sessions per question: median 2, max 6, all in the haystack. Non-system turns: 246,595; 396-614
  per question.
- **Two perfect labels in the file, kept away from every arm.** All 948 gold sessions have an id
  `answer_*` and no distractor does; all 948 have at least one turn with the key `has_answer` and
  none of the 22,906 distractors does. The existing loader also emits `session_id`,
  `is_answer_session`, `haystack_index` and `day` (`lib/corpus_loader.py`). The string `answer_`
  also occurs 24 times inside legitimate turn content (e.g. a variable `answer_start` in code) and
  is left as is: the benchmark text is not edited.
- **Blind input by construction.** A builder reads the file once and writes:
  1. the *arm input*, built by allow-list: per question, its unique sessions, each with its date
     and, per turn, only `role` and `content` (non-empty after stripping, role ≠ `system`). Keys:
     for each question in ascending `question_id` order, a `random.Random(42)` instance created once
     for the whole build draws 12-hex-digit keys with `getrandbits(48)` (redrawn on
     collision), one per session in haystack order; then the sessions are shuffled with the same
     generator (`rng.shuffle`), turn order preserved. Store keys are drawn the same way, one per
     question, before its sessions. Serialisation: UTF-8 JSONL, keys sorted. The seed is public,
     so anyone with the builder can reconstruct original positions; no ranker is given it.
  2. the *scorer table*: key → `qid::sid`, gold, question type, base id. It is never passed to a
     driver and no driver reads it; drivers receive only the arm input path, the store key and the
     query.
  Both outputs are committed with their sha256; the run host rebuilds them and must match (G0).
- Text of a session, for nox-mem, N-core and B-sess: `[date=<haystack date>]`, then one line per
  turn, `role: content`, newlines inside a turn replaced by spaces. M0 receives the same turns as a
  message list; each turn's content is prefixed with the same `[date=...]` after the emptiness
  check (the date reaches every system; in M0 it repeats once per turn, which changes term
  frequency and is part of M0's representation, declared). `question_date` is given to no system:
  questions relative to "now" are harder for all arms alike, declared.
- File names, store paths and custom metadata use only the opaque keys
  (`corpus/<session key>.md`). With such a path nox-mem sets `chunk_type = "other"` and
  `source_date = NULL` (`dist/ingest.js`, `extractDate` and the named-type list), so its date-based
  recency boost is inactive for every chunk (read back, G1).
- Query: the question text only, identical in every arm.

## 3. Arms

Every arm gets **one isolated store per question**, holding exactly that question's unique
sessions, and searches only that store: no lexical statistic and no vector is shared across
questions (mem0 2.0.10 creates its Qdrant `bm25` sparse vector with `Modifier.IDF`, computed over
the collection, so a shared collection filtered by `user_id` would not isolate).

**Depth: one maximum-depth search.** Each arm makes **one logical search per question** (up to three
attempts on failure, §4) with a requested depth equal to the number of units persisted in that
question's store, `n_units`. The list each arm returns after its own limits, filters and
deduplication is what is scored; a session absent from it gains zero. This is not an enumeration of
the whole haystack. Known omissions, declared:

- nox-mem: requested `n` → each FTS variant receives `2n` but its SQL has a fixed `LIMIT 20`; the
  semantic batch is `4n` from a KNN of `8n`; the fused list is cut at `3n`, then the diversity
  filter keeps at most two chunks per file and drops near-duplicate texts (Jaccard ≥ 0.85 on
  180-character prefixes) across files; before that, fusion keys candidates by file and the first 50
  characters of the chunk, so two chunks of one file with the same opening merge (`dist/search.js`, `dist/search-dedup.js`). Measured
  2026-12-05 with the package's own chunker on the arm text: 160-188 chunks per store (median
  173); at most 20 chunks per file, which equals `INLINE_EMBED_CAP` (the package embeds the first
  20 inline), so no file depends on the 4-hourly `vectorize`; G3 catches one that would.
- Mem0: `top_k = n_memories` makes the dense candidate pool exhaustive, but candidates with negative
  dense similarity are dropped before BM25 is added, even with `threshold=0.0`
  (`mem0/utils/scoring.py`).
- N-core: per-leg fetch depth set with `NOX_TOP_K_EXPAND = n_sessions`, `k = n_sessions`.
- B-sess: FTS5 `MATCH` returns only sessions with a matching token; the rest follow in ascending
  session key order (§3 table).

| arm | system and path | ingest unit | search call |
|---|---|---|---|
| **N-3.11.3** | `nox-mem@3.11.3` from npm (tarball sha256 recorded), one process and one `NOX_DB_PATH` per question; `ingestFile()` on one Markdown file per session | the session, after the package's own preparation (mojibake repair and privacy redaction, both part of the configuration), split into chunks of ≤4,000 characters; up to 20 chunks per file embedded inline | `searchHybrid(question, n_units, false, undefined, {surface: "eval"})`: OR lexical query, expansion off, boosts, diversity filter as shipped; `trackAccess=false` as in rc5; KG path off |
| **N-3.11.2** | `nox-mem@3.11.2`, search only, over a snapshot of the N-3.11.3 store of the same question | none (G2) | same call with 3.11.2 (AND lexical query; its OR fallback is `auto`, off when an embedding key is present; expansion on, `gemini-2.5-flash-lite`, skipped for queries under 3 words); expansion attempts and variants recorded |
| **M0** | `mem0ai==2.0.10` with `fastembed==0.9.1`, `qdrant-client==1.20.0` and the rest of `rc5/requirements-rc5.txt` (hashes recorded); **no spaCy**: BM25 on the original text, entity extraction and lemmatisation off, as M0/M1 in protocol v2; Qdrant local, one collection per question | the turn: per session one `add(messages=<the session's turns>, user_id=<store key>, metadata={"session_key": <key>}, infer=False)`, which writes one memory per turn (`mem0/memory/main.py:831-864`); mem0 also stores role, hash, timestamps and text by itself; the driver records outside the store `memory_uuid → session key, turn index, content sha256` from the returned records, in order | `search(question, filters={"user_id": <store key>}, top_k=n_memories, threshold=0.0)`, hybrid |
| **M0-off** | a snapshot of the M0 store, no re-ingest | none | same call with `keyword_search` patched to return `None` (mem0's own fallback, as protocol v2) |
| **N-core** | harness adapter `adapters/nox_mem.py` (`hybrid`), one database per question, ingest from the arm input (not the adapter's `oracle` loader) | the session, one chunk; dense side embeds `chunk.text[:2000]` (adapter's own code), BM25 the whole text | adapter's `search(question, k=n_sessions)` with `NOX_TOP_K_EXPAND=n_sessions` |
| **B-sess** | Python `sqlite3` FTS5, `tokenize='unicode61 remove_diacritics 2'`, in memory, one table per question; no model call | the session text above | query = distinct lower-cased tokens of the question matched by `[^\W_]{2,}` (Unicode), each double-quoted, joined by `OR`; ranked by `bm25()` ascending, ties by session key; non-matching sessions appended in session-key order |

**Embedder.** Model and nominal dimension are matched (`gemini-embedding-001`, 3,072). Each package
keeps its own text preparation and call parameters: nox-mem sends `RETRIEVAL_DOCUMENT` /
`RETRIEVAL_QUERY` and cuts its input at 10,000 UTF-16 units (inactive for chunks of ≤4,000);
Mem0's Gemini client replaces newlines by spaces and sends no task type. Not "the same embedder".

**Departures from defaults**, stated in every report: Mem0 with the Gemini embedder (default
OpenAI), `threshold=0.0` (default 0.1), `infer=False` (default `True`), `top_k` = store size
(default 20), no spaCy. nox-mem with KG off, `trackAccess=false`, limit = store size. N-core
truncates its dense input at 2,000 characters (LongMemEval_S sessions: median 10,507), as built.

**Environment allow-list.** Only these variables may affect ranking and each is recorded per
process: `NOX_DB_PATH`, `OPENCLAW_WORKSPACE`, `NOX_TOP_K_EXPAND`, `NOX_EVAL_MODE`, `NOX_HYBRID_DB_PATH` (N-core
only: the adapter opens the database it names, otherwise a fixed default; set to the question's
opaque path and checked against the file actually opened), and, required unset,
`NOX_QUERY_EXPANSION`, `NOX_HYBRID_FTS_QUERY`, `NOX_FTS_OR_FALLBACK`, `NOX_EMBEDDING_PROVIDER`,
`NOX_EMBED_PROVIDER`; any other `NOX_*` variable set aborts the process.

## 4. Gates

**Smoke.** 13 questions fixed now: for each question type in alphabetical order,
`random.Random(42).sample(sorted ids of the type, 2)` with one generator for all types, then the
question with the largest haystack (sum of turn content characters over unique sessions) not
already drawn, ties by id: `18bc8abd, 06db6396, 9d25d4e0, 88432d0a, 4388e9dd, 28bcfaac, afdc33df,
09d032c9, faba32e5, 25e5aa4f, gpt4_af6db32f, 2ebe6c92, ec81a493`. Smoke scores are not computed;
smoke stores are discarded and rebuilt in the full run.

Where each gate runs: **S** = smoke only; **Q** = every question's store in the full run; **C** =
every search call in the full run. A failed S gate stops before the full run. In the full run
there are three outcomes and no other: (1) a G3 shortfall rebuilds that question's store from the
arm input once, and a second shortfall aborts; (2) a call error, a timeout or a required leg in
state *error* (G8 C) is a **technical failure**, handled by the attempts of the execution states
below; (3) any other Q or C failure (G0, G1, G4, G5, G6, an expansion provider call by 3.11.3, a
G9 refusal) is an **integrity violation** and aborts the run.

- **G0 (S, Q). Data.** File sha256 as in §2; the arm input and scorer table rebuilt on the run host
  match the committed sha256.
- **G1 (S, Q). Effective configuration**, read back in each process and written to each output's
  meta: sha256 of every file of each installed package and of the npm tarballs; `pip freeze` and
  the hashes of the requirements; `fastembed` importable and spaCy absent; embedder model and
  dimension requested, and the model version returned by the provider or `not exposed`; Qdrant
  collection, `bm25` slot and `IDF` modifier; the allow-listed environment; per nox-mem store,
  every chunk with `source_date IS NULL` and `chunk_type = 'other'`; this repository's commit.
- **G2 (S). 3.11.2 may reuse the 3.11.3 store.** (a) Artifact: the two packages and dependency
  trees are hashed; differences allowed only in `dist/search.js`, `dist/search-expansion.js`,
  `dist/api-server.js`, `README.md` and the `version` field of `package.json`. (b) Store: a
  snapshot of one smoke store opened by 3.11.2 has the same `user_version`, schema and row counts,
  and a fixture file ingested by both packages yields identical chunk texts. If either fails,
  N-3.11.2 does not reuse the store and the owner is asked.
- **G3 (Q). Content, not counts.** N-3.11.3: the chunks of each file, in order and
  whitespace-normalised, equal the package's own preparation of that file: redaction by the
  package's exported `redact`; mojibake repair by a copy of its non-exported `sanitizeUtf8`, whose
  source sha256 is recorded and which a fixture ingest checks against the package. Measured on the
  arm text: 3 sessions altered by the repair, 3 redacted; counts per file are reported; every
  chunk has exactly one vector, 3,072-d, finite. M0: joining by memory UUID,
  the returned records, the stored payloads and the external map reproduce the arm input's
  multiset of (session key, turn index, role, dated content sha256); every memory has one finite
  3,072-d dense vector and a non-empty sparse vector. N-core: one row and one vector per session.
  B-sess: one row per session. A shortfall rebuilds the store once; a second shortfall aborts.
- **G4 (S, Q). Blindness and isolation.** Each store holds exactly its question's keys. Checked
  against the arm input manifest, not by string search in content: no file name, path, payload
  field, metadata value, filter or argument other than the allow-listed text carries a session id,
  question id, `has_answer` or a field outside the allow-list. Fields each package writes by
  itself are enumerated per arm and allowed (for Mem0 2.0.10: `data`, `hash`, `text_lemmatized`,
  `created_at`, `updated_at`, `role`, `user_id` and the custom `session_key`; for nox-mem: the
  columns of `chunks`); the lists are fixed by inspecting one smoke store and committed with the
  gate. Every indexed text equals its manifest text (for nox-mem, its prepared form, G3). Fixture
  tests before the smoke: (i) changing session ids, flags and indices of a toy file while keeping
  texts and dates leaves the arm input byte-identical; (ii) a toy turn containing `answer_start`
  passes; (iii) a session id injected into a payload fails.
- **G5 (C). Output integrity.** For each scored list: the query equals the source text; every
  returned unit is unique in the list and has a finite score; its session key is taken from the
  origin persisted in the store and reconciled in G3 (nox-mem: chunk id → `source_file` → key;
  M0: memory UUID → `payload.session_key`; N-core: row → key; B-sess: row → key), not from a map
  built by the driver, and belongs to the same question; unit id and session key are both kept. A
  unit whose origin cannot be read aborts; it is never turned into an empty list. A fixture that
  swaps two sessions of one question in a driver-side map must fail. A question that ends in three
  technical failures has no scored list and is not subject to G5.
- **G6 (Q, C). Search changes nothing that ranks.** Stores are snapshotted only after the writing
  client is closed: nox-mem and N-core with `PRAGMA wal_checkpoint(TRUNCATE)` and the SQLite
  backup API; Qdrant by copying the whole closed directory; B-sess, an in-memory database, by the
  SQLite backup API into a file while its connection is open, before any search. The logical
  identity of a snapshot is: unit ids and texts; dense vector values (sha256) and sparse vectors;
  the content of every FTS index (for each row, its indexed text and an FTS5 `integrity-check`),
  not row counts; Qdrant payloads, including the fields used as filters; ranking-relevant columns
  (`access_count`, `last_accessed_at`, `pain`, `importance`) and configuration rows (nox-mem
  `meta`). It equals the original before any search and is unchanged after it. nox-mem appends to
  `search_telemetry`, which no ranking reads: declared. Per call, recorded: wall clock, every
  attempt, and, where the arm has them, the query vector (values) and, for N-3.11.2, every
  expansion provider call and variant; B-sess has no query vector (recorded as not applicable).
- **G7 (S, Q). Over-limit input.** Characters are a proxy; the provider limit is in tokens (2,048
  for `gemini-embedding-001`). (S) Per embedder path, the smoke sends one text over 2,048 tokens and
  two texts sharing their first 2,048 tokens and differing after; the provider's behaviour is
  classified as *error*, *truncate* (identical vectors) or *unknown* only when the texts that reach
  the provider after the client's preparation are still distinct and over the limit. N-core's own
  2,000-character cut makes its fixture texts identical before the call, so its path is not probed
  remotely (its cut is pre-declared). (Q) Every unit actually sent is measured in characters before
  and after the client's preparation and in tokens with the provider's `countTokens` where
  available; per arm, the units over the limit and the units whose token count is unknown are
  reported. Stop rule on real exposure: if the smoke classifies M0's path as *error* or *unknown*
  and the arm input has M0 turns over the limit, the owner decides before the full run; a
  truncation by the provider is accepted for those M0 turns (counted) and for nothing else.
- **G8. Behaviour.** (S) M0: on a diagnostic query with a known rare term,
  `search(..., explain=True)` shows a positive BM25 contribution on a dense candidate, and M0-off
  shows none. (S) nox-mem: on a diagnostic query whose AND form has no FTS hit and whose OR form
  has one, the original-query FTS leg returns it in 3.11.3 and not in 3.11.2; on that query (≥3
  words, below which 3.11.2 skips expansion) 3.11.3 makes zero expansion provider calls and 3.11.2
  one. An "expansion attempt" is a call to the provider: 3.11.3 invokes `expandQuery`, which
  returns `disabled` without a call. (C) Leg health, instrumented where each leg's SQL or request
  runs, recorded per call as *ok*, *zero matches*, *off* or *error*: nox-mem's FTS legs, original
  and each variant (the package catches an SQL error and returns `[]`, which only instrumentation
  distinguishes from zero matches), and its dense leg (errors and query-embedding timeouts fall back
  to FTS silently); Mem0's dense search and `keyword_search` (its errors return `None`); N-core's
  FTS and dense legs (each caught and skipped by the adapter); B-sess's FTS query. Required legs
  are all of them except M0-off's lexical leg, which is *off* by design. For N-3.11.2, an eligible
  query (≥3 words) whose expansion made no provider call is recorded apart from one whose call
  failed; neither invalidates the call (the package then searches without variants, as shipped),
  and both rates are reported. Any expansion provider call by 3.11.3 is an integrity violation.
- **G9 (S, C). Cost.** Projection, used only to decide which arms fit: per arm, (smoke cost ÷ smoke
  haystack characters) × all haystack characters × 1.3. If it exceeds **US$ 30**, stop and ask the
  owner; N-core is dropped first (this cancels Q4 only), then M0-off (cancels Q3). Authorisation of
  spending: from the first smoke call, every billable call (ingest embedding, query embedding,
  expansion, each retry and rebuild) atomically reserves an upper bound before it is sent (tokens
  counted before the call, or 4 characters per token rounded up, × list price × 1.2; for an
  expansion call, its maximum output as well); a call whose reservation would take the total over
  US$ 30 is refused, which is an integrity violation; a call that timed out keeps its reservation;
  reservations are reconciled with reported usage when it arrives. Disk and duration per question
  recorded. Estimate at list price (US$ 0.15 per million embedding tokens, 4 characters per token):
  N-3.11.3 ~US$ 9.3, M0 ~US$ 9.2, N-core ~US$ 1.8, queries and expansion under US$ 1; ~US$ 20,
  ~US$ 26 with the margin.

**Execution states**, per question and arm: *valid* (the call returned and every required leg is
*ok* or *zero matches*; an empty list is valid and scores zero, counted as empty); *technical
failure* (an attempt errored, timed out at 120 s, or had a required leg in *error*; up to three
attempts with 10 s and 60 s waits, each in a fresh process on the same snapshot; if none is valid,
the question scores zero for that arm, with no scored list, and is counted); *not executed* (a gate
abort or the cap stopped the run before it). Only one list per question and arm is ever scored: the
first valid attempt. A provider outage longer than the retry window pauses the run; after the
owner is told, it resumes from the first (question, arm) pair not yet attempted, and no pair
already scored is run again. A pair still not executed when the run ends is *not executed* in the
final state. If any question is not executed for N-3.11.3 or M0, the interruption is reported and
no primary decision is made; an interruption confined to exploratory arms cancels only their
contrasts.

## 5. Outcomes and analysis (frozen before the first scored call)

A new scorer is written for this study and committed to `main` with tests before the first scored
call; its commit is added here by a follow-up change that touches nothing else, and it is the only
code that produces reported numbers. **Scorer: `eval/q4-comparison/lme-s/scorer.py` at commit
`ecfae3fa`** (merged 2026-12-05 as #792, before any scored call). It is not an adaptation of `rc5/analyze.py` (whose `primary`
means the native top 10 and whose dictionaries let a duplicated id overwrite another). Its tests
include: native and session views with known, different values; a duplicated question (rejected);
a population or gold mismatch (rejected); several units of one session in a list.

- **Primary score: nDCG@10, session view.** Map each unit of the arm's scored list to its session
  key, keep the first occurrence of each session in the returned order (ties in rounded scores keep
  the returned order), take the first 10, score binary nDCG@10 against the gold sessions (ideal DCG
  over min(|gold|, 10)). Fewer than 10 sessions: missing positions gain zero.
- **Primary contrast:** N-3.11.3 − M0, paired by question, all 500 questions.
- **Interval.** For a set of n paired differences in ascending `question_id` order (Python string
  order; n = 500 for the primary, fewer for the sensitivities), a fresh
  `rng = numpy.random.default_rng(42)` per contrast and set; `idx = rng.integers(0, n,
  size=(10000, n))`; means of each row; 95% interval =
  `numpy.percentile(means, [2.5, 97.5], method="linear")`. The decision
  uses unrounded values. The interval describes resampling of questions under §1 and does not
  include the version selection, provider drift or the stochastic expansion of 3.11.2.
- **Decision rule.** Direction: nox-mem 3.11.3 ranks the evidence higher only if the whole interval
  is above zero, lower only if below zero; otherwise "no difference shown", never equivalence.
  **Practical importance, 0.03 nDCG@10** (owner): a difference is called practically important
  only if the lower bound exceeds +0.03 (or the upper bound is below −0.03); an interval that
  excludes zero but crosses ±0.03 is "a difference, of uncertain practical importance"; an interval
  that includes zero is described by where its bounds fall relative to ±0.03, without claiming
  equivalence. Example: [0.01; 0.02] is a positive difference shown, below practical importance. Expected half-width at n = 500 for a paired standard deviation of 0.20 / 0.30 /
  0.40: ±0.018 / ±0.026 / ±0.035.
- **Denominator.** All 500 questions; technical failures score zero; failure rates are reported per
  arm with the paired difference. Sensitivity: the complete-pair intersection of each contrast.
- **Exploratory contrasts** Q2-Q5, same interval, unadjusted: N-3.11.3 − N-3.11.2, M0 − M0-off,
  N-3.11.3 − N-core, N-3.11.3 − B-sess, M0 − B-sess.
- **Sensitivities**, identical for every arm: (a) native view: the first 10 units of the same list,
  a repeated session gaining zero at its repeated position, no re-fill (a prefix of the
  maximum-depth call, not the behaviour of a `k=10` call); (b) the 470 questions without the
  abstention suffix; (c) family resampling: the F base ids (`question_id` without `_abs`) are resampled
  (`idx = rng.integers(0, F, size=(10000, F))`), each drawn family contributes all its questions,
  and the mean is over questions; (d) Hit@10 (any
  gold session in the first 10 sessions) and Recall@10 (share of gold sessions in the first 10);
  (e) the primary by question type, descriptive.
- **Diagnostics** (not outcomes), per arm: units requested and returned, candidates before and
  after the arm's own filters where observable (nox-mem: fused list before and after diversity), distinct sessions in the
  list, share of questions reaching 10 sessions, rank of the first gold session, units per session,
  share of gold sessions anywhere in the list, leg states per call.

## 6. Reporting and preservation

Reported whatever the outcome: a win, a loss, no difference shown, or a run stopped by a gate or by
the cap. Each sentence names the arm it rests on. M0 is always named "Mem0 2.0.10 raw turns
(`infer=False`, hybrid)", never "Mem0"; every report carries the post-selection paragraph of §1.

Preserved outside git, two copies, sha256 in `MANIFESTO-LASTRO.json`: the arm input and scorer
table; every attempt of every call (rank, unit id, session key, score, requested and returned
depth, leg states); unit → session → turn maps; query vectors where the arm has them and expansion variants; the effective
configuration; ingest logs; the stores of each ingesting arm, as closed snapshots.

Run on the research host inside tmux, keys from the owner's environment, never in a file.

## 7. Code to write before the smoke (each on `main`, with tests)

The rc5 drivers are historical references, not drivers of this protocol: they ingest a session as
one message, make separate native and deep calls, accept a partly written document on resume, keep
the document id instead of the unit id, turn exceptions into empty results, and sum spend after
the fact. Their behaviours become regression tests of the new drivers.

1. Input builder (§2): arm input + scorer table, keys and permutation, G0, G4 fixtures.
2. nox-mem driver: one process and store per question, one logical search with attempts,
   snapshot-before-search, leg instrumentation; used for 3.11.3 and 3.11.2.
3. M0 driver: one collection per question, `user_id` = store key, turn lists, external memory map,
   one logical search, `explain` canary, M0-off on a snapshot.
4. N-core driver: one database per question through the adapter's ingest from the arm input, leg
   instrumentation.
5. B-sess.
6. Gates G0-G9 as code; execution states; the reserving cap.
7. Scorer of §5 with its tests.

## 8. What this study cannot show

That nox-mem retrieves better than Mem0 as a product (extraction off); that either difference holds
on questions not seen while choosing 3.11.3; which component (unit, text preparation, embedder call,
candidate limits, lexical leg, fusion, diversity filter) causes a difference; answer quality.

## 9. Changes, with the voice that asked

v0 → v1 (round 1): label leak closed by construction (`has_answer`, `qid::sid` in M0 metadata,
ingest order, recency); Q1 relabelled post-selection; depth raised from 50 units (~5 sessions in
M0, up to 50 in N-core); B-sess added; G2 split into artifact and store; content-level G3;
behavioural G8 (BM25 canary from v2, OR/expansion, N-core legs); G7 with a failure criterion;
output integrity G5; three execution states and complete pairs; new scorer; Hit@10 named; embedder
claim narrowed; practical importance and expected precision.

v1 → v2 (round 2, both "freeze after the listed changes"): "full ranking" renamed one
maximum-depth search, with each arm's known omissions (nox FTS `LIMIT 20`, KNN 8n, diversity
filter; Mem0 negative-similarity drop; B-sess non-matches); Mem0 call fixed (`user_id` required,
filters on search, custom vs automatic metadata); per-call leg health against silent fallbacks;
environment frozen (requirements hashes, `fastembed==0.9.1`, no spaCy, env allow-list);
`source_date` corrected to NULL; G3 against the package's own text preparation; G4 against the
manifest instead of a string search (24 legitimate `answer_` in content); G2 allows `README.md`;
consistent snapshots of closed stores with vector values; one logical search with attempts and a
single scored list; operational rule for 0.03; deterministic smoke list, keys, permutation,
bootstrap and B-sess tokenisation; G7 in tokens with an *unknown* outcome; G9 reservation;
gate scope (S/Q/C); rc5 drivers declared historical.

v2 → v2.1 (Claude's own re-read, asked by the owner at 11:10, "revisou antes de mergear?"):
3.11.2 skips expansion under 3 words and its OR fallback is off with a key (G8, arm table, env
allow-list); `sanitizeUtf8` is not exported (G3); M0-off's absent BM25 leg and 3.11.2's
failed expansion are not technical failures (G8); chunk counts re-measured (160-188, max 20 per
file = `INLINE_EMBED_CAP`); repaired and redacted sessions counted (3 and 3).

v2.1 → v2.2 (round 3, Codex and Kimi, both "freeze after the listed changes"): one rule for the
full run (G3 rebuild, technical failure with attempts, integrity violation aborts), replacing the
contradiction between "every C gate aborts" and G8's attempts; nox-mem FTS legs instrumented (an
SQL error returns `[]`); required legs defined, M0-off's lexical leg *off*; expansion attempt =
provider call; `NOX_HYBRID_DB_PATH` allowed for N-core; G4 enumerates fields each package writes
by itself; G5 reads the session from the store's own origin, not a driver map; G6 covers FTS
content, Qdrant payloads and filters, configuration rows and B-sess, with query vectors only where
they exist; G7 classifies the provider only on distinct over-limit texts and counts real exposure
in the full run; G9 reserves an upper bound per billable call and refuses past US$ 30; Jaccard
`≥ 0.85` and the 50-character fusion key; bootstrap parametrised by n and by families; an example
for an interval below 0.03; coverage before and after filters as a diagnostic. Not taken: moving
the 0.03 attribution away from 10:53 (the owner's "pode ser e roda" answered both questions).

## 10. Amendments

(none)
