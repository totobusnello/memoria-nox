# Protocol: nox-mem 3.11.3 against Mem0 2.0.10 (raw turns) on LongMemEval_S, one store per question

Status: **DRAFT v0, 2026-12-05. Not approved. Nothing has been run.** Design decisions taken by the
owner on 2026-12-05 at ~10:25 BRT (M0 ingests turn by turn; session view is the primary score; arms
3.11.3, 3.11.2, M0, M0-off, N-core; spend cap US$ 30). The study itself was chosen by the owner on
2026-12-02 at 23:36 BRT ("1-a"). Voices review this draft before approval, as for protocol v2
(`paper/publication/ipm/protocol-mem0-default-2026-11-29.md`). Frozen on `main` before the first
scored call; any later change is a dated amendment at the end of this file.

## 1. Question

Q1 (primary). On LongMemEval_S, where every question comes with its own haystack of ~48 sessions
of which ~2 hold the evidence, does nox-mem 3.11.3 (the released package, its own ingest and its
default search) rank the evidence sessions differently from Mem0 2.0.10 storing the raw turns
(`infer=False`) and searching with its hybrid BM25 + dense path, embedder matched?

Secondary, reported beside Q1 and labelled exploratory:

- Q2. 3.11.3 − 3.11.2: does the 3.11.3 search fix (OR in the lexical query, query expansion off),
  chosen on rc5 and checked out of sample on the synthetic PT-BR corpus (#790), carry over to a
  haystack with distractors?
- Q3. M0 − M0-off: what does Mem0's BM25 add on raw turns?
- Q4. 3.11.3 − N-core: the released package against the harness adapter behind the published
  Paper 1 numbers.

## 2. Data

- LongMemEval, `longmemeval_s_cleaned.json` from `xiaowu0162/longmemeval-cleaned` at revision
  `98d7416c24c778c2fee6e6f3006e7a073259d48f` (the pin of `lib/corpus_loader.py`), 277,383,467 bytes,
  sha256 `d6f21ea9d60a0d56f34a05b609c79c88a451d2ae03597821ea3d5a9678c3a442` (downloaded
  2026-12-05). The run host downloads it again and must match this sha256, or the run stops.
- Measured on that file (2026-12-05): 500 questions (multi-session 133, temporal-reasoning 133,
  knowledge-update 78, single-session-user 70, single-session-assistant 56,
  single-session-preference 30; 30 abstention questions `*_abs`). Unique sessions per question:
  median 48, range 38-62, 23,854 in all (18,464 distinct texts). 13 sessions repeat inside their
  own question's haystack; each is kept once, first occurrence wins (the May fix,
  `paper/publication/results/longmemeval-scleaned-fix-notes.md`). Gold sessions per question:
  median 2, max 6; every gold session is in its question's haystack.
- Unit of identity: `qid::sid`. A bare session id is not unique across questions (the oracle cache
  already has 8 collisions), so every stored unit, every result and every gold label carries the
  question id.
- Gold: `answer_session_ids` of the question, deduplicated, as `qid::sid`. Binary relevance.
- **No identifier in the indexed text.** Session ids in this file name the label: all 948 gold
  sessions are `answer_*` and no distractor is (distractors are `sharegpt_*`, `ultrachat_*` or hex). The current
  loader writes `[session_id=<sid> date=<date>]` into the text (`lib/corpus_loader.py`, LongMemEval
  branch), harmless on `oracle` where nearly every session is gold, a label leak here for both BM25
  and the embedder. In this study the text any system indexes starts with `[date=<haystack date>]`
  and carries no session id; file names, store keys and metadata use an opaque per-question index
  (`qid::<n>`), mapped back to `qid::sid` only by the scorer. A gate checks that no indexed text
  contains `answer_` or a session id of its question (G4).
- Text of a session: the date line, then one line per turn, `role: content`, newlines inside a
  turn replaced by spaces (as the loader does). M0 receives the same turns as messages; each turn's
  content is prefixed with the same `[date=...]` line so that every system sees the date.
- Query: the question text only, without `question_date`, identical in every arm.
- Ingest order: the haystack order of the file, first occurrence of each session.

**Contamination, declared.** The 3.11.3 fix was chosen while looking at rc5 results whose
LongMemEval part used the same 500 questions in the `oracle` split (evidence sessions only, median
2 per question). What is new here is the haystack: ~46 distractor sessions per question that the
fix never saw. Q2 is therefore not an out-of-sample test of the fix on new questions; #790 was.

## 3. Arms

Every arm gets **one isolated store per question**, holding exactly that question's unique
sessions, and searches only that store. No arm shares lexical statistics or vectors across
questions. For Mem0 this rules out a shared collection filtered by `user_id`: mem0 2.0.10 creates
the Qdrant collection with a `bm25` sparse vector using `Modifier.IDF`
(`mem0/vector_stores/qdrant.py`, collection creation), so IDF is computed over the whole collection.

| arm | system and path | ingest unit | search |
|---|---|---|---|
| **N-3.11.3** | `nox-mem@3.11.3` from npm, one process and one `NOX_DB_PATH` per question (the package's `getDb()` is a per-process singleton); `ingestFile()` on one Markdown file per session | the session; the package splits it into chunks of at most 4,000 characters (`MAX_CHUNK_CHARS`, `dist/ingest.js`) and embeds every chunk | `searchHybrid()` as shipped (OR lexical query, expansion off, boosts, diversity filter), called with `trackAccess=false` as in rc5 (the default would increment `access_count` and feed the next search); KG path off, declared |
| **N-3.11.2** | `nox-mem@3.11.2`, search only, over the N-3.11.3 store of the same question | none (see gate G2) | `searchHybrid()` of 3.11.2 (AND lexical query, expansion on) |
| **M0** | `mem0ai==2.0.10`, Qdrant local, one collection per question, `infer=False` | the turn: `add(messages=<the session's turns>, infer=False)`, which writes one memory per non-system turn (`mem0/memory/main.py:831-864`), metadata `qid::sid` and turn index | `search()`, hybrid (BM25 on, mem0's default with Qdrant), `threshold=0.0` |
| **M0-off** | the M0 store, no re-ingest | none | dense only: `keyword_search` patched to return `None`, mem0's own fallback (as protocol v2) |
| **N-core** | harness adapter `adapters/nox_mem.py` (`hybrid` mode), one database per question | the session, one chunk; the dense vector embeds the first 2,000 characters (`chunk.text[:2000]`), BM25 indexes the whole text | the adapter's own RRF, as rc4/rc5 |

Embedder in every arm: `gemini-embedding-001`, 3,072 dimensions. Expansion LLM of N-3.11.2: the
package default (`gemini-2.5-flash-lite`).

Departures from each system's documented default, stated in every report: Mem0 runs with the
Gemini embedder (default OpenAI), `threshold=0.0` (default 0.1), `infer=False` (default `True`), and
`top_k=50` at search (default 20, see §5). nox-mem runs with KG off and one store per question.
N-core truncates the dense input to 2,000 characters by its own code; with LongMemEval_S sessions
(median 10,507 characters) its dense side sees about a fifth of a typical session. This is how the
adapter was built and is reported as such, not fixed.

## 4. Gates before the full run (smoke; not scored)

The smoke runs on 13 questions fixed by rule before any call: two per question type, drawn with
`random.Random(42)` from the sorted question ids of each type, plus the question with the most
characters in its haystack. Its retrieval scores are not computed. Each gate must pass or the run
stops; G1, G3, G5 and G6 are also checked on every question of the full run, which aborts at the
first failure.

- **G1. Effective configuration**, read back from the live objects in each process and written to
  each output's meta: package version and sha256 of every file of the package (`npm ls --all`),
  `pip freeze`, embedder model and dimension, the remote model id returned by the provider,
  Qdrant collection name, presence of the `bm25` sparse slot and its `IDF` modifier, the commit of
  this repository.
- **G2. Same ingest for 3.11.2 and 3.11.3.** Every file of the two packages is hashed; the only
  files allowed to differ are `dist/search.js`, `dist/search-expansion.js` and
  `dist/api-server.js` (measured 2026-12-05 on `dist/*.js` and `dist/lib/*.js`; the gate covers the
  whole tree, dependencies included). If any other file differs, N-3.11.2 does not reuse the
  N-3.11.3 store, and the owner is asked before it gets its own ingest.
- **G3. Accounting per question and arm**, from the store and logs, not from adapter counters.
  N-3.11.3: every session file yields ≥1 chunk and `embedded_chunks == chunks`. M0: memories ==
  non-system turns with non-empty content, every memory has a vector. N-core: vectors == chunks
  (the adapter skips a vector silently on an embedding error, so this is counted, not trusted).
  Any shortfall aborts.
- **G4. Isolation and no leak**: each store holds exactly the question's unique sessions (count
  and the set of opaque keys), and nothing from another question; no indexed text contains
  `answer_` or any session id of the file.
- **G5. Mapping**: every returned unit maps to a `qid::sid` of the same question, with no fallback
  to a store-internal id.
- **G6. Search changes nothing that ranks**: count and sha256 of the sorted unit ids, and for
  nox-mem the sha256 of `chunks` (id, text, `access_count`, `last_accessed_at`) and of the vector
  map, are equal before and after search. nox-mem still appends rows to `search_telemetry`, which
  no ranking reads; that is declared, not gated. Because N-3.11.2 searches the N-3.11.3 store, the
  two searches run on byte-identical ranking state in either order.
- **G7. Over-limit input**: one smoke call per embedder path with a text over 2,048 tokens records
  whether the provider errors or truncates; the share of M0 turns and N-3.11.3 chunks over the
  limit is reported (measured on the file: 178 of 246,595 turns exceed 8,192 characters).
- **G8. Cost**: tokens per question and arm, projected to 500 questions with a 30% margin. If the
  projection for all arms exceeds **US$ 30**, stop and ask the owner (N-core is the first arm to
  drop, then M0-off). A running spend cap aborts the full run at the same ceiling. Estimate from
  the file at list price (US$ 0.15 per million embedding tokens, 4 characters per token, no cache):
  N-3.11.3 ~US$ 9.3, M0 ~US$ 9.2, N-core ~US$ 1.8, queries and 3.11.2 expansion under US$ 1;
  about US$ 20, US$ 26 with the margin.

## 5. Outcomes and analysis (frozen before the first scored call)

The analysis script is committed to `main` before the first scored call, and its commit is added
here by a follow-up change that touches nothing else; it is the only code that produces reported
numbers.

- **Retrieval depth.** Every arm returns its top 50 units for each question.
- **Primary score: nDCG@10, session view.** Map each returned unit to its `qid::sid`, keep the first
  occurrence of each session in rank order, take the first 10 sessions, and score binary nDCG@10
  against the gold sessions (ideal DCG over min(|gold|, 10)). Identical for every arm. This view is
  primary because the arms return units of different size (chunk, turn, session) and the gold is
  the session.
- **Primary contrast:** N-3.11.3 − M0, paired by question, over all 500 questions.
- **Interval and decision rule.** Bootstrap over questions (each question is its own cluster),
  10,000 resamples, seed 42, 95% percentile interval of the mean difference. An interval that
  excludes zero is reported as a difference in that direction; one that includes zero is reported
  as "no difference shown", never as equivalence.
- **Denominator.** All 500 questions in every arm. A technical failure (error, timeout, no result)
  scores zero, and the count of failures per arm is reported. Sensitivity: excluding them.
- **Secondary contrasts** (Q2-Q4), same interval, unadjusted, labelled exploratory:
  N-3.11.3 − N-3.11.2, M0 − M0-off, N-3.11.3 − N-core.
- **Sensitivities**, reported beside the primary, applied identically to every arm: (a) native
  view: the arm's own top 10 units, a repeated session counted once, no re-fill; (b) the 470
  questions without the abstention suffix; (c) Recall@10 (any gold session in the top 10) in the
  session view; (d) the primary by question type (descriptive, no intervals per type below 50
  questions).
- **Diagnostics** (not outcomes): distinct sessions in the top 10 of the native view, rank of the
  first gold session, units per session, and for M0 the share of gold sessions with at least one
  turn in the top 50.

## 6. Reporting and preservation

Reported whatever the outcome: a win, a loss, no difference shown, or a run stopped by a gate or
by the cost cap. Each sentence names the arm it rests on. The study is not reported as a
comparison with "Mem0" without the qualifier "raw turns, `infer=False`".

Preserved outside git, in two copies, with sha256 in `MANIFESTO-LASTRO.json`: per-question outputs
of every arm (top 50 with scores), the effective configuration, ingest logs, and the 500 stores of
each ingesting arm, so that rankings can be recomputed, not only verified.

Run on the research host inside tmux, keys from the owner's environment, never in a file. The
`--qid` drivers, the LongMemEval_S corpus builder and the gates are new code; each is committed to
`main`, with tests, before the smoke.

## 7. Code to write before the smoke

1. Corpus builder: `s_cleaned` → one JSONL record per unique `qid::sid` with turns, plus the gold
   file; refuses a file whose sha256 differs from §2.
2. N-prod driver with `--qid`: one process and one store per question; search writes top 50.
3. M0 driver with `--qid`: one Qdrant collection per question, ingest by turns, per-turn metadata.
4. N-core driver with `--qid`: one database per question through the adapter's own ingest.
5. Gates G1-G8 as code, with the full-run abort of G1, G3, G5, G6.
6. Analysis script for §5.

## Amendments

(none)
