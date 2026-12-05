# Protocol: nox-mem 3.11.3 against Mem0 2.0.10 (raw turns) on LongMemEval_S, one store per question

Status: **DRAFT v2.1, 2026-12-05. Not approved. Nothing has been run.** Two rounds of two voices:
round 1 challenged v0 (Codex "approve after changes", Kimi "redesign"); round 2 reviewed v1 (both
"freeze after the listed changes"). Opinions and receipts outside the repository
(`~/Backups/prereg-lme-s-2026-12-05/voices-v0/` and `voices-v1/`); v0 and v1 are in git history;
§9 lists what changed and why. Owner's decisions: the study ("1-a", 2026-12-02 23:36 BRT);
turn-level M0, session-view primary, arms, US$ 30 cap (2026-12-05 ~10:25); Q1 as pre-specified
primary with a post-selection label, maximum-depth search, lexical session baseline (~10:55);
practical importance 0.03 nDCG@10 (10:53, "pode ser"). Frozen on `main` before the first scored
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
  filter keeps at most two chunks per file and drops near-duplicate texts (Jaccard > 0.85 on
  180-character prefixes) across files (`dist/search.js`, `dist/search-dedup.js`). Measured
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
process: `NOX_DB_PATH`, `OPENCLAW_WORKSPACE`, `NOX_TOP_K_EXPAND`, `NOX_EVAL_MODE`, and, required unset,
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
every search call in the full run. A failed S gate stops before the full run. A failed Q or C gate
in the full run either rebuilds that question's store from the arm input (G3, at most once) or
aborts the run (all others).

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
  question id, `has_answer` or any field outside the allow-list; every indexed text equals its
  manifest text (or, for nox-mem, its prepared form, G3). Fixture tests before the smoke: (i)
  changing session ids, flags and indices of a toy file while keeping texts and dates leaves the
  arm input byte-identical; (ii) a toy turn containing `answer_start` passes; (iii) a session id
  injected into a payload fails.
- **G5 (C). Output integrity.** Exactly one scored list per question and arm; the query equals the
  source text; every returned unit is unique in the list, has a finite score and maps through the
  arm's own unit map to a session key of the same question; unit id and session key are both kept.
  A mapping error aborts; it is never turned into an empty list. A fixture swaps two sessions of the
  same question in the unit map and must fail.
- **G6 (Q, C). Search changes nothing that ranks.** Stores are snapshotted only after the writing
  client is closed: nox-mem with `PRAGMA wal_checkpoint(TRUNCATE)` and the SQLite backup API,
  Qdrant by copying the whole closed directory; the snapshot's logical identity (unit ids, texts,
  vector values' sha256, sparse vectors, FTS row counts, ranking-relevant columns such as
  `access_count`, `last_accessed_at`, `pain`, `importance`) equals the original before any search
  and is unchanged after it. nox-mem appends to `search_telemetry`, which no ranking reads:
  declared. Per call, recorded: wall clock, every attempt, the query vector (values, not only a
  hash), and for N-3.11.2 every expansion attempt and variant.
- **G7 (S). Over-limit input.** Characters are a proxy; the provider limit is in tokens (2,048 for
  `gemini-embedding-001`). Every unit sent to an embedder is measured in characters before and
  after the client's preparation, and in tokens with the provider's `countTokens` where available.
  The smoke sends, per embedder path, one text over 2,048 tokens and two texts with the same first
  2,048 tokens and different suffixes, and classifies the provider's behaviour as *error*,
  *truncate* (identical vectors) or *unknown*. Accepted truncations, enumerated: N-core's own
  2,000-character cut; M0 turns over 2,048 tokens if the provider truncates (count reported).
  *Error* or *unknown* on M0 turns over the limit stops the run for the owner's decision; any other
  truncation fails the smoke.
- **G8. Behaviour.** (S) M0: on a diagnostic query with a known rare term,
  `search(..., explain=True)` shows a positive BM25 contribution on a dense candidate, and M0-off
  shows none. (S) nox-mem: on a diagnostic query whose AND form has no FTS hit and whose OR form
  has one, the original-query FTS leg (instrumented separately from variants) returns it in 3.11.3
  and not in 3.11.2; on that query (≥3 words, below which 3.11.2 skips expansion) 3.11.3 makes zero
  expansion attempts and 3.11.2 one. In the full run, expansion attempts per call are recorded for
  both versions; any attempt by 3.11.3 aborts. (C) Leg health,
  instrumented where the legs run: nox-mem's dense leg (its errors and query-embedding timeouts fall
  back to FTS silently), Mem0's `keyword_search` (its errors return `None`), N-core's FTS and dense
  legs (each caught and skipped by the adapter). Each call records per leg *ok*, *zero matches* or
  *fell back / error*; *fell back / error* makes the attempt a technical failure. Exceptions,
  by design: M0-off's lexical leg is off (patched to `None`) and is recorded as *off*, not as a
  failure; a failed expansion call in N-3.11.2 makes the package search without variants, as
  shipped, and is recorded and its rate reported, not counted as a technical failure.
- **G9 (S, C). Cost.** One budget for smoke, retries, expansion and searches. Projection: tokens
  per question and arm measured on the 13 smoke questions, scaled by haystack characters to the
  500, plus 30%. If it exceeds **US$ 30**, stop and ask the owner; N-core is dropped first (this
  cancels Q4 only), then M0-off (cancels Q3). The running cap reserves, before each question and
  arm, its projected cost times 1.5 including retries, reconciles the actual cost after, and stops
  dispatching when reservations would cross the ceiling. Disk and duration per question recorded.
  Estimate at list price (US$ 0.15 per million embedding tokens, 4 characters per token): N-3.11.3
  ~US$ 9.3, M0 ~US$ 9.2, N-core ~US$ 1.8, queries and expansion under US$ 1; ~US$ 20, ~US$ 26
  with the margin.

**Execution states**, per question and arm: *valid* (the call returned with every leg *ok* or
*zero matches*; an empty list is valid and scores zero, counted as empty); *technical failure* (an
attempt errored, timed out at 120 s, or had a leg *fell back / error*; up to three attempts with 10
s and 60 s waits, each in a fresh process on the same snapshot; if none is valid, it scores zero
and is counted); *not executed* (a gate abort or the cap stopped the run before it). Only one list
per question and arm is ever scored: the first valid attempt. A provider outage longer than the
retry window pauses the run; after the owner is told, it resumes from the first question not
yet attempted, and no question already scored is run again. A question still not executed when
the run ends is *not executed* in the final state. If any question is not executed for N-3.11.3 or M0, the interruption is
reported and no primary decision is made; an interruption confined to exploratory arms cancels
only their contrasts.

## 5. Outcomes and analysis (frozen before the first scored call)

A new scorer is written for this study and committed to `main` with tests before the first scored
call; its commit is added here by a follow-up change that touches nothing else, and it is the only
code that produces reported numbers. It is not an adaptation of `rc5/analyze.py` (whose `primary`
means the native top 10 and whose dictionaries let a duplicated id overwrite another). Its tests
include: native and session views with known, different values; a duplicated question (rejected);
a population or gold mismatch (rejected); several units of one session in a list.

- **Primary score: nDCG@10, session view.** Map each unit of the arm's scored list to its session
  key, keep the first occurrence of each session in the returned order (ties in rounded scores keep
  the returned order), take the first 10, score binary nDCG@10 against the gold sessions (ideal DCG
  over min(|gold|, 10)). Fewer than 10 sessions: missing positions gain zero.
- **Primary contrast:** N-3.11.3 − M0, paired by question, all 500 questions.
- **Interval.** Differences in ascending `question_id` order (Python string order);
  `rng = numpy.random.default_rng(42)`; `idx = rng.integers(0, 500, size=(10000, 500))`; means of
  each row; 95% interval = `numpy.percentile(means, [2.5, 97.5], method="linear")`. The decision
  uses unrounded values. The interval describes resampling of questions under §1 and does not
  include the version selection, provider drift or the stochastic expansion of 3.11.2.
- **Decision rule.** Direction: nox-mem 3.11.3 ranks the evidence higher only if the whole interval
  is above zero, lower only if below zero; otherwise "no difference shown", never equivalence.
  **Practical importance, 0.03 nDCG@10** (owner): a difference is called practically important
  only if the lower bound exceeds +0.03 (or the upper bound is below −0.03); an interval that
  excludes zero but crosses ±0.03 is "a difference, of uncertain practical importance"; an interval
  that includes zero is described by where its bounds fall relative to ±0.03, without claiming
  equivalence. Expected half-width at n = 500 for a paired standard deviation of 0.20 / 0.30 /
  0.40: ±0.018 / ±0.026 / ±0.035.
- **Denominator.** All 500 questions; technical failures score zero; failure rates are reported per
  arm with the paired difference. Sensitivity: the complete-pair intersection of each contrast.
- **Exploratory contrasts** Q2-Q5, same interval, unadjusted: N-3.11.3 − N-3.11.2, M0 − M0-off,
  N-3.11.3 − N-core, N-3.11.3 − B-sess, M0 − B-sess.
- **Sensitivities**, identical for every arm: (a) native view: the first 10 units of the same list,
  a repeated session gaining zero at its repeated position, no re-fill (a prefix of the
  maximum-depth call, not the behaviour of a `k=10` call); (b) the 470 questions without the
  abstention suffix; (c) family resampling: base ids (`question_id` without `_abs`) are resampled,
  each drawn family contributes all its questions, and the mean is over questions; (d) Hit@10 (any
  gold session in the first 10 sessions) and Recall@10 (share of gold sessions in the first 10);
  (e) the primary by question type, descriptive.
- **Diagnostics** (not outcomes), per arm: units requested and returned, distinct sessions in the
  list, share of questions reaching 10 sessions, rank of the first gold session, units per session,
  share of gold sessions anywhere in the list, leg states per call.

## 6. Reporting and preservation

Reported whatever the outcome: a win, a loss, no difference shown, or a run stopped by a gate or by
the cap. Each sentence names the arm it rests on. M0 is always named "Mem0 2.0.10 raw turns
(`infer=False`, hybrid)", never "Mem0"; every report carries the post-selection paragraph of §1.

Preserved outside git, two copies, sha256 in `MANIFESTO-LASTRO.json`: the arm input and scorer
table; every attempt of every call (rank, unit id, session key, score, requested and returned
depth, leg states); unit → session → turn maps; query vectors and expansion variants; the effective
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

## 10. Amendments

(none)
