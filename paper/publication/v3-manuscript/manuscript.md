# Retrieving marked turns on MemBench: the released nox-mem package and Mem0 without LLM extraction, under a deposited protocol

*First draft, written before any result of the study was read. Every `[RESULT: ...]` marker is empty on purpose.*

Luiz Antonio Busnello, Independent Researcher (ORCID 0009-0007-5911-8141)

## Abstract

Memory systems for LLM agents store past interactions and return some of them when a question arrives. We test whether the released nox-mem package (3.11.6) is equivalent to Mem0 (2.2.1) without LLM extraction in retrieving the turns that a benchmark marks as supporting an answer. The protocol, code and test manifest were deposited before any retained history was processed (doi:10.5281/zenodo.25814838). The data are 649 factual, first-person histories from one MemBench file, in 50 user clusters, ingested as one document per turn. Neither is self-contained: both send every turn and every question to the same external embedding service (Google Gemini API), with the same model and dimension and different task settings. The single confirmatory test is equivalence in mean nDCG@10 by two one-sided tests with a margin of 0.05, using a cluster bootstrap over users. Mean nDCG@10 was [RESULT: N mean] for nox-mem and [RESULT: M0 mean] for Mem0 without extraction; the difference M0 − N was [RESULT: difference] (90% interval [RESULT: 90% interval]; 95% interval [RESULT: 95% interval]). Reading under the fixed rule: [RESULT: reading sentence]. Mem0 with its own extraction was run once on 200 of the histories and is exploratory: its difference from nox-mem was [RESULT: MN − N and 95% interval]. Plain BM25, run as a descriptive arm, scored [RESULT: B mean]. The author develops nox-mem. One document per turn is also the unit in which nox-mem did best in an earlier study by the author, so every conclusion is limited to that unit.

## 1. Introduction

An agent that talks with one person over many sessions needs a way to find, later, what was said. Systems differ in what they store. Some keep the raw turns and index them. Others call a language model at ingestion to extract facts and store those (Chhikara et al., 2025; Packer et al., 2023; Rasmussen et al., 2025). Extraction adds model calls at ingestion, and it changes what a retrieval result is: a rewritten memory no longer corresponds to exactly one turn.

This paper asks a narrow question about one released package. nox-mem is a memory system developed by the author. It keeps each store in a local SQLite database, but its hybrid retrieval depends on an external embedding provider: the configuration tested here calls the Google Gemini API at ingestion and for every query. Mem0 can be configured to store raw text without extraction (`infer=False`), which makes it the closest match in what is stored. The question is whether, on short first-person factual histories, the two retrieve the marked turns equally well within a margin fixed in advance.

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

The source is MemBench (Tan et al., 2025), Hugging Face `PrestonTan/Membench`, revision `dac5304b3d470ffec847e4a6e90b2a7efee93314`, file `data2test/0-10k/FirstAgentDataLowLevel_multiple_0.json` (sha256 `230db3d72db4dd75f8dd9d0ff81fdb31171ede0721db6ee4b18a171560beee34`). No noise is added. Seven factual categories are used: simple, conditional, comparative, aggregative, post_processing, knowledge_update and noisy. `lowlevel_rec` and `RecMultiSession` are excluded because their content derives from third-party recommendation datasets with their own terms. The high-level file is not used.

Licence, as found on 2026-12-28: the authors' repository shows an MIT badge in its README, no commit held a LICENSE file, and the Hugging Face copy linked from the README has no card. We use the data for evaluation and publish ids, scores and code only.

The file holds 900 histories, 700 of them in the seven categories. Items opened during dataset selection are listed in `dev-inspected.json` as positions in the `100k` files. A history is excluded when its `(tid, question text)` equals that of an opened item (48 histories) or, failing that, when its question text alone equals that of an opened item (3 histories: ids 44, 305 and 517). A script applies the rules without anyone reading the items. This leaves **649 retained histories** and 91,772 turns. By category: aggregative 92, comparative 94, conditional 92, knowledge_update 91, noisy 94, post_processing 93, simple 93. Of the 74 opened items, 59 match one history each by `(tid, question text)` and 15, the high-level ones, match nothing in this file.

The rules do not guarantee separation. 216 of the 649 retained histories share their `tid` with an opened item and are kept. Question texts are compared for exact equality only, so paraphrases are not detected. Message lists are compared only as whole lists, and only against the histories of this file that match an opened item by `(tid, question text)`; the lists of the opened items in the `100k` files are not compared.

Histories with the same `tid` share people and places (proper-name overlap 0.33 against 0.02, measured during dataset selection), so `tid` is the cluster. There are 50 clusters.

The unit of ingestion is one document per turn (user message and agent reply together), identical for both systems. Gold is the set of turns in `target_step_id`; a gate checks that every gold index exists before any search. Ingestion never receives the question, choices, answer or gold indices.

Before the dataset was chosen, plain BM25 on opened histories gave recall@10 of 0.60 on this file. The choice of dataset, file and categories was made after seeing such numbers on development items only.

### 3.2 Arms

| Arm | System | Configuration | Histories |
|---|---|---|---|
| N | nox-mem 3.11.6 | npm package defaults; `gemini-embedding-001`, 3072 dimensions, from the external Google Gemini API, `task_type` sent; one file per turn; one SQLite store per history | all retained |
| M0 | Mem0 2.2.1, no extraction | `infer=False`; `gemini-embedding-001`, 3072 dimensions, no `task_type`; one record per turn; one local Qdrant per history | all retained |
| MN | Mem0 2.2.1 OSS with extraction | `infer=True`; `gpt-5.4-mini-2026-03-17`, `is_reasoning_model=True`; embedder `text-embedding-3-small`, 1536; one local Qdrant per history; one `add` with two messages per turn | 200 sampled |
| B | BM25 (descriptive) | `rank-bm25` 0.2.2, `BM25Okapi` with k1 1.5, b 0.75, epsilon 0.25; no model, no API call | all retained |

**Read-back configuration.** N runs `searchHybrid(q, 10)` with Reciprocal Rank Fusion (k=60), weights 1/1, 20 full-text candidates, one query variant and no `NOX_*` switch. M0 and MN run `search(top_k=10)` with the library's default threshold of 0.1 and no reranker. The input per turn is `User: …\nAgent: …`, sent by M0 as one `user` message and by MN as one `add` with `user` and `assistant` messages. nox-mem sends a `task_type` to the embedder (document at ingestion, query at search) and Mem0 sends none. Package integrity, lockfile and Python requirements are pinned and recorded in every output.

**Legs.** The pilot showed, in five development histories, a positive score from each declared retrieval leg: dense and lexical for M0, and dense, lexical and entity for MN. With `infer=False`, Mem0 2.2.1 links no entity, so the entity leg of M0 is empty by construction. The entity boost of MN was zero on the real question in three of the five histories and positive on a probe query in all five.

**Arm B.** The same document per turn, one index per history, 10 results. Text is lower-cased and split into runs of word characters (`\w+`), with no stemming and no stopword list. A result must share at least one token with the question; ties go to the earlier turn. Nothing is tuned. B was added on 2026-12-30, before any scored call; it was not in the pilot and was checked on synthetic turns only.

**Extraction model of MN.** The default of Mem0 2.2.1, `gpt-5-mini`, was shut down by the provider on 2026-12-11. The listed replacement is `gpt-6.1-terra`; the author chose `gpt-5.4-mini`, a model in the same small-model class as the retired default. MN therefore departs from the documented defaults in the extraction model, the local Qdrant store and `is_reasoning_model=True`. MN is run once. It differs from M0 in both extraction and embedder, so no difference between them is attributed to either.

**Sample of MN.** 200 retained histories (28,271 turns), allocated to the seven categories by largest remainder and ordered inside a category by `sha256("v3|" + category + "|" + tid + "|" + question)`. The size is the largest multiple of 10, up to 200, whose projected total spend stays within US$ 120.

**Attribution in MN.** A memory counts for the turns whose `add` call created or updated it, from the `ADD` and `UPDATE` events only. This is by construction and does not show that the fact is stated in that turn. A returned memory with neither event counts for no turn, keeps its position in the ranking and is counted and reported.

### 3.3 Outcomes

The primary outcome is nDCG@10 against the marked turns, per question, with binary gain and ideal DCG over `min(|gold|, 10)`. Each system is asked for 10 results. A result carrying several turn ids is expanded in ascending turn order at its rank; repeated turns count at their first position; the list is cut at 10 and not refilled. Secondary, descriptive outcomes are recall@10 (marked turns in the top 10 over all distinct marked turns) and nDCG@10 by category.

### 3.4 Failures, attempts and stopping

A search that fails or returns nothing after two retries scores 0 and is counted, and so does a history whose ingestion is incomplete or whose store is empty. Ingestion and search of a unit (one history, one arm) have three attempts each, counted when the adapter starts; after three, the unit is an adapter failure and scores 0. An output counts only if the adapter ended with exit code 0 and the output decodes into the expected fields. Write failures are counted from the store. A question with no gold index is removed by the gate and counted. The job stops for the author after 3 units in a row fail in a way other than "returns nothing"; stopping does not change scoring.

A resume after a crash uses up one attempt and may leave a store that differs from an uninterrupted one. For N, a journaled turn that ended with an error, or whose chunks are still in the store, is not repeated, and one whose chunks are gone is ingested again; the turn in flight is ingested again over what it left. For M0 and MN, a journaled turn is redone if a memory it added is gone; records tagged with a turn still to be done are deleted first, memories changed or deleted by the interrupted call are not restored, and in MN the recent-message context may then differ. B starts over and makes no call.

### 3.5 Cost and time

Every LLM and embedding call is metered, on one host, with arms run sequentially in rotating order and network time recorded apart. Costs are list price times metered tokens (estimated from characters for Gemini embeddings), not a billing reading. They are descriptive. Any percentile of search time is reported with the number of distinct queries behind it. The spend cap is US$ 130, and the pilot counts against it (US$ 1.63). The projection from the pilot was US$ 62.61 and 37.3 hours of sequential ingestion, and it assumed the prompt caching measured in the pilot (79% of MN input tokens). A run that reaches the cap is aborted and not tested.

### 3.6 Pilot

The pilot ran N, M0 and MN on five development histories (741 turns in all), excluded from the test set. It checked that the arms work and measured cost and time; its rankings were not scored against gold. All 741 turns had at least one record in N and M0, and 705 in MN, with no write errors, retried turns or failed provider calls.

### 3.7 Independence

The author develops nox-mem, built the adapters and runs the analysis. No independent party re-runs the study. The package is installed in a clean environment with tarball integrity and lockfile recorded, and adapters are not changed after the first scored call.

### 3.8 Deviations from the protocol

[RESULT: list every deviation that occurred during or after the run, each with date, reason and whether it was made before or after results were seen; or state that there was none. Resumes, a new deposited version, a changed scorer or analyser, and any second work directory belong here.]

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

**Estimand and intervals.** The estimand is the mean over questions of the paired difference in nDCG@10, failures counted as zero. Intervals are percentile intervals from a paired cluster bootstrap over `tid` with 10,000 resamples and seed 1. Equivalence holds if the 90% interval of M0 − N lies strictly inside ±0.05. There is one test, so no multiplicity correction is applied.

**Margin.** A mean difference of 0.05 is, for example, what one question in twenty losing a turn ranked first would produce, with no compensating gains. This illustrates the size and does not bound the lost evidence.

**Power.** A normal approximation used parameters from the earlier study's datasets (paired-difference standard deviation 0.35, intra-cluster correlation 0.02), because none existed for MemBench. With 649 histories in 50 clusters, the power to show equivalence was 90% for a true difference of zero and 62% for 0.02 (78% and 52% at a correlation of 0.05). An inconclusive result is possible and is reported as such.

**Completeness.** The analyser reports nothing unless the last job ended with exit code 0. An aborted run is scored, listed with its exit code and never tested.

### 4.1 Reading of each possible outcome

These sentences were written before the results. After the run, exactly one of the first five rows is kept.

| Outcome of the run | Condition | Sentence to report | What may be concluded | What may not be concluded |
|---|---|---|---|---|
| Equivalence shown | 90% interval inside ±0.05 | "M0 and N were equivalent within 0.05 nDCG@10 of marked turns." The 95% interval is reported beside it; no direction is claimed, even if it excludes zero. | For this file, unit and configuration, the mean difference is smaller than the margin. | That the systems are the same, equal per question or per category, or equivalent elsewhere. |
| Not shown, no direction | 90% interval crosses a margin, 95% interval includes zero | "Equivalence was not shown." | The data do not settle the question at this margin. | That the systems differ, or that they are similar. |
| Not shown, M0 higher | equivalence fails, 95% interval entirely above zero | "Equivalence was not shown; M0 scored higher." | Mem0 without extraction retrieved marked turns better on average here. | That the difference exceeds 0.05 unless the interval shows it; anything about answers or extraction. |
| Not shown, N higher | equivalence fails, 95% interval entirely below zero | "Equivalence was not shown; N scored higher." | The released package retrieved marked turns better on average here. | The same limits as the row above. The author's interest requires that this outcome be stated with the origin of the ingestion unit. |
| Aborted or incomplete run | exit code other than 0, or cap reached | "No test is reported." | Only what was run, listed with its exit code. | Any comparison presented as confirmatory. |

For MN and B there is a single reading whatever the values: report the difference and its interval, and draw no claim of equivalence, superiority or cost.

## 5. Results

[RESULT: run summary: exit code, units completed, resumes, attempts used, technical failures by arm, questions removed by the gold gate]

### 5.1 Confirmatory: M0 against N

| Questions | Clusters | N nDCG@10 | M0 nDCG@10 | M0 − N | 90% interval | 95% interval | Margin | Reading |
|---|---|---|---|---|---|---|---|---|
| [RESULT: questions] | [RESULT: clusters] | [RESULT: N] | [RESULT: M0] | [RESULT: difference] | [RESULT: ci90] | [RESULT: ci95] | 0.05 | [RESULT: reading] |

### 5.2 Descriptive, by arm

| Arm | Questions | nDCG@10 | recall@10 | Scored 0 by failure |
|---|---|---|---|---|
| N | [RESULT] | [RESULT] | [RESULT] | [RESULT] |
| M0 | [RESULT] | [RESULT] | [RESULT] | [RESULT] |
| MN (exploratory) | [RESULT] | [RESULT] | [RESULT] | [RESULT] |
| B | [RESULT] | [RESULT] | [RESULT] | [RESULT] |

### 5.3 Against plain BM25 (descriptive)

| Contrast | Questions | Difference | 95% interval |
|---|---|---|---|
| N − B | [RESULT] | [RESULT] | [RESULT] |
| M0 − B | [RESULT] | [RESULT] | [RESULT] |

### 5.4 Exploratory: Mem0 with extraction

| Contrast | Questions | Difference | 95% interval | Results without provenance | Questions affected |
|---|---|---|---|---|---|
| MN − N | [RESULT] | [RESULT] | [RESULT] | [RESULT] | [RESULT] |

### 5.5 nDCG@10 by category (descriptive)

| Category | Questions | N | M0 | MN (questions) | B |
|---|---|---|---|---|---|
| aggregative | [RESULT] | [RESULT] | [RESULT] | [RESULT] | [RESULT] |
| comparative | [RESULT] | [RESULT] | [RESULT] | [RESULT] | [RESULT] |
| conditional | [RESULT] | [RESULT] | [RESULT] | [RESULT] | [RESULT] |
| knowledge_update | [RESULT] | [RESULT] | [RESULT] | [RESULT] | [RESULT] |
| noisy | [RESULT] | [RESULT] | [RESULT] | [RESULT] | [RESULT] |
| post_processing | [RESULT] | [RESULT] | [RESULT] | [RESULT] | [RESULT] |
| simple | [RESULT] | [RESULT] | [RESULT] | [RESULT] | [RESULT] |

### 5.6 Sensitivity without technical failures

For B, a search that returns nothing follows from the arm's own rule, so dropping those pairs conditions the comparisons with B on lexical coverage.

| Contrast | Questions | Difference | 95% interval |
|---|---|---|---|
| M0 − N | [RESULT] | [RESULT] | [RESULT] |
| MN − N | [RESULT] | [RESULT] | [RESULT] |
| N − B | [RESULT] | [RESULT] | [RESULT] |
| M0 − B | [RESULT] | [RESULT] | [RESULT] |

### 5.7 Cost and time (descriptive)

| Arm | Turns | Cost (US$) | Ingestion time | Network time | Search time |
|---|---|---|---|---|---|
| N | [RESULT] | [RESULT] | [RESULT] | [RESULT] | [RESULT] |
| M0 | [RESULT] | [RESULT] | [RESULT] | [RESULT] | [RESULT] |
| MN | [RESULT] | [RESULT] | [RESULT] | [RESULT] | [RESULT] |
| B | [RESULT] | [RESULT] | [RESULT] | [RESULT] | [RESULT] |

## 6. Discussion

[RESULT: write after the reading of Section 4.1 is fixed. Cover only what that row allows. State the ingestion unit and its origin next to the main conclusion.]

## 7. Limitations

- Author interest. The author develops one of the two systems, built the adapters and runs the analysis. No independent party re-runs it.
- Ingestion unit. One document per turn is the setting in which nox-mem did best in an earlier study by the author on another dataset (BEAM). It is used because it is the unit Mem0 receives. That choice may favour nox-mem.
- Scope. One file of one benchmark, short histories, English, factual first-person questions. No claim about answer quality, other datasets, other units, Portuguese, production corpora, long histories, the effect of extraction or either product in general.
- Population. 649 retained histories. 216 share a `tid` with an opened item; paraphrases and partial message overlap are not checked.
- Exposure of the data to models. The dataset is public, so the models used may have seen it.
- Embedding settings. Same model and dimension for N and M0, with different task settings.
- MN. Run once, although extraction is stochastic. It departs from the documented defaults in model, store and one option, and it differs from M0 in both extraction and embedder.
- MN attribution. By construction from `add` events; it does not show that a fact is stated in the turn.
- Resume. A resumed ingestion may end in a different store (Section 3.4), and a resume uses up one attempt.
- Arm B. A minimal BM25 with no tokenizer of its own, no stemming and no stopwords. It was checked on synthetic turns only.
- Power. The variance and cluster correlation came from other datasets; the study may be inconclusive.
- Margin. 0.05 is a judgement of the author, illustrated but not derived from a user-facing effect.
- Cost. List price times metered tokens, with Gemini tokens estimated from characters. One host.
- Licence of the data. The MIT badge is not accompanied by a LICENSE file; no dataset text is deposited.
- Stores not deposited. Because stores contain dataset text, they are kept in two copies with a sha256 manifest and are not public.
- Failed searches score zero. A provider or adapter failure lowers the score of an arm; the sensitivity table shows the analysis without such pairs.

## Declaration of competing interest

The author is the developer of nox-mem, the package evaluated here and one of the two systems compared, and chose the design, the data and the baseline configuration. The author has no financial relationship with the developers of Mem0 or the authors of MemBench.

## Funding

The study received no external funding.

## Declaration of generative AI use

The author used Anthropic's Claude models through the Claude Code command-line agent to write and run the study code and to draft this manuscript. Earlier versions of the protocol and of its deposit package were reviewed read-only by LLM reviewers from other model families (Codex and Kimi), and their findings were checked before being accepted. The author reviewed and edited the content and takes full responsibility for it.

## Data and code availability

Protocol, run, scoring and analysis code, test manifest, requirements, pilot record and lockfile: doi:10.5281/zenodo.25814838 (text and records CC BY 4.0, code MIT). Repository: https://github.com/totobusnello/memoria-nox, directory `eval/memory-compare-v3/`.

After the run, the deposit will hold, per question and arm, the ranked turn ids, gold ids and score; MN memory-to-turn provenance; failure flags; effective configuration; search times; characters-per-token ratios; every metered provider call; sanitised logs; hash manifests; and the sources of the run, scorer and analyser. Errors are recorded by type name only. Results deposit: [RESULT: DOI of the results deposit].

No dataset text is deposited. MemBench is available from its authors (Hugging Face `PrestonTan/Membench`, revision above). The turns and questions of retained histories are sent to the Google Gemini API, and those of the MN sample also to OpenAI.

## References

See `references.md`.
