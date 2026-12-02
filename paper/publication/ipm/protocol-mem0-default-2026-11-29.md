# Protocol v2: Mem0 with its write and search paths on, and nox-mem through its production path

Status: **v2, approved by the owner on 2026-11-29 at 10:06 BRT ("aprovo as sugestoes"), with the
three decisions of §8. Nothing has been run.** Frozen on `main` before the first scored call. v1 (2026-11-29, same file in git history) was challenged by two voices, Codex
and Kimi (opinions kept outside the repository, with receipts); every change below answers one of
their points or an entry of `revision-divergences.md`. Both said the same of v1: rc4 cannot serve
as a causal control, "near default" is the wrong name, and the smoke and the scoring would let
silent failures through.

## 1. Questions

Q1. On the comparison corpus and queries, how does Mem0 2.0.10 rank evidence when its own hybrid
search and its LLM fact extraction are on, with the embedder matched to nox-mem?
Q2. Within that configuration, what does each of the two paths contribute: hybrid BM25 scoring at
search time, and fact extraction at write time?
Q3. How does nox-mem score when run through its production code path (the system of §3), against
the harness's hybrid core that produced the published numbers (D9)?

rc4 (2026-06-29) is **not** a control for any of these: its Mem0 search code was never committed
(D13) and its store differs. It is kept as the historical result it is.

## 2. Fixed in every arm

- Corpus: `eval/q4-comparison/cache/{locomo,longmemeval}.jsonl`, 6,830 documents (sha256 in
  `paper/publication/ipm/data/revision-reanalysis-2026-11-29.json`), in file order.
- Queries and gold: `cache/queries-rc4-all.jsonl`, 2,482 queries, k = 10.
- Embedder: `gemini-embedding-001`, 3072-d, for both systems.
- Every script, adapter and patch used is committed to `main` before the first scored call; each
  output's meta records the resolved commit sha, `pip freeze` / `npm ls`, the effective
  configuration read back from the running objects (credentials removed), and the remote model
  identifier returned by the provider on each call (not only the alias requested).

## 3. Arms

| arm | system and path | write | search | answers |
|---|---|---|---|---|
| **M0-off** | Mem0 2.0.10, Qdrant local | raw passages (`infer=False`) | dense only: Qdrant `keyword_search` disabled by a patch that returns `None`, which is mem0's own fallback | Q2 (reference) |
| **M0** | same store as M0-off, no re-ingest | raw passages | hybrid: BM25 on (mem0 default with Qdrant) | Q2: M0 − M0-off = BM25 effect on raw passages |
| **M1** | Mem0 2.0.10, Qdrant local, new store | LLM fact extraction (`infer=True`), LLM = mem0's default (`openai`, `gpt-5-mini`; `OPENROUTER_API_KEY` must be unset) | hybrid | Q1; M1 − M0 = total effect of turning extraction on (not the "quality of extracted text" alone) |
| **N-core** | nox-mem harness `hybrid` adapter, the code that produced Table 6 (`cache/rc4-nox-hybrid.db`) | as rc4 | as rc4 | reference for Q3 |
| **N-prod** | nox-mem through its production search (`prod` mode: an isolated instance of the released package, its own database, never the production one) | the package's own ingest | the package's default search (query expansion, boosts, diversity filter as shipped); KG path off, as in N-core, declared | Q3: N-prod − N-core |

**Names.** M1 is reported as "Mem0 2.0.10 with LLM extraction and hybrid search, matched embedder",
never as "Mem0 default". Its remaining departures from Mem0's documented default are listed in the
text: Gemini embedder (default OpenAI), `threshold=0.0` (default 0.1), no `[nlp]` extra (query-entity
boost inactive), `top_k=10` (default 20), and one namespace for the whole corpus.

**Namespace.** All arms use one namespace for the whole corpus, as every published run did, and
every system searches the same universe (no dataset filter). This mixes conversations and datasets
in Mem0's write context (the "10 earlier messages" of the scope become the 10 previous corpus
documents). Conclusions are limited to this union-corpus task. A scoped sensitivity (one Mem0
`user_id` per LoCoMo conversation and per LongMemEval question, with the matching search filter
applied to **every** system) is pre-specified on a subset if the owner approves its cost (§8).

**M-default** (decision 1, §8): Mem0 2.0.10 exactly as documented: OpenAI `text-embedding-3-small`,
threshold 0.1, the `[nlp]` extra installed, `infer=True`, Qdrant, default `top_k` cut to the scored
k = 10 only at scoring time. Only this arm may be called "Mem0 default"; it is not paired with
nox-mem's embedder, and it is the first arm dropped if the projected cost exceeds the cap.

**Scoped sensitivity, LoCoMo only** (decision 2, §8): each LoCoMo conversation becomes its own scope
and every system searches only the documents of the query's conversation. Search-only arms (M0-off,
M0, N-core, N-prod) apply the conversation filter at search time on their existing stores; M1 is
re-ingested with one `user_id` per conversation (its write context changes), as **M1-s**. The
contrasts of §6 are repeated on this subset and reported beside the union-corpus ones.

## 4. How mem0 2.0.10 writes with `infer=True` (from the source)

`memory/main.py:830-1030`: one LLM call per `add()`, given up to 10 stored memories similar to the
input and up to 10 earlier messages of the same scope; each extracted fact becomes a new record
with a deep copy of the call's metadata, so `chunk_id` names **the `add()` that created it**, not a
verified source of the fact; no UPDATE or DELETE on this path; a fact whose text hash matches one
of the **10 retrieved memories** or another fact of the same call is skipped (not a global dedup);
if extraction returns nothing, or the LLM call fails, the method returns `[]` without raising and
the document leaves nothing searchable.

## 5. Gates before the full run (smoke; not scored)

The smoke ingests a **pre-chosen, stratified** set: 30 LoCoMo documents from two conversations
(contiguous, so the write context is realistic) and 20 LongMemEval sessions including the five
longest, after a prefix of 100 documents so that the store is not empty. It runs M0/M0-off and M1
into fresh, separate collections **and** separate message histories. It must show, or the run
stops:

1. **Effective configuration**, read back from the live objects in each process: Qdrant (not
   Chroma: `lib/all_gemini_config.py` currently forces Chroma and must be changed), dimension
   3072, embedder, `infer`, and for M1 the model actually called.
2. **BM25 in the scoring path**: on a diagnostic query with a known rare term, M0's `search()`
   gives a positive lexical contribution to a dense candidate, and M0-off gives none; a hit from
   `keyword_search()` alone does not count.
3. **No re-ingest on reopen**: the search process reopens the store, performs no `add()`, and
   finds the same record ids (the adapter's current reingest heuristic compares memory and
   document counts, which never match under `infer=True`; it is replaced by an explicit flag).
4. **End-to-end accounting**: documents attempted = documents with ≥1 record + documents with an
   empty extraction + LLM or parse errors + embedding failures, each counted from logs and the
   store, not from the adapter's `ingested` counter (which counts `[]` as success).
5. **Provenance**: every M1 record carries a corpus `chunk_id`; every search result maps to a
   corpus id, with no fallback to a mem0 UUID.
6. **Cost**: input, output (including reasoning) and embedding tokens per document, by dataset and
   by length decile, projected to the full corpus with a 30% margin. If the projection for all
   arms exceeds **US$ 30**, stop and ask the owner. A running spend cap aborts the full run at the
   same ceiling.

## 6. Outcomes and analysis (frozen before the first scored call)

The analysis script is committed to `main` before the first scored call, and its commit is added
here by a follow-up change that touches nothing else; it is the only code that produces reported
numbers. **Analysis script: `eval/q4-comparison/rc5/analyze.py` at commit `242ee88`** (merged
2026-11-29 as #779, before any scored call; the full ingest started from that commit at 14:14 UTC).

- **Primary**: nDCG@10 as scored today by `aggregate.py` (native top 10, a repeated id counted once,
  no re-fill), per dataset and overall; the overall weights LoCoMo about 80% (1,982 vs 500
  queries), so both datasets are always shown beside it.
- **Denominator**: every eligible query in every arm. A technical failure (error, timeout, no
  result) counts as zero; the count of failures per arm is reported. A sensitivity excludes them.
- **Sensitivity, document view**: fetch the top 50, collapse to the first occurrence of each corpus
  id, re-fill to 10, rescore; applied identically to every arm. Also reported: distinct ids per
  top 10 and repeats.
- **Paired contrasts**, by query id with identical gold: M0 − M0-off, M1 − M0, M1 − N-core,
  N-prod − N-core, M1 − N-prod, and M-default − N-prod (each system at its own documented
  default, embedders not matched; reported as such). Intervals by **cluster bootstrap** (resampling LoCoMo
  conversations and LongMemEval questions within dataset, 10,000 resamples, seed 42), plus
  leave-one-conversation-out for LoCoMo. A difference whose 95% interval includes zero is
  reported as "no difference shown", in both directions.
- **M1 diagnostics**: share of each query's gold documents with at least one record (a coverage
  ceiling on recall), documents with zero facts, facts per document by length, hash-dedup skips
  with the id that won, LLM errors and truncations.
- **Fact-to-source audit**: before the run, a sample of 60 M1 records is fixed by rule (seeded,
  stratified by dataset, including documents at conversation and dataset boundaries); after the
  run, each is checked by reading whether its credited `chunk_id` states the fact. Reported as a
  rate with its interval.

## 7. Reporting and preservation

Reported whatever the outcome: a win, a loss, no difference shown, or a run stopped by the cost
cap. Each sentence in the manuscript names the arm it rests on. Preserved outside git, in two
copies, with sha256 in `MANIFESTO-LASTRO.json`: per-query outputs of every arm, the M1
fact-to-chunk table, ingest logs, the effective configuration, and the stores themselves (so that
the rankings can be recomputed, not only verified).

Run on the research host inside tmux, keys from the owner's environment, never in a file.

## 8. Decisions taken by the owner (2026-11-29, 10:06 BRT)

1. **M-default included** (§3), first to drop under the cost cap.
2. **Scoped sensitivity on LoCoMo only**, per conversation (§3); not on LongMemEval, where one
   scope per question would re-extract the long sessions.
3. **N-prod runs nox-mem 3.11.2** (the current npm release, which anyone can install; the build of
   the 2026 runs cannot be recovered with certainty), **with its KG path off**, as in N-core and
   declared. §3 of the manuscript will describe 3.11.2 and list what changed since June 2026.

## 9. What these runs cannot show

They do not measure answer quality, only evidence retrieval. They condition on one ingestion order
and one realization of the extraction; the order is not varied. They do not test Mem0's graph
memory.

## 10. Amendments (dated; all before the first scored call)

**A1 (2026-11-29, found while preparing the smoke).** In mem0 2.0.10, Qdrant's BM25 needs the
`fastembed` package, which ships in the `[extras]` extra, not in a plain install nor in `[nlp]`;
without it mem0 logs one warning and searches by semantic similarity only. mem0's own README tells
users to install `mem0ai[nlp]` "for enhanced hybrid search with BM25", which does not bring
`fastembed`. To give M0, M1 and M-default the hybrid search this protocol names, `fastembed` is
installed in every Mem0 environment; M-default also gets `[nlp]` and `en_core_web_sm`, as the README
says. Gate 2 must show a non-zero `bm25_score` in `search(..., explain=True)`.

**A2 (2026-11-29, owner's approval 10:17 BRT: "aprovo").** mem0's default LLM is `gpt-5-mini`, but
mem0 2.0.10 (and the latest release, 2.2.1, checked) does not list that name among reasoning models,
sends `temperature=0.1`, receives HTTP 400 ("Only the default (1) value is supported") and returns
`[]` without raising: with `infer=True` and the default LLM, **no memory is stored**. Measured in
the smoke on three documents (0 records, three 400 errors). M1, M1s and M-default therefore set the
documented config option `llm.config.is_reasoning_model = True` (model unchanged, `gpt-5-mini`), the
minimum that makes mem0's default LLM work; the manuscript reports both the failure of the literal
default and this setting. With it, the same three documents gave one fact each, every fact carrying
its `chunk_id`, model `gpt-5-mini-2025-08-07`.

**Observation, not an amendment.** LoCoMo turn documents carry no session date, so mem0's extractor
dates facts with the clock of the run (e.g. "November 28, 2026" for a 2023 conversation). The corpus
is unchanged for every system; the effect is reported in the M1 diagnostics by question category.

**Smoke result (2026-11-29, not scored).** Gates 1 to 5 passed. Gate 1: Qdrant, 3072-d Gemini
embedder, `gpt-5-mini` with A2, `fastembed` present. Gate 2: 393 results with a positive
`bm25_score` in M0, none in M0-off. Gate 3: the store's ids were unchanged by every search
process. Gate 4: of 150 M1 documents, 135 gave at least one fact, 15 gave an empty extraction, with
no LLM or add error, and 396 records logged equal the 396 points stored. Gate 5: every point
carries a corpus `chunk_id`, and no search failed. Gate 6 failed as expected: the projection was
US$ 95.21 with the 30% margin (M1 35.72, M-default 34.98, M1s 22.38, the rest 2.14). The smoke cost
US$ 0.59 in LLM calls. Measured time per M1 document: 12.9 s (LoCoMo) and 41.4 s (LongMemEval).

**A3 (2026-11-29, owner's decision 11:10 BRT: "A vamos").** All arms run (option A of the
cost note). The cap of §5 item 6 becomes **US$ 100** for the extraction arms together, enforced by
a running spend cap shared by the arms that run in parallel (`RC5_SPEND_DIR`,
`RC5_SPEND_CAP_USD` in `eval/q4-comparison/rc5/mem0_arm.py`): before each document the arms'
logged spend at list prices is summed, and an arm stops before the document that would start
above the cap. A stopped arm is reported as stopped, with the documents it reached. Ingestion is
sequential within an arm (the write context depends on order), so M1 takes about 32 hours; a
process that dies is resumed with `--resume`, which skips the documents already logged and does
not re-add a document whose records were written before the crash.

**Code of these runs** (all in `eval/q4-comparison/rc5/`): `mem0_arm.py` (Mem0 arms),
`noxprod_arm.mjs` (N-prod), `smoke.py` (§5 gates), `analyze.py` (§6, the only code that produces
reported numbers; it also holds the fixed rule for the 60-record fact-to-source sample,
`audit_sample`), and the pinned environments `requirements-rc5.txt` (M0, M1, M1s) and
`requirements-rc5-default.txt` (M-default). `analyze.py` was checked against the rc4 outputs: it
reproduces 0.5013 and 0.4331 overall and both per-dataset means. The conversation filter of the
scoped sensitivity for the search-only arms is added in a later commit, before any scored search.

**Scoped sensitivity, as implemented (2026-11-29, before any scored search).** M0 and M0-off: the
search adds `source = <conversation>` to mem0's filters; Qdrant applies the payload filter to both
the dense and the BM25 leg before ranking (checked: with the filter every result of conv-30/conv-41
queries is from the query's conversation; without it, 1 or 2 of 10 were not). N-core: `rc5/ncore_arm.py`
restricts the FTS5 leg with `conv_id = ?` and replaces the dense KNN by the exhaustive L2 distance over
the conversation's vectors (L2 is vec0's metric: on five queries the exhaustive top 30 equalled the
KNN top 30); the union run of the same script reproduced the rc4 top 10 on 20 of 20 queries. N-prod
has no filter of its own, so each LoCoMo conversation gets its own isolated store
(`noxprod_arm.mjs --conv`) and the production search runs unchanged on it. M1s is scoped at write
time, as stated in §3. The ingest launcher of the Mem0 arms (`rc5/run-ingest.sh`) is versioned here as
the file that started the run at 14:14 UTC; N-prod is ingested by `rc5/run-nprod-ingest.sh`.

## 11. Exploratory: where N-prod loses against N-core (not pre-specified)

Added 2026-11-29 after the N-prod result was seen (N-prod 0.4546 against N-core 0.5013; contrast
−0.047, 95% interval [−0.060, −0.030]), at the owner's request (16:42 BRT: "quero saber da onde vem
a queda"). Everything in this section is **exploratory** and is reported as such, never as a
pre-specified result. Six searches over copies of the N-prod union store, top 10, all 2,482 queries,
scored by `analyze.py`:

| run | change from N-prod |
|---|---|
| R0 | none (re-run; measures run-to-run noise, since query expansion calls an LLM) |
| R1 | query expansion off, by the product's own setting `meta.expansion_enabled = false` |
| R2 | FTS boosts off by the package's own variables (type, source type, section, recency; salience `off`) |
| R3 | diversity filter (`search-dedup`) off |
| R4 | candidate depth 30 per FTS batch and 30 for the semantic batch, as in N-core |
| R5 | R1 + R2 + R3 + R4 |

R3 and R4 need two switches that the package does not have; `rc5/ablation/make_ablation_pkg.py`
adds them to a copy of the installed package, env-gated, with the defaults unchanged (checked: with
no switch set, the copy returned the same ids and scores as the original on 15 of 15 queries). What
R5 leaves against N-core is attributed to the remaining differences (chunking of long sessions, FTS
query sanitisation, fusion keys), which these runs do not separate.

**First round result (exploratory, 2026-11-29 17:10 BRT).** R0 0.4555, R1 0.4540, R2 0.4544, R3
0.4538, R4 0.4548, R5 0.4548 (N-prod 0.4546, N-core 0.5013): none of the four components moves the
score by more than 0.002, and N-core − R5 = 0.0465 [0.0295, 0.0596]. In R0, 2,423 of 2,482 queries
have a top result whose fused score is that of a single list (N-core: 172), so N-prod's two legs
almost never agree on a chunk. Cause found in the package source: N-prod's FTS leg passes the
sanitized question to FTS5 as is (implicit AND: every word, stopwords included, must occur in the
chunk) and falls back to OR only when that returns nothing **and** no embedding key is configured
(`NOX_FTS_OR_FALLBACK=auto`), so with a key it never does; N-core's FTS leg joins the tokens with OR.
Second round: R6 = `NOX_FTS_OR_FALLBACK=on` (product setting: OR only when AND is empty), R7 = OR
query always (`NOX_ABL_FTS_OR=1`, a switch added to the ablation copy; with no switch set the copy
again returned the original ids and scores on 15 of 15 queries).

**Second round result (exploratory, 17:40 BRT).** R6 0.4458 (LoCoMo 0.4157, LongMemEval 0.5650),
R7 0.4404 (0.4108, 0.5576), against R0 0.4555 (0.4504, 0.4757). With the OR query the two legs
agree again (single-list top results: R6 1, R7 3), LongMemEval rises above N-core (R7 − R0 +0.082
[0.060, 0.105]) and LoCoMo falls (−0.040 [−0.061, −0.019]); overall no difference is shown. The AND
query therefore disables the lexical leg, but is not the whole N-prod − N-core gap. Third round:
R8 = OR + expansion off (one FTS batch against one semantic batch, as in N-core); R9 = R8 + boosts
off + dedupe off + depth 30/30.

**Third round result (exploratory, 17:57 BRT), and the decomposition.** R8 (OR query, expansion off)
0.5020 (LoCoMo 0.4874, LongMemEval 0.5599); R9 (R8 with boosts, dedupe and depth also as in N-core)
0.5044 (0.4906, 0.5591). R8 − R0 = +0.0465 [0.0304, 0.0607], the whole N-core − N-prod gap; R8 − R7
= +0.0766 on LoCoMo [0.0658, 0.0864]; N-core − R9 overall −0.003 [−0.010, 0.004], no difference
shown (LoCoMo +0.005, n.s.; LongMemEval −0.034 [−0.053, −0.015], R9 higher). Reading: N-prod's loss
comes from two package behaviours that interact. (1) The FTS leg's implicit AND leaves it with
chunks that rarely match the semantic leg, so fusion is in effect semantic-only. (2) Query expansion
adds up to two more FTS batches, each fused with the same weight as the single semantic batch; while
(1) holds this is nearly inert (R1), but once the lexical leg returns relevant chunks it outweighs
the semantic leg three to one and costs LoCoMo (R7). Turning both off recovers N-core's score.
These configurations were found by looking at the evaluation queries, so their scores are not an
independent estimate of a fixed release; they are reported as diagnosis. The same AND query is in
the production mirror's `search.ts` (2026-11-28), with no OR fallback at all.

## 12. Added after the results (2026-12-02, not pre-specified)

Two measurements the owner asked for on 2026-12-01 at 22:37 BRT, after reading the results, and
ordered run on 2026-12-02 at 07:09 BRT ("faz 1 e 2"). Both are written here, with their code
committed, before any of their calls. They are reported as post-hoc.

### 12.1 Second, blind reader of the fact-to-source audit

The first reading of the 60 records (`data/rc5/M1-audit-judged.json`) had one reader who knew the
arm and the hypothesis. The second reader is OpenAI's Decisions API (`gpt-6-luna`), a bounded judge
that returns a probability for a predicate and a distribution over ordered levels, with no
free-text field. It sees only the memory record and the **full** text of the credited document,
never truncated; not the dataset, chunk id, stratum, arm, first label or purpose; records in a
seeded random order (seed 42). The predicate states the first reader's rule (core claim stated in
the credited text; speaker names and session date from neighbouring turns tolerated). Primary
agreement statistic: Cohen's kappa against the first reading at the cut p > 0.5, overall and per
dataset; cuts 0.3 and 0.7 reported beside it. Code: `paper/measurement/rc5-audit-second-reader.py`.
A smoke on two synthetic pairs (not from the sample) checked the envelope.

### 12.2 Latency on one host

The per-query latencies of the scored runs are not comparable across arms: N-core ran on the
owner's laptop and the others on the research host, on different days, and `run-search.sh` started
the arms of one call concurrently unless `SEQ` was set (M1s with M1, M0 with M0-off). The
measurement repeats searches on the research host only, one process at a time:

- **Sample:** 300 of the 2,482 queries (240 LoCoMo, 60 LongMemEval), seed 42, in 6 blocks of 50;
  each block file starts with the same 5 warm-up queries from outside the sample, discarded.
- **Arms:** N-core (union, on a copy of the rc4 store copy), N-prod (3.11.2 as scored, query
  expansion on), N-prod-noexp (the same package and chunks with the product's own setting
  `meta.expansion_enabled = false`, the store of exploratory run R1), M0, M1, M-default.
  *Correction, 2026-12-02 after the run:* this paragraph first called N-prod-noexp "the setting of the
  3.11.3 release now in production". It is not: 3.11.3 also joins the lexical query with OR (R8 of
  §11), which this arm does not. The arm is 3.11.2 with expansion off; 3.11.3 was not timed. Stores and code as in the scored runs.
- **Order:** one arm process per block, the arm order rotating by one position per block so each
  arm takes each position once. CPU steal from `/proc/stat` around every process.
- **Outcome:** per-arm median and p90 of the arm's own per-query wall time (`latency_ms`, which
  spans the query embedding over the network, any provider call for query expansion, and local
  retrieval), bootstrap interval over queries (10,000, seed 42), and the paired median ratio to
  N-prod. Code: `eval/q4-comparison/rc5/latency/`.
- **What it cannot show:** Mem0 runs on Qdrant in local mode, which Mem0 itself warns against above
  20,000 points (M-default holds 20,028, plus 47,703 entity points); a Qdrant server deployment may
  be faster. Network time to two different embedding providers (Gemini, OpenAI) is part of the wall
  time. One host, one time window.

### 12.3 Post-hoc additions after two reviewing voices (2026-12-02)

Codex and Kimi, asked by the owner on 2026-12-02 at 09:52 BRT to challenge the revised manuscript,
both pointed at results the manuscript did not report. Computed with the frozen analysis code
(`paper/measurement/rc5-posthoc.py`, output `data/rc5/posthoc-2026-12-02.json`), all exploratory:
the contrasts M0 − N-prod and M0 − N-core (same population, cluster bootstrap, seed and resamples as
§6); nDCG@10 by question category for the five union arms, with the corrected LoCoMo category map
(the script exits 1 unless N-core reproduces Table 10's nox-mem column), which answers the
observation under §10 on run-clock dating; and nox-mem's ingest provider spend, estimated with the
same rule the run's spend ledger applies to Mem0's embeddings (characters / 4 × US$0.15 per million
tokens), since the N-prod package embeds each chunk's text once and calls no other model on that path.
