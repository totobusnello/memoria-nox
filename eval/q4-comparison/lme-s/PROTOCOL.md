# Protocol: nox-mem 3.11.3 against Mem0 2.0.10 (raw turns) on LongMemEval_S, one store per question

Status: **DRAFT v1, 2026-12-05. Not approved. Nothing has been run.** v0 (same day, in git history)
was challenged by two voices, Codex ("approve after changes") and Kimi ("redesign"); opinions and
receipts kept outside the repository (`~/Backups/prereg-lme-s-2026-12-05/voices-v0/`). Every change
from v0 answers one of their points; the list is in §9. Owner's decisions: the study ("1-a",
2026-12-02 23:36 BRT); turn-level M0, session-view primary, arms, US$ 30 cap (2026-12-05 ~10:25);
Q1 kept as the pre-specified primary with a post-selection label, full-ranking depth, and the
lexical session baseline (2026-12-05 ~10:55). Frozen on `main` before the first scored call; any
later change is a dated amendment in §10.

## 1. Questions and what they can support

**Q1 (primary, pre-specified, post-selection).** On LongMemEval_S, with one isolated store per
question and each system ranking its whole store, does nox-mem 3.11.3 (released package, its own
ingest, its default search) place the annotated evidence sessions higher than a raw-turn hybrid
retrieval configuration built with Mem0 2.0.10 (`infer=False`, Qdrant BM25 + dense)?

Q1 compares two complete retrieval configurations: unit of writing, text preparation, embedder call
and search all belong to the result. It does not attribute a difference to the search engine alone,
it does not compare nox-mem with Mem0 as a product (Mem0's fact extraction is off), and it scores
locating the annotated session, not whether the retrieved text suffices to answer.

**Post-selection.** nox-mem 3.11.3 was chosen after a sequence of configurations was scored on rc5,
whose LongMemEval part used these same 500 questions (oracle split: evidence sessions only, median
2 per question). The distractor haystack is new; the questions, their vocabulary and their evidence
sessions are not. Q1's interval is therefore conditional on that prior choice and does not support
a claim about new questions. The out-of-sample check of the fix is #790 (synthetic PT-BR corpus,
its own population). No fraction of these 500 is held out, since none is independent of the choice.

Exploratory, reported beside Q1, unadjusted:

- **Q2.** N-3.11.3 − N-3.11.2: does the 3.11.3 search change (OR lexical query, expansion off)
  carry over to a haystack with distractors? (Same post-selection caveat.)
- **Q3.** M0 − M0-off: what Mem0's BM25 adds on raw turns.
- **Q4.** N-3.11.3 − N-core: the released package against the harness adapter behind the published
  Paper 1 numbers; the difference aggregates representation, truncation and search.
- **Q5.** Each arm − B-sess: does either pipeline beat plain lexical search over whole sessions?

## 2. Data, and what each system is allowed to see

- LongMemEval `longmemeval_s_cleaned.json`, `xiaowu0162/longmemeval-cleaned` at revision
  `98d7416c24c778c2fee6e6f3006e7a073259d48f`, 277,383,467 bytes, sha256
  `d6f21ea9d60a0d56f34a05b609c79c88a451d2ae03597821ea3d5a9678c3a442`. The run host downloads it and
  must match, or nothing starts (G0).
- Measured on that file (2026-12-05): 500 questions (multi-session 133, temporal-reasoning 133,
  knowledge-update 78, single-session-user 70, single-session-assistant 56,
  single-session-preference 30; 30 abstention questions `*_abs`, 29 of which share their base id
  with another question). Unique sessions per question: median 48 (38-62), 23,854 in all (18,464
  distinct texts); 13 sessions repeat inside their own question's haystack and are kept once, first
  occurrence (the May fix, `paper/publication/results/longmemeval-scleaned-fix-notes.md`). Gold
  sessions per question: median 2, max 6, all in the haystack. Non-system turns: 246,595.
- **Two perfect labels in the file, both kept away from every arm.** All 948 gold sessions have an
  id `answer_*` and no distractor does; all 948 gold sessions have at least one turn with the key
  `has_answer` and none of the 22,906 distractors does. The existing loader also emits
  `session_id`, `is_answer_session`, `haystack_index` and `day` (`lib/corpus_loader.py`).
- **Blind input by construction.** A builder reads the file once and writes two separate things:
  1. the *arm input*, built by allow-list: for each question, its sessions with only the date and,
     per turn, only `role` and `content` (non-empty, non-system); each session gets a key drawn
     from `random.Random(42)` that is independent of `qid`, `sid`, gold and haystack position;
     sessions are written in an order permuted by the same seeded generator (turn order inside a
     session is preserved); the same permutation and keys serve every arm;
  2. the *scorer table*: key → `qid::sid`, gold, question type, base id. Only the scorer reads it;
     no arm process can open it (separate directory, not passed to drivers).
- Text of a session, for nox-mem, N-core and B-sess: `[date=<haystack date>]`, then one line per
  turn, `role: content`, newlines inside a turn replaced by spaces. M0 receives the same turns as a
  message list; each turn's content is prefixed with the same `[date=...]` (the date reaches every
  system; in M0 it repeats once per turn, which changes term frequency and is part of M0's
  representation, declared). `question_date` is not given to any system: questions relative to
  "now" are harder for all arms alike, declared.
- File names, store paths and metadata use only the opaque keys. nox-mem derives `source_date` from
  the path; with neutral names every file gets the ingest day, so recency is uniform (read back,
  G1).
- Query: the question text only, identical in every arm.

## 3. Arms

Every arm gets **one isolated store per question**, holding exactly that question's unique
sessions, and searches only that store: no lexical statistic and no vector is shared across
questions (mem0 2.0.10 creates its Qdrant `bm25` sparse vector with `Modifier.IDF`, computed over
the collection, so a shared collection filtered by `user_id` would not isolate).

**Depth: full ranking.** Each arm is called **once per question** with a depth equal to the number
of units in that question's store, so every arm ranks its whole haystack and every session can
appear. All views of §5 are derived from that single list. The requested depth changes internal
candidate pools (nox-mem fetches 2× the limit per FTS variant and 4× by KNN; Mem0 fetches
max(4k, 60) dense candidates); that is part of the configuration and is declared.

| arm | system and path | ingest unit | search |
|---|---|---|---|
| **N-3.11.3** | `nox-mem@3.11.3` from npm, one process and one `NOX_DB_PATH` per question (`getDb()` is a per-process singleton); `ingestFile()` on one Markdown file per session | the session; the package splits it into chunks of ≤4,000 characters (`MAX_CHUNK_CHARS`) and embeds up to 20 chunks per file inline (`INLINE_EMBED_CAP`); stopping at an embedding error is caught by G3 | one `searchHybrid(question, n_units, false, undefined, {surface: "eval"})`: as shipped (OR lexical query, expansion off, boosts, diversity filter), `trackAccess=false` as in rc5; KG path off |
| **N-3.11.2** | `nox-mem@3.11.2`, search only, over a byte copy of the N-3.11.3 store of the same question | none (G2) | same call with 3.11.2 (AND lexical query, expansion on, `gemini-2.5-flash-lite`); expansion variants recorded |
| **M0** | `mem0ai==2.0.10`, `fastembed` pinned, Qdrant local, one collection per question | the turn: one `add(messages=<the session's sanitised turns>, infer=False)` per session, which writes one memory per turn (`mem0/memory/main.py:831-864`); metadata = opaque session key only; the driver records outside the store `memory_uuid → key, turn index, content sha256` from the returned records | one `search(question, top_k=n_memories, threshold=0.0)`, hybrid (BM25 on) |
| **M0-off** | a byte copy of the M0 store, no re-ingest | none | same call with `keyword_search` patched to return `None` (mem0's own fallback, as protocol v2) |
| **N-core** | harness adapter `adapters/nox_mem.py` (`hybrid`), one database per question | the session, one chunk; dense side embeds `chunk.text[:2000]` (adapter's own code), BM25 indexes the whole text | adapter's own RRF with per-leg fetch depth set to the number of sessions |
| **B-sess** | SQLite FTS5 (`unicode61`, default `bm25()`), in memory, one table per question; no model call | the session text above | OR of the question's distinct tokens of ≥2 characters, ranked by `bm25()`, all sessions |

**Embedder.** Model and nominal dimension are matched (`gemini-embedding-001`, 3,072). Each package
keeps its own text preparation and call parameters: nox-mem sends `RETRIEVAL_DOCUMENT` /
`RETRIEVAL_QUERY`; Mem0's Gemini client replaces newlines by spaces and sends no task type. Not
"the same embedder", declared.

**Departures from defaults**, stated in every report: Mem0 with the Gemini embedder (default
OpenAI), `threshold=0.0` (default 0.1), `infer=False` (default `True`), `top_k` = store size
(default 20). nox-mem with KG off, `trackAccess=false`, limit = store size. N-core truncates its
dense input at 2,000 characters (LongMemEval_S sessions: median 10,507), as built, not fixed.

## 4. Gates

The smoke runs on 13 questions fixed by rule before any call: two per question type, drawn with
`random.Random(42)` from the sorted ids of each type, plus the question with the most characters.
Its retrieval scores are not computed. Each gate must pass or the run stops. **G0, G3, G4, G5 and
G6 are also checked on every question of the full run**, which aborts at the first failure; a
question's store that fails is rebuilt from the arm input, never resumed.

- **G0. Data**: sha256 of the file as in §2; the arm input and scorer table are rebuilt on the run
  host and their sha256 match those committed with the builder.
- **G1. Effective configuration**, read back from the live objects and written to each output's
  meta: sha256 of every file of each installed package (a file inventory, not `npm ls`, which is
  also kept), `pip freeze` with `fastembed`, embedder model and dimension, the remote model id
  returned by the provider, Qdrant collection, `bm25` slot and `IDF` modifier, distinct
  `source_date` values in each nox-mem store (expected: one), this repository's commit.
- **G2. 3.11.2 may reuse the 3.11.3 store.** (a) Artifact: every file of the two packages and their
  dependency trees is hashed; differences are allowed only in `dist/search.js`,
  `dist/search-expansion.js`, `dist/api-server.js` and the `version` field of `package.json`
  (measured 2026-12-05 on `dist/`: only the three files differ). (b) Store: a byte copy of one
  smoke store opened by 3.11.2 has the same `user_version`, schema and row counts, and a fixture
  file ingested by both packages yields identical chunk texts. If either fails, N-3.11.2 does not
  reuse the store and the owner is asked before it gets its own ingest.
- **G3. Content, not counts.** N-3.11.3: the chunks of each file, whitespace-normalised and
  concatenated, equal the file text; every chunk has one vector, dimension 3,072, finite. M0: the
  multiset of (key, turn index, content sha256) in the store equals the arm input; every memory has
  one finite 3,072-d vector. N-core: one row and one vector per session. Any shortfall aborts.
- **G4. Blindness and isolation, on all 500 questions.** Each store holds exactly its question's
  keys. No indexed text, file name, path, metadata, Qdrant payload, filter or argument sent to an
  embedder contains `answer_`, `has_answer`, any session id or question id of the file. A fixture
  test runs before the smoke: replacing the session ids, flags and indices of a toy file while
  keeping texts and dates leaves the arm input byte-identical.
- **G5. Output integrity.** Exactly one output per question and arm; no duplicate question; the
  query equals the source text; every returned unit maps to a key of the same question (a mapping
  error aborts, it is never turned into an empty list); unit id and session key are both kept.
- **G6. Search changes nothing that ranks.** Each search runs on a byte copy of the post-ingest
  store; sha256 of the ranking state (nox-mem `chunks` with `access_count` and
  `last_accessed_at`, the vector map; Qdrant point ids and payloads) is equal before and after.
  nox-mem appends to `search_telemetry`, which no ranking reads: declared. Recorded per search: the
  wall clock, the query vector's sha256, and for N-3.11.2 the expansion variants.
- **G7. Over-limit input.** Every unit sent to an embedder is measured before the call (characters
  and, where the provider exposes it, tokens). The smoke sends one text over 2,048 tokens per
  embedder path and two texts with the same prefix and different suffixes; it records whether the
  provider errors or truncates. Pre-declared truncation: N-core at 2,000 characters by its own
  code. M0 turns over the provider limit (178 of 246,595 exceed 8,192 characters) are counted and
  reported; if the provider errors on them instead of truncating, the run stops and the owner
  decides before the full run. Any other truncation fails the smoke.
- **G8. Behaviour, not configuration.** (a) M0: on a diagnostic query with a known rare term,
  `search(..., explain=True)` shows a positive BM25 contribution on a dense candidate, and M0-off
  shows none (the protocol v2 canary; a `keyword_search()` hit alone does not count). (b) nox-mem:
  a diagnostic query whose AND form has no FTS hit and whose OR form has one returns that hit in
  3.11.3 and not by FTS in 3.11.2; the expansion LLM is called zero times by 3.11.3 and once per
  query by 3.11.2. (c) N-core: every query logs success of both legs; a leg that fell back (the
  adapter catches FTS and dense errors and continues) makes that query a technical failure.
- **G9. Cost.** Smoke, retries, expansion and searches count against one budget; tokens per
  question and arm are projected to 500 with a 30% margin. If the projection exceeds **US$ 30**,
  stop and ask the owner; N-core is dropped first (M0-off shares M0's ingest and saves nothing).
  The running cap reserves each question's projected cost before dispatching it and aborts at the
  ceiling. Disk and duration per question are recorded. Estimate at list price (US$ 0.15 per
  million embedding tokens, 4 characters per token): N-3.11.3 ~US$ 9.3, M0 ~US$ 9.2, N-core
  ~US$ 1.8, queries and expansion under US$ 1; about US$ 20, US$ 26 with the margin.

**Execution states**, fixed per question and arm: *valid* (the call returned; an empty list is
valid and scores zero, counted as empty); *technical failure* (error, or no result after a 120 s
timeout and two retries with backoff; scores zero, counted); *not executed* (a gate or the cap
stopped the run before the question). If any question is not executed, the interruption is
reported and no primary decision is made over the 500.

## 5. Outcomes and analysis (frozen before the first scored call)

A new scorer is written for this study and committed to `main` with tests before the first scored
call; its commit is added here by a follow-up change that touches nothing else, and it is the only
code that produces reported numbers. It is not an adaptation of `rc5/analyze.py`, whose `primary`
field means the native top 10 and whose dictionaries let a duplicated id overwrite another. Its
tests include a fixture where the native view and the session view have known, different values,
a duplicated question (rejected), a population or gold mismatch (rejected), and units of one
session repeated in the list.

- **Primary score: nDCG@10, session view.** Map each unit of the arm's single full list to its
  session key, keep the first occurrence of each session in rank order, take the first 10, score
  binary nDCG@10 against the gold sessions (ideal DCG over min(|gold|, 10)).
- **Primary contrast:** N-3.11.3 − M0, paired by question, all 500 questions.
- **Interval.** The vector of 500 paired differences, in canonical question order, is resampled
  with replacement 10,000 times (`numpy.random.default_rng(42)`); 95% percentile interval of the
  mean; the decision is taken on unrounded values. The interval describes resampling of questions
  under the conditions of §1 and does not include the version selection, provider drift or the
  stochastic expansion of 3.11.2.
- **Decision rule.** nox-mem 3.11.3 is reported as ranking the evidence higher only if the whole
  interval is above zero, lower only if it is below zero; otherwise "no difference shown", never
  equivalence. **Practical importance: 0.03 nDCG@10** (owner, 2026-12-05 10:53 BRT, "pode ser"). Expected
  half-width of the interval at n = 500 for a paired standard deviation of 0.20 / 0.30 / 0.40:
  ±0.018 / ±0.026 / ±0.035.
- **Denominator.** All 500 questions; technical failures score zero and their rate is reported per
  arm with the paired difference of rates. Sensitivity: the same complete-pair intersection for
  both arms of each contrast.
- **Exploratory contrasts** Q2-Q5, same interval, unadjusted: N-3.11.3 − N-3.11.2, M0 − M0-off,
  N-3.11.3 − N-core, N-3.11.3 − B-sess, M0 − B-sess.
- **Sensitivities**, identical for every arm: (a) native view: the first 10 units of the same list,
  a repeated session counted once, no re-fill (a prefix of the full-depth call, not the behaviour of
  a `k=10` call); (b) the 470 questions without the abstention suffix; (c) resampling families
  (a question and its `_abs` twin together); (d) Hit@10 (any gold session in the first 10 sessions)
  and Recall@10 (share of gold sessions in the first 10), as defined in `aggregate.py`; (e) the
  primary by question type, descriptive.
- **Diagnostics** (not outcomes), per arm: units requested and returned, distinct sessions in the
  list, share of questions reaching 10 sessions, rank of the first gold session, units per session,
  and the share of gold sessions present anywhere in the list.

## 6. Reporting and preservation

Reported whatever the outcome: a win, a loss, no difference shown, or a run stopped by a gate or by
the cap. Each sentence names the arm it rests on. M0 is always named "Mem0 2.0.10 raw turns
(`infer=False`, hybrid)", never "Mem0"; every report carries the post-selection paragraph of §1.

Preserved outside git, two copies, sha256 in `MANIFESTO-LASTRO.json`: the arm input and scorer
table, each arm's full list per question (rank, unit id, session key, score, requested and
returned depth), unit → session → turn maps, query vectors' hashes and expansion variants, the
effective configuration, ingest logs, and the stores of each ingesting arm.

Run on the research host inside tmux, keys from the owner's environment, never in a file.

## 7. Code to write before the smoke (each on `main`, with tests)

1. Input builder (§2): arm input + scorer table, allow-list, seeded keys and permutation, G0, and
   the G4 fixture test.
2. N-prod driver `--store-key`: one process and one store per question, single full-depth search,
   copy-before-search, used for 3.11.3 and 3.11.2.
3. M0 driver: one collection per question, sanitised turn lists, external memory map, single
   full-depth search, `explain` canary, M0-off on a copy.
4. N-core driver: one database per question through the adapter's ingest, per-leg logging.
5. B-sess.
6. Gates G0-G9 as code; full-run abort on G0, G3, G4, G5, G6; execution states; running cap.
7. Scorer of §5 with its tests.

## 8. What this study cannot show

That nox-mem retrieves better than Mem0 as a product (extraction off); that either difference holds
on questions not seen while choosing 3.11.3; which component (unit, embedder call, lexical leg,
fusion) causes a difference; answer quality.

## 9. Changes from v0 (each answers a voice)

Label leak closed by construction (`has_answer`, `qid::sid` in M0 metadata, ingest order,
recency, a G4 on all questions); Q1 relabelled post-selection; full-ranking depth with one call per
arm (v0's top-50 units covered ~5 sessions in M0 against up to 50 in N-core); B-sess added; G2
split into artifact and store, with an allowed `version` field; content-level G3; behavioural G8
(BM25 canary restored from v2, OR/expansion, N-core legs); G7 with a failure criterion; output
integrity G5; three execution states and complete pairs; new scorer with tests; "Recall@10 (any
gold)" renamed Hit@10; embedder claim narrowed to model and dimension; practical importance and
expected precision stated.

## 10. Amendments

(none)
