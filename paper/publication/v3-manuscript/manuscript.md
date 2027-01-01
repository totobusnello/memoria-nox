# Retrieving marked turns on MemBench: the released nox-mem package and Mem0 without LLM extraction, under a deposited protocol

*Draft. The method, the analysis plan and the reading of each outcome were written before any result was read. Results were added afterwards. Observations made after the run are labelled POST.*

Luiz Antonio Busnello, Independent Researcher (ORCID 0009-0007-5911-8141)

## Abstract

Memory systems for LLM agents store past interactions and return some of them when a question arrives. We test whether the released nox-mem package (3.11.6) is equivalent to Mem0 (2.2.1) without LLM extraction in retrieving the turns that a benchmark marks as supporting an answer. The protocol, code and test manifest were deposited before any retained history was processed (doi:10.5281/zenodo.25814838). The data are 649 factual, first-person histories from one MemBench file, in 50 user clusters, ingested as one document per turn. Neither is self-contained: both send every turn and every question to the same external embedding service (Google Gemini API), with the same model and dimension and different task settings. The single confirmatory test is equivalence in mean nDCG@10 by two one-sided tests with a margin of 0.05, using a cluster bootstrap over users. The margin is the author's choice and is not tied to a measured effect on users. Mean nDCG@10 was 0.6322 for nox-mem and 0.6028 for Mem0 without extraction; the difference M0 − N was −0.0293 (90% interval [−0.0418, −0.0167]; 95% interval [−0.0440, −0.0141]). M0 and N were equivalent within 0.05 nDCG@10 of marked turns. The 95% interval excludes zero; under the rule fixed before the run, no direction is claimed. Mem0 with its own extraction was run once on 200 of the histories and is exploratory. It uses another embedder and provider than nox-mem, and a substitute extraction model. Its difference from nox-mem, MN − N, was −0.0903 (95% interval [−0.1264, −0.0562]), and no claim is drawn from it. Plain BM25, run as a descriptive arm with no test, scored 0.5682 over all histories and scored above nox-mem in three of the seven categories (conditional, knowledge_update and post_processing); Mem0 without extraction scored above nox-mem in one (simple). The author develops nox-mem. An earlier study by the author, on another dataset, suggested in an exploratory reading that finer ingestion units help nox-mem. The unit used here may therefore favour it, and every conclusion is limited to that unit.

## 1. Introduction

An agent that talks with one person over many sessions needs a way to find, later, what was said. Systems differ in what they store. Some keep the raw turns and index them. Others call a language model at ingestion to extract facts and store those (Chhikara et al., 2025; Packer et al., 2023; Rasmussen et al., 2025). Extraction adds model calls at ingestion, and it changes what a retrieval result is: a rewritten memory no longer corresponds to exactly one turn.

This paper asks a narrow question about one released package. nox-mem is a memory system developed by the author. It keeps each store in a local SQLite database, but its hybrid retrieval depends on an external embedding provider: the configuration tested here calls the Google Gemini API at ingestion and for every query. Mem0 can be configured to store raw text without extraction (`infer=False`), which makes it the closest match in what is stored. The question is whether, on short first-person factual histories, the two tested configurations retrieve the marked turns equally well within a margin fixed in advance.

The design responds to a journal rejection of an earlier manuscript by the author (IPM-D-26-10125, 2026-12-27), which compared nox-mem with several memory systems. An internal review of that work recorded, among other problems, that a comparison described as pre-specified could not be verified from outside, that the system scored was not the released package in all runs, that a baseline was run outside its documented configuration, that pooled results hid opposite per-dataset effects, and that an interval including zero had been read as practical equivalence. The present study changes the design on each of these points. The protocol carries an external timestamp, the system under test is the package installed from npm, each Mem0 arm has a smoke test showing that its retrieval legs are active, there is one dataset file and one primary outcome, and equivalence is tested with a margin.

The earlier comparison (protocol v2, evidence at doi:10.5281/zenodo.25685603) reported, as an exploratory contrast on LoCoMo and LongMemEval, that Mem0 without extraction scored above the released nox-mem package of that time. The package was changed afterwards, on a diagnosis made on those same queries. The present study uses a different dataset and does not reuse those queries.

### 1.1 Research objectives

- **RO1 (confirmatory).** Test whether the released nox-mem package and Mem0 without extraction, with the same embedding model and dimension, are equivalent in mean nDCG@10 of the marked turns on the retained factual histories, with failures counted as zero.
- **RO2 (exploratory).** Report what Mem0 OSS with extraction, run once, retrieves on a sample of the same histories.
- **RO3 (descriptive).** Report what plain BM25 retrieves on the same histories.

The study says nothing about answer quality, other datasets, other ingestion units, Portuguese, production corpora, long histories, the effect of extraction, or either product in general.

## 2. Related work

**Memory systems.** Mem0 extracts and consolidates salient information from conversations and stores it for later retrieval (Chhikara et al., 2025). MemGPT manages what enters the model context in a way modelled on operating-system memory hierarchies (Packer et al., 2023). Zep builds a temporal knowledge graph over agent memory (Rasmussen et al., 2025).

**Benchmarks.** LoCoMo (Maharana et al., 2024) and LongMemEval (Wu et al., 2025) evaluate memory over long conversations. MemBench (Tan et al., 2025) separates factual from reflective memory and participation from observation scenarios, and reports accuracy, recall, capacity and temporal efficiency. We use only its factual, participation (first-person) data, and we score retrieval of the marked turns, which is one part of what the benchmark measures.

QMemBench (Shen et al., 2026) evaluates query-conditioned memory for e-commerce personalisation. Among five memory systems and two reference baselines, it reports that no method leads on every metric, with a retrieval-augmented baseline obtaining the highest slot F1 and Mem0 scoring above that baseline on parameter F1 and weighted slot score. The task, the metrics and the baseline differ from ours: their baseline retrieves chunks from a vector store, and arm B here is BM25 with no model. Their result motivated adding a simple baseline and is not evidence about this study's data.

**Retrieval and evaluation methods.** BM25 (Robertson & Zaragoza, 2009) is the lexical baseline. nox-mem combines lexical and dense rankings by Reciprocal Rank Fusion (Cormack et al., 2009). The outcome is nDCG (Järvelin & Kekäläinen, 2002). Equivalence is tested by two one-sided tests (Schuirmann, 1987; Lakens, 2017). Because several histories share a user, intervals come from resampling whole clusters; inference with clustered errors is discussed by Cameron et al. (2008).

## 3. Method

The protocol is deposited at doi:10.5281/zenodo.25814838 (version 1.0, dated 2026-12-30). Its public copy was checked at 2026-12-31T01:43:04Z (30 December, local time), before any retained history was processed; the full run started at 2026-12-31T01:47:37Z. Only a pilot on development histories had run when the protocol text was written. Where this manuscript and the deposited text differ, the deposited text holds, and the difference is listed in Section 3.8.

### 3.1 Data

The source is MemBench (Tan et al., 2025), Hugging Face `PrestonTan/Membench`, revision `dac5304b3d470ffec847e4a6e90b2a7efee93314`, file `data2test/0-10k/FirstAgentDataLowLevel_multiple_0.json` (sha256 `230db3d72db4dd75f8dd9d0ff81fdb31171ede0721db6ee4b18a171560beee34`). The study adds no noise to the file; `noisy` is one of the dataset's own categories. Seven factual categories are used: simple, conditional, comparative, aggregative, post_processing, knowledge_update and noisy. The two recommendation categories, `lowlevel_rec` and `RecMultiSession`, are excluded because their content derives from third-party recommendation datasets with their own terms. The high-level file is not used.

Licence, as found on 2026-12-28: the authors' repository shows an MIT badge in its README, no commit held a LICENSE file, and the Hugging Face copy linked from the README has no card. We use the data for evaluation and publish ids, scores and code only.

The file holds 900 histories, 700 of them in the seven categories. Items opened during dataset selection are listed in `dev-inspected.json`, deposited with the protocol, as positions in the dataset's longer-context (`100k`) files. A history is excluded when its `(tid, question text)` equals that of an opened item (48 histories) or, failing that, when its question text alone equals that of an opened item (3 histories: ids 44, 305 and 517). A script applies the rules without anyone reading the items. This leaves **649 retained histories** and 91,772 turns. By category: aggregative 92, comparative 94, conditional 92, knowledge_update 91, noisy 94, post_processing 93, simple 93. Of the 74 opened items, 59 match one history each by `(tid, question text)` and 15, the high-level ones, match nothing in this file. The other 11 of the 59 are in categories already excluded.

The rules do not guarantee separation. 216 of the 649 retained histories share their `tid` with an opened item and are kept. Question texts are compared for exact equality only, so paraphrases are not detected. Message lists are compared only as whole lists, and only against the histories of this file that match an opened item by `(tid, question text)`; the lists of the opened items in the `100k` files are not compared.

`tid` is the dataset's user identifier. Histories with the same `tid` share people and places, as seen during dataset selection, so `tid` is the cluster. There are 50 clusters, with 7 to 14 retained histories each (median 14).

The unit of ingestion is one document per turn (user message and agent reply together), identical for both systems. Gold is the set of turns in `target_step_id`; a gate checks that every gold index exists before any search. Ingestion never receives the question, choices, answer or gold indices.

Before the dataset was chosen, plain BM25 on opened histories gave recall@10 of 0.60 on this file. The choice of dataset, file and categories was made after seeing such numbers on development items only.

### 3.2 Arms

| Arm | System | Configuration | Histories |
|---|---|---|---|
| N | nox-mem 3.11.6 | npm package defaults; `gemini-embedding-001`, 3072 dimensions, from the external Google Gemini API, `task_type` sent; one file per turn; one SQLite store per history | all retained |
| M0 | Mem0 2.2.1, no extraction | `infer=False`; `gemini-embedding-001`, 3072 dimensions, no `task_type`; one record per turn; one local Qdrant per history | all retained |
| MN | Mem0 2.2.1 OSS with extraction | `infer=True`; `gpt-5.4-mini-2026-03-17`, `is_reasoning_model=True`; embedder `text-embedding-3-small`, 1536; one local Qdrant per history; one `add` with two messages per turn | 200 sampled |
| B | BM25 (descriptive) | `rank-bm25` 0.2.2, `BM25Okapi` with k1 1.5, b 0.75, epsilon 0.25; no model, no API call | all retained |

**Read-back configuration.** N runs `searchHybrid(q, 10)` with Reciprocal Rank Fusion (k=60), weights 1/1, 20 full-text candidates, the question as asked (one query variant) and no `NOX_*` switch (only the database path and an observational trace are set). M0 and MN run `search(top_k=10)` with the library's default threshold of 0.1 and no reranker, on cosine distance. Their Qdrant store is on disk, and each history's single search runs in a new process. The input per turn is `User: …\nAgent: …`, sent by M0 as one `user` message and by MN as one `add` with `user` and `assistant` messages. nox-mem sends the embedder a `task_type` (`RETRIEVAL_DOCUMENT` at ingestion, `RETRIEVAL_QUERY` at search) and Mem0 sends none. Package integrity, lockfile and Python requirements are pinned and recorded in every output.

**Legs.** The pilot showed, in five development histories, a positive score from each declared retrieval leg: dense and lexical for M0, and dense, lexical and entity for MN. With `infer=False`, Mem0 2.2.1 links no entity, so the entity leg of M0 is empty by construction. The entity boost of MN was zero on the real question in three of the five histories and positive in all five on a probe query (the turn with the most capitalised words, sent as a query).

**Arm B.** The same document per turn, one index per history, 10 results. Text is lower-cased and split into runs of word characters (`\w+`), with no stemming and no stopword list. A result must share at least one token with the question; ties go to the earlier turn. Nothing is tuned. B was added on 2026-12-30, before any scored call; it was not in the pilot and was checked on synthetic turns only.

**Extraction model of MN.** The default of Mem0 2.2.1, `gpt-5-mini`, was shut down by the provider on 2026-12-11. The listed replacement is `gpt-6.1-terra`; the author chose `gpt-5.4-mini`, a model in the same small-model class as the retired default. MN therefore departs from the documented defaults in the extraction model, the local Qdrant store and `is_reasoning_model=True`. MN is run once. It differs from M0 in both extraction and embedder, so no difference between them is attributed to either. The contrast reported for MN is against N, from which it also differs in embedder, provider, extraction and store.

**Sample of MN.** 200 retained histories (28,271 turns), allocated to the seven categories by largest remainder and ordered inside a category by `sha256("v3|" + category + "|" + tid + "|" + question)`. The size is the largest multiple of 10, up to 200, whose projected total spend stays within US$ 120.

**Attribution in MN.** A memory counts for the turns whose `add` call created or updated it, from the `ADD` and `UPDATE` events only (the library's report of what the call created or changed). This is by construction and does not show that the fact is stated in that turn. A returned memory with neither event counts for no turn, keeps its position in the ranking and is counted and reported.

**What the measure can miss.** The outcome is retrieval of the turn ids the benchmark marks. With one record per turn, as in N, M0 and B, the id comes from the store itself. In MN it can err both ways: a memory that is enough to answer may earn nothing because it is attributed to other turns, and one memory may earn credit for several turns through update events. Ten returned results are also not ten pieces of evidence of the same size.

### 3.3 Outcomes

The primary outcome is nDCG@10 against the marked turns, per question, with binary gain and ideal DCG over `min(|gold|, 10)`. Each system is asked for 10 results. A result carrying several turn ids is expanded in ascending turn order at its rank; repeated turns count at their first position; the list is cut at 10 and not refilled. For example, if the first two results carry turns {2, 9} and {7, 9}, the scored list starts 2, 9, 7. A result with no turn holds its position and gains nothing. Secondary, descriptive outcomes are recall@10 (marked turns in the top 10 over all distinct marked turns) and nDCG@10 by category.

### 3.4 Failures, attempts and stopping

A search that fails or returns nothing after two retries scores 0 and is counted, and so does a history whose ingestion is incomplete or whose store is empty. Ingestion and search of a unit (one history, one arm) have three attempts each, counted when the adapter starts; after three, the unit is an adapter failure and scores 0. An output counts only if the adapter ended with exit code 0 and the output decodes into the expected fields. Write failures are counted from the store. Arm B searches locally once and is not retried. A question with no gold index is removed by the gate and counted. The job stops for the author after 3 units in a row fail in a way other than "returns nothing"; stopping does not change scoring.

A resume after a crash uses up one attempt and may leave a store that differs from an uninterrupted one. For N, a journaled turn that ended with an error, or whose chunks are still in the store, is not repeated, and one whose chunks are gone is ingested again; the turn in flight is ingested again over what it left. For M0 and MN, a journaled turn is redone if a memory it added is gone; records tagged with a turn still to be done are deleted first, memories changed or deleted by the interrupted call are not restored, and in MN the recent-message context may then differ. B starts over and makes no call.

### 3.5 Cost and time

Every LLM and embedding call is metered, on one host, with arms run sequentially in rotating order and the time spent in provider HTTP requests recorded apart. Costs are list price times metered tokens (estimated from characters for Gemini embeddings), not a billing reading. They are descriptive. Any percentile of search time is reported with the number of distinct queries behind it. The spend cap is US$ 130, and the pilot counts against it (US$ 1.63). The projection from the pilot was US$ 62.61 and 37.3 hours of sequential ingestion, and it assumed the prompt caching measured in the pilot (79% of MN input tokens). A run that reaches the cap is aborted and not tested.

### 3.6 Pilot

The pilot ran N, M0 and MN on five development histories (741 turns in all), excluded from the test set. It checked that the arms work and measured cost and time; no ranking was scored against gold. The pilot scores that the protocol mentions are the search scores in the pilot record. All 741 turns had at least one record in N and M0, and 705 in MN, with no write errors, retried turns or failed provider calls.

### 3.7 Independence

The author develops nox-mem, built the adapters and runs the analysis. No independent party re-runs the study. The package is installed in a clean environment with tarball integrity and lockfile recorded, and adapters are not changed after the first scored call.

### 3.8 Deviations from the protocol

Three statements of the deposited text differ from what was done or from the record they rest on.

- **Write failures.** Section 4 of the protocol says they are counted from the store. The scorer counts them from the per-turn records of the adapters (a turn flagged as failed or carrying an error). Turns with no record in the store are a separate measure, `turns_without_record`: 0 in N, 0 in M0, 1,014 in MN and 0 in B. In this paper, a write failure is what the per-turn counter counts. The scoring code is the deposited one.
- **Network time.** Section 7 of the protocol says network time is recorded apart. What was recorded is the time spent in provider HTTP requests, network and provider processing together.
- **Earlier study on the ingestion unit.** Section 2 of the protocol says that one document per turn is the setting in which nox-mem did best in an earlier study (BEAM). That is imprecise. The study's confirmatory contrast compared a bundle of settings, with one file per message, against the package defaults with one file per block (Section 7). It did not test one document per turn.

The full run started at 2026-12-31T01:47:37Z and ended at 2027-01-01T18:14:52Z with exit code 0, as one job with no resume. No new version of the deposit was made, and the run, scorer and analyser files have the hashes recorded in the deposit. Every attempt in the confirmatory work directory is in `runs.json`. The smoke tests of the full-run driver used synthetic histories and the pilot used development histories; the author knows of no other directory in which a retained history was processed.

The rules did not foresee one event. In one N search (history 340) the request to embed the question got no response after about five seconds. The released package then returned ten results from its lexical leg alone, without raising an error. The search returned results and no error reached the adapter, so under the rules it is a successful search: the question is neither counted as a failure nor dropped in the sensitivity analysis. POST: its nDCG@10 was 0.9748. One question out of 649 can move the point estimate of the observed mean difference by at most 1/649; this bound does not apply to the ends of the intervals.

## 4. Analysis plan

All items below were fixed in the deposited protocol (label PRE). Anything added later is labelled POST and does not enter the abstract as a main result.

| Analysis | Label | Status |
|---|---|---|
| Equivalence of M0 and N, all retained histories, two one-sided tests at 5% each, margin 0.05 | PRE | the only confirmatory test |
| 95% interval of M0 − N | PRE | direction statement only if equivalence is not shown |
| MN − N on the 200 sample, 95% interval | PRE | exploratory |
| N − B and M0 − B, 95% intervals | PRE | descriptive, no test |
| recall@10; nDCG@10 by category | PRE | descriptive |
| Sensitivity without technical failures | PRE | never replaces the primary analysis |
| Cost and time | PRE | descriptive |

**Estimand and intervals.** The estimand is the mean over questions of the paired difference in nDCG@10, failures counted as zero. Intervals are percentile intervals from a paired cluster bootstrap over `tid` with 10,000 resamples and seed 1. Each resample draws 50 user ids with replacement, keeps all paired differences of each drawn id, and averages them over questions, so users with more histories weigh more. The intervals reflect resampling of the benchmark's users. Equivalence holds if the 90% interval of M0 − N lies strictly inside ±0.05. There is one test, so no multiplicity correction is applied.

**Margin.** The margin is the author's judgement, fixed before any scored call, and it has not been validated against any effect on a user. As an illustration, 0.05 is the mean difference produced if one question in twenty falls from an nDCG@10 of 1 to 0 (its only marked turn leaves the first position and the top 10), with no gains elsewhere. A smaller fall on a question costs less. The illustration does not bound the lost evidence.

POST: beside the descriptive contrasts of Section 5.3, the margin of 0.05 is smaller than N − B (0.0640) and larger than M0 − B (0.0346). A reader may find it wide for that reason.

**Power.** A normal approximation used parameters from the earlier study's datasets (paired-difference standard deviation 0.35, intra-cluster correlation 0.02), because none existed for MemBench. With 649 histories in 50 clusters, the power to show equivalence was 90% for a true difference of zero and 62% for 0.02 (78% and 52% at a correlation of 0.05). An inconclusive result is possible and is reported as such.

**Completeness.** The analyser reports nothing unless the last job ended with exit code 0. An aborted run is scored, listed with its exit code and never tested.

### 4.1 Reading of each possible outcome

These sentences were written before any result was read, in the first draft of this manuscript. The run gave the outcome below; the rows for the outcomes that did not occur are in Appendix A.

| Outcome of the run | Condition | Sentence to report | What may be concluded | What may not be concluded |
|---|---|---|---|---|
| Equivalence shown | 90% interval inside ±0.05 | "M0 and N were equivalent within 0.05 nDCG@10 of marked turns." The 95% interval is reported beside it; no direction is claimed, even if it excludes zero. | For this file, unit and configuration, the mean difference is smaller than the margin. | That the systems are the same, equal per question or per category, or equivalent elsewhere. |

For MN and B there is a single reading whatever the values: report the difference and its interval, and draw no claim of equivalence, superiority or cost.

## 5. Results

The run ended with exit code 0. All 2147 units (one history, one arm) completed, each ingestion and search on its first adapter attempt. No unit was scored zero for a technical failure, and the gold gate removed 0 questions.

Some provider requests failed without making a unit fail: 1 in N (the search of Section 3.8), 0 in M0 and 8 in MN (five with status 503, two with status 500, one with no response). One MN turn was retried at ingestion. The harness retried a turn only when nothing had been written and a call had failed. No write failure was counted in any arm (Section 3.8 says how it is counted).

### 5.1 Confirmatory: M0 against N

| Questions | Clusters | N nDCG@10 | M0 nDCG@10 | M0 − N | 90% interval | 95% interval | Margin | Reading |
|---|---|---|---|---|---|---|---|---|
| 649 | 50 | 0.6322 | 0.6028 | −0.0293 | [−0.0418, −0.0167] | [−0.0440, −0.0141] | 0.05 | equivalent |

M0 and N were equivalent within 0.05 nDCG@10 of marked turns. The 95% interval excludes zero. No direction is claimed.

### 5.2 Descriptive, by arm

| Arm | Questions | nDCG@10 | recall@10 | Scored 0 by failure |
|---|---|---|---|---|
| N | 649 | 0.6322 | 0.7480 | 0 |
| M0 | 649 | 0.6028 | 0.7253 | 0 |
| MN (exploratory) | 200 | 0.5456 | 0.6735 | 0 |
| B | 649 | 0.5682 | 0.6787 | 0 |

The MN row is on the 200 sampled histories and the other rows are on all 649, so the MN mean is not comparable with the other means in this table. The paired comparison with N on the same 200 histories is in Section 5.4.

Every turn had a record in N, M0 and B. In MN, 1,014 of 28,271 turns have no memory record tagged with their turn id in the final store. That by itself did not raise the failure flag. The study did not determine why each is absent (for example, no fact extracted, or a record later changed or removed), and the tag alone does not fix what content was kept. The MN stores hold 31,076 records.

### 5.3 Against plain BM25 (descriptive)

| Contrast | Questions | Difference | 95% interval |
|---|---|---|---|
| N − B | 649 | +0.0640 | [+0.0453, +0.0835] |
| M0 − B | 649 | +0.0346 | [+0.0135, +0.0562] |

No test is attached to these contrasts, and no claim of equivalence or superiority is made from them.

### 5.4 Exploratory: Mem0 with extraction

| Contrast | Questions | Difference | 95% interval | Results without provenance | Questions affected |
|---|---|---|---|---|---|
| MN − N | 200 | −0.0903 | [−0.1264, −0.0562] | 0 | 0 |

On these 200 histories the mean was 0.5456 for MN and 0.6359 for N. This is one realisation of a stochastic extraction, with another embedder than N. The interval resamples users given the stores that this one run produced; it does not measure the variation between new extractions. No equivalence, difference or cost claim is made from it.

### 5.5 nDCG@10 by category (descriptive)

| Category | Questions | N | M0 | MN (questions) | B |
|---|---|---|---|---|---|
| aggregative | 92 | 0.6206 | 0.6030 | 0.5444 (28) | 0.3911 |
| comparative | 94 | 0.9046 | 0.8324 | 0.7004 (29) | 0.8711 |
| conditional | 92 | 0.4502 | 0.3992 | 0.4228 (28) | 0.4567 |
| knowledge_update | 91 | 0.7804 | 0.6975 | 0.6620 (28) | 0.8088 |
| noisy | 94 | 0.3748 | 0.3700 | 0.2821 (29) | 0.2738 |
| post_processing | 93 | 0.4710 | 0.4458 | 0.4483 (29) | 0.5092 |
| simple | 93 | 0.8245 | 0.8718 | 0.7592 (29) | 0.6688 |

BM25 scored above nox-mem in conditional (0.4567 against 0.4502), knowledge_update (0.8088 against 0.7804) and post_processing (0.5092 against 0.4710). It scored above M0 in those three and in comparative. M0 scored above nox-mem in simple (0.8718 against 0.8245). MN is on a subsample and is not comparable with the other columns. These category means were specified in the protocol as descriptive.

### 5.6 Sensitivity without technical failures

For B, a search that returns nothing follows from the arm's own rule, so dropping those pairs conditions the comparisons with B on lexical coverage.

| Contrast | Questions | Difference | 95% interval |
|---|---|---|---|
| M0 − N | 649 | −0.0293 | [−0.0440, −0.0141] |
| MN − N | 200 | −0.0903 | [−0.1264, −0.0562] |
| N − B | 649 | +0.0640 | [+0.0453, +0.0835] |
| M0 − B | 649 | +0.0346 | [+0.0135, +0.0562] |

No unit met the definition of a technical failure, so these rows equal those of the primary and descriptive analyses.

### 5.7 Cost and time (descriptive)

| Arm | Turns | Cost (US$) | Ingestion time (h) | In provider requests (h) | Search time, median / p95 (ms) | Searches / distinct queries |
|---|---|---|---|---|---|---|
| N | 91,772 | 1.33 | 9.9 | 9.5 | 478 / 843 | 649 / 623 |
| M0 | 91,772 | 1.33 | 10.4 | 9.5 | 2090 / 2586 | 649 / 623 |
| MN | 28,271 | 61.05 | 18.0 | 17.0 | 1919 / 2288 | 200 / 196 |
| B | 91,772 | 0.00 | 0.0 | 0.0 | 4.5 / 6.8 | 649 / 623 |

Costs are list price times metered tokens and are not a billing reading. Prices per million tokens: `gemini-embedding-001` US$ 0.15 (tokens estimated from characters); `text-embedding-3-small` US$ 0.02; `gpt-5.4-mini` US$ 0.75 input, US$ 0.075 cached input and US$ 4.50 output. MN used 241,874,097 input tokens, 79% of them cached, and 1,951,934 output tokens. The run cost US$ 63.71; with the pilot's US$ 1.63 the total counted against the cap was US$ 65.34. The nox-mem figure covers the tested path only and excludes the scheduled jobs of a production installation (extraction and compaction).

Times are from one host with arms run one after another. Ingestion time is the sum over histories. "In provider requests" is the part of ingestion spent waiting on HTTP requests to the provider, network included. The median is the usual sample median and p95 is nearest-rank, both over one search per history. B has 0.0 in the ingestion column because its index is built at search time, and its search time includes that build. The arms use different providers or clients, and no difference in cost or time is offered as a finding.

## 6. Discussion

M0 and N were equivalent within 0.05 nDCG@10 of marked turns. For this file, unit and configuration, the mean difference between the released package and Mem0 without extraction is smaller than the margin. The unit is one document per turn. The author chose it knowing that earlier results of his own favoured finer indexing (Section 7), so the result is not carried to other units.

The 95% interval, [−0.0440, −0.0141], excludes zero. The reading rule fixed before the run reports it beside the equivalence result and claims no direction.

The result does not say that the two systems are the same, or equal per question or per category. The category means differ in both directions (Section 5.5); those differences are descriptive and were not tested. Nor does it say that the systems are equivalent on other data or that either one gives better answers. The margin is the author's judgement, with no validation against an effect on users, and a reader for whom a smaller difference matters can read the intervals directly.

The largest descriptive gaps against nox-mem are in simple, where M0 scored 0.8718 and N 0.8245, and in post_processing and knowledge_update, where BM25 scored above N. The overall difference between N and M0 cannot be assigned to any part of either system: the two configurations differ in `task_type` as well as in storage and ranking.

Plain BM25, which calls no model, had a lower overall mean than N and M0 and a higher mean than both in some categories (Section 5.5). These figures are descriptive.

## 7. Limitations

- Author interest. The author develops one of the two systems, built the adapters and runs the analysis. No independent party re-runs it.
- Ingestion unit. An earlier study by the author on another dataset (BEAM; report in `eval/q4-comparison/confirm-beam/RESULTS.md` of the repository) compared a bundle (one file per message and two search settings) with the package defaults on one file per block. The bundle delivered more annotated evidence within 4,000 characters (EC@4k). Reading that gain as due to the unit rests on exploratory contrasts, and the study did not test one document per turn. The unit here is used because it is the unit Mem0 receives. That choice may favour nox-mem.
- Scope. One file of one benchmark, short histories, English, factual first-person questions. No claim about answer quality, other datasets, other units, Portuguese, production corpora, long histories, the effect of extraction or either product in general.
- Population. 649 retained histories. 216, about a third, share a `tid` with an opened item; paraphrases, partial message overlap and identical texts within a history are not checked. The dataset and file were chosen after BM25 runs on development items (Section 3.1). Both facts limit how far the result generalises.
- Repeated questions. POST, counted from the test manifest: the 649 questions have 623 distinct texts. 47 histories fall in 21 groups with identical question text, and 20 of these groups span more than one `tid`. The clusters are therefore not fully independent in their questions. No analysis was repeated for this.
- Intervals. A percentile cluster bootstrap with 50 clusters, with no small-sample correction.
- Exposure of the data to models. The dataset is public, so the models used may have seen it.
- Embedding settings. Same model and dimension for N and M0, with different task settings.
- MN. Run once, although extraction is stochastic. It departs from the documented defaults in model, store and one option, and it differs from M0 in both extraction and embedder, and from N in embedder and provider. Its interval is conditional on the stores of that run.
- MN attribution. By construction from `add` events; it does not show that a fact is stated in the turn, and it can both withhold and grant credit (Section 3.2).
- Resume. The protocol allows a resumed ingestion to end in a different store (Section 3.4). This run had no resume.
- Arm B. A minimal BM25 with no tokenizer of its own, no stemming and no stopwords. It was checked on synthetic turns only.
- Power. The variance and cluster correlation used to plan the study came from other datasets.
- Silent degradation. One N search was answered by the lexical leg alone and counted as a success (Section 3.8).
- Margin. 0.05 is a judgement of the author, illustrated but not derived from a user-facing effect, and larger than the observed M0 − B (Section 4).
- Cost. List price times metered tokens, with Gemini tokens estimated from characters. One host.
- Licence of the data. The MIT badge is not accompanied by a LICENSE file; no dataset text is deposited.
- Stores not deposited. Because stores contain dataset text, they are kept in two copies with a sha256 manifest and are not public.
- Failed searches score zero. A provider or adapter failure lowers the score of an arm; the sensitivity table shows the analysis without such pairs.

## 8. Conclusion

On 649 factual first-person histories of one MemBench file, ingested as one document per turn, the released nox-mem package (3.11.6) and Mem0 (2.2.1) without extraction were equivalent within 0.05 nDCG@10 of marked turns. The 95% interval of the difference excludes zero, and no direction is claimed. Descriptively, plain BM25 scored above nox-mem in three of the seven categories, and Mem0 without extraction did so in one. The conclusion is limited to this file, unit and configuration, and the author develops one of the two systems.

## Declaration of competing interest

The author is the developer of nox-mem, the package evaluated here and one of the two systems compared, and chose the design, the data and the baseline configuration. The author has no financial relationship with the developers of Mem0 or the authors of MemBench.

## Funding

The study received no external funding.

## Declaration of generative AI use

The author used Anthropic's Claude models through the Claude Code command-line agent to write and run the study code and to draft this manuscript. Earlier versions of the protocol and of its deposit package were reviewed read-only by LLM reviewers from other model families (Codex and Kimi), and their findings were checked before being accepted. This manuscript, the response letter and the description of the results deposit were also reviewed read-only by LLM reviewers (Codex, Kimi and Gemini models), and their findings were checked before being applied. The author reviewed and edited the content and takes full responsibility for it.

## Data and code availability

Protocol, run, scoring and analysis code, test manifest, requirements, pilot record and lockfile: doi:10.5281/zenodo.25814838 (text and records CC BY 4.0, code MIT). Repository: https://github.com/totobusnello/memoria-nox, directory `eval/memory-compare-v3/`.

The results deposit (doi:[DOI-OUTPUTS]) holds, per question and arm, the ranked turn ids, gold ids and score; MN memory-to-turn provenance; failure flags; effective configuration; search times; characters-per-token ratios; every metered provider call; sanitised logs; hash manifests; and the sources of the run, scorer and analyser. Errors are recorded by type name only.

No dataset text is deposited. MemBench is available from its authors (Hugging Face `PrestonTan/Membench`, revision above). The turns and questions of retained histories are sent to the Google Gemini API, and those of the MN sample also to OpenAI.

## Appendix A. Readings written for outcomes that did not occur

Kept as written before the results. None of these sentences is a finding of this study.

| Outcome of the run | Condition | Sentence to report | What may be concluded | What may not be concluded |
|---|---|---|---|---|
| Not shown, no direction | 90% interval crosses a margin, 95% interval includes zero | "Equivalence was not shown." | The data do not settle the question at this margin. | That the systems differ, or that they are similar. |
| Not shown, M0 higher | equivalence fails, 95% interval entirely above zero | "Equivalence was not shown; M0 scored higher." | Mem0 without extraction retrieved marked turns better on average here. | That the difference exceeds 0.05 unless the interval shows it; anything about answers or extraction. |
| Not shown, N higher | equivalence fails, 95% interval entirely below zero | "Equivalence was not shown; N scored higher." | The released package retrieved marked turns better on average here. | The same limits as the row above. The author's interest requires that this outcome be stated with the origin of the ingestion unit. |
| Aborted or incomplete run | exit code other than 0, or cap reached | "No test is reported." | Only what was run, listed with its exit code. | Any comparison presented as confirmatory. |

## References

- Cameron, A. C., Gelbach, J. B., & Miller, D. L. (2008). Bootstrap-based improvements for inference with clustered errors. *Review of Economics and Statistics*, 90(3), 414–427. https://doi.org/10.1162/rest.90.3.414
- Chhikara, P., Khant, D., Aryan, S., Singh, T., & Yadav, D. (2025). Mem0: Building production-ready AI agents with scalable long-term memory. *ECAI 2025*, 2993–3000. https://doi.org/10.3233/FAIA251160 (arXiv 2504.19413)
- Cormack, G. V., Clarke, C. L. A., & Buettcher, S. (2009). Reciprocal rank fusion outperforms Condorcet and individual rank learning methods. *SIGIR '09*, 758–759. https://doi.org/10.1145/1571941.1572114
- Järvelin, K., & Kekäläinen, J. (2002). Cumulated gain-based evaluation of IR techniques. *ACM TOIS*, 20(4), 422–446. https://doi.org/10.1145/582415.582418
- Lakens, D. (2017). Equivalence tests: A practical primer for *t* tests, correlations, and meta-analyses. *Social Psychological and Personality Science*, 8(4), 355–362. https://doi.org/10.1177/1948550617697177
- Maharana, A., Lee, D.-H., Tulyakov, S., Bansal, M., Barbieri, F., & Fang, Y. (2024). Evaluating very long-term conversational memory of LLM agents. *ACL 2024 (Long Papers)*, 13851–13870. https://aclanthology.org/2024.acl-long.747 (arXiv 2402.17753)
- Packer, C., Wooders, S., Lin, K., Fang, V., Patil, S. G., Stoica, I., & Gonzalez, J. E. (2023). MemGPT: Towards LLMs as operating systems. https://arxiv.org/abs/2310.08560
- Rasmussen, P., Paliychuk, P., Beauvais, T., Ryan, J., & Chalef, D. (2025). Zep: A temporal knowledge graph architecture for agent memory. https://arxiv.org/abs/2501.13956
- Robertson, S., & Zaragoza, H. (2009). The probabilistic relevance framework: BM25 and beyond. *Foundations and Trends in Information Retrieval*, 3(4), 333–389. https://doi.org/10.1561/1500000019
- Schuirmann, D. J. (1987). A comparison of the two one-sided tests procedure and the power approach for assessing the equivalence of average bioavailability. *Journal of Pharmacokinetics and Biopharmaceutics*, 15(6), 657–680. https://doi.org/10.1007/BF01068419
- Shen, J., Yang, Y., Li, X., Li, H., Li, W., Yang, L., Deng, W., Ma, C., & Tu, S. (2026). QMemBench: Benchmarking query-conditioned agent memory for personalized e-commerce. https://arxiv.org/abs/2612.33267
- Tan, H., Zhang, Z., Ma, C., Chen, X., Dai, Q., & Dong, Z. (2025). MemBench: Towards more comprehensive evaluation on the memory of LLM-based agents. *Findings of ACL 2025*, 19336–19352. https://doi.org/10.18653/v1/2025.findings-acl.989 (arXiv 2506.21605)
- Wu, D., Wang, H., Yu, W., Zhang, Y., Chang, K.-W., & Yu, D. (2025). LongMemEval: Benchmarking chat assistants on long-term interactive memory. ICLR 2025. https://arxiv.org/abs/2410.10813

Software and the author's own records:

- Study protocol v3 (Busnello, 2026): https://doi.org/10.5281/zenodo.25814838
- Evidence package of the protocol v2 comparison (Busnello, 2026): https://doi.org/10.5281/zenodo.25685603
- BEAM confirmation report (Busnello, 2026), repository file `eval/q4-comparison/confirm-beam/RESULTS.md`: https://github.com/totobusnello/memoria-nox/blob/main/eval/q4-comparison/confirm-beam/RESULTS.md
- `rank-bm25` 0.2.2 (D. Brown): https://pypi.org/project/rank-bm25/0.2.2/
