# Protocol: Mem0 near its documented default (IP&M revision, run B)

Status: **draft for the owner's approval; nothing has been run.** Committed to `main` before the
first scored run. Written 2026-11-29 after the divergence audit found that both scored Mem0 runs
departed from Mem0's documented default (`revision-divergences.md`, D3 to D5).

## 1. Question

The manuscript compares nox-mem with Mem0, but both scored Mem0 runs ingested with `infer=False`
(raw passages, no LLM fact extraction), and the matched run stored them in Chroma, where mem0 2.0.10
disables its hybrid BM25 scoring. This run asks how Mem0 scores on the same corpus, queries and
metric **when its own default write and search paths are on**, and separates the two departures.

## 2. Fixed from the matched run (rc4, 2026-06-29), unchanged

- Corpus: `eval/q4-comparison/cache/{locomo,longmemeval}.jsonl` (6,830 documents; sha256 in
  `paper/publication/ipm/data/revision-reanalysis-2026-11-29.json`), ingested in file order,
  one `add()` per document, metadata `{chunk_id, dataset, source}` as in `adapters/mem0.py`.
- Queries and gold: `cache/queries-rc4-all.jsonl`, 2,482 queries; k = 10; scored by `aggregate.py`.
- Namespace: one `user_id` (`q4-eval`) for the whole corpus, both datasets, with no dataset filter at
  search time, as rc4 ran (`output/rc4-run.log:271`; `run_rc4_full.sh:3-5`).
- Embedder: `gemini-embedding-001`, 3072-d, through `lib/all_gemini_config.py`. This is a declared
  departure from Mem0's default embedder (`text-embedding-3-small`), kept so that the embedder stays
  matched to nox-mem as in rc4.
- Search call: `search(query, filters={"user_id": ...}, top_k=10, threshold=0.0)`, as in rc4. The
  `threshold=0.0` (default 0.1) is kept so that no candidate is dropped before scoring; declared.
- mem0ai **2.0.10**, the version rc4 executed; telemetry off (`MEM0_TELEMETRY=False`), ingest and
  search in separate processes, as rc4 needed.
- Install: plain `pip install mem0ai==2.0.10`, **without** the `[nlp]` extra, as rc4 ran: spaCy was
  absent (`output/rc4-run.log:267-268`), so Mem0's query-entity boost was inactive. The boost is an
  optional extra of the package; keeping it off holds this variable fixed across all three arms.
  Declared as a departure from Mem0's full feature set.

## 2b. Code provenance (fixes a gap found in rc4)

The Mem0 adapter at the rc4 commit (`a6e7e4d4`) calls `search(query, user_id=..., limit=k)`, the 0.1.x
signature that 2.0.10 rejects, so the code that produced `output/rc4/mem0.json` was never committed.
For this run, the adapter and every script used are committed to `main` before the first scored call,
and the output meta records the commit sha (resolved, not a placeholder), the installed package
versions (`pip freeze`) and the full search call.

## 3. Arms

| arm | vector store | `infer` | what it isolates |
|---|---|---|---|
| rc4 (existing) | Chroma | False | — (dense only, raw passages) |
| **B0** | Qdrant, local path (Mem0's default store) | False | rc4 → B0: the store, i.e. hybrid BM25 on vs off |
| **B1** | Qdrant, local path | **True** | B0 → B1: LLM fact extraction on vs off |

B1 is Mem0 at its documented default except for the matched embedder and `threshold=0.0`. The LLM
is Mem0's default, read from the 2.0.10 source (`llms/configs.py:7` provider `openai`;
`llms/openai.py:40` model `gpt-5-mini`), with no override of model, temperature or prompts.

How `infer=True` writes, read from mem0ai 2.0.10 `memory/main.py:830-1030`: one LLM extraction
call per `add()`, with up to 10 similar existing memories and up to 10 earlier messages of the
same scope as context; each extracted fact is inserted as a new record carrying a deep copy of
the call's metadata (so `chunk_id` maps every fact to its source document); no UPDATE or DELETE
on this path; a fact whose text hash already exists is skipped; a document that yields no fact
leaves nothing searchable.

## 4. Checks before the full run (smoke, 50 documents; not scored)

The smoke ingests the first 50 corpus documents under B1 and B0 and must show, or the run stops:
1. BM25 active in the Qdrant store: the collection has the `bm25` sparse slot and
   `keyword_search()` returns hits (mem0 falls back to semantic-only **silently**, at debug level,
   when the slot is missing).
2. Every B1 record carries the `chunk_id` of the document whose `add()` created it.
3. Measured tokens and wall time per document, LoCoMo and LongMemEval separately (LongMemEval
   documents are ~100x longer), projected to the full corpus. If the projected cost of B1 exceeds
   **US$ 30**, the run stops and the owner decides.

## 5. Outcomes, reported whatever they are

For B0 and B1, by the same `aggregate.py`: nDCG@10 (primary), R@10, MRR, overall and per dataset,
with the same ±1.96 SE intervals as Table 6, and per category. For B1 also: share of gold documents
with at least one stored fact (coverage), facts per document, documents with zero facts, hash-dedup
skips, LLM errors, tokens and cost. Paired per-query differences B0 − rc4 and B1 − B0 with bootstrap
95% intervals (10,000 resamples, seed 42).

No outcome changes what is reported. The manuscript will state the rc4 number as "Mem0's dense
retrieval over raw passages", B0 and B1 under their own names, and say which comparison supports
which sentence. If B1 scores above nox-mem, the abstract and highlights say so.

## 6. Where and how

The research host (identified by capability, never by name, in versioned files), inside tmux, logs and outputs under `eval/q4-comparison/output/rc5-mem0-default/`
(not versioned; sha256 added to `MANIFESTO-LASTRO.json`). Keys from the owner's environment, never
written to a file in the repository. Code changes limited to `adapters/mem0.py` and
`lib/all_gemini_config.py` reading `MEM0_VECTOR_STORE` and `MEM0_SKIP_LLM_EXTRACTION`, defaults
unchanged so rc4 stays reproducible.

## 7. What this run cannot show

It does not test Mem0 with its default OpenAI embedder, Mem0's graph memory, or other namespaces
(per conversation or per question). The ingestion order is the corpus file order, and with
`infer=True` it affects which facts are deduplicated; it is not varied.
