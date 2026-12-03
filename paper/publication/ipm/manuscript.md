# nox-mem: a single-file hybrid memory for LLM agents, and a pre-specified comparison against five memory systems

*Anonymized manuscript for double-anonymized review. Author identities, affiliations and repository links are on the separate title page.*

## Abstract

Persistent memory for large language model (LLM) agents is often a service of several databases and model calls. We describe nox-mem, which keeps each store in one SQLite file, fuses BM25 and dense retrieval by Reciprocal Rank Fusion, and indexes passages without a language model. We compare it with five memory systems (four produced scores) on one corpus (6,830 documents from LoCoMo and LongMemEval; 2,482 queries; nDCG@10), and with Mem0 under a protocol published before its first scored run. Against Mem0 with LLM fact extraction, the released nox-mem package shows no overall difference (+0.021, 95% CI [−0.009, 0.052]; at Mem0's default embedder, −0.019 [−0.049, 0.015]). Extraction is the cost: indexing took US$31.48–32.43 in provider spend with it and US$0.53 without it. On one host (post-hoc), the extracting configurations took 1.78 and 4.23 times as long per query. Without extraction, Mem0 on its hybrid store outperforms the package (+0.0516 [0.0326, 0.0685], exploratory), which scores 0.047 below its retrieval core, a loss exploratory runs tie to its lexical query and expansion; the core shows no overall difference. Three findings concern method. Mem0's BM25 leg is worth +0.056, against an earlier gap of 0.068 in nox-mem's favor (0.5013 vs 0.4331). In three of four extraction contrasts, the order reverses between turn-labelled LoCoMo and session-labelled LongMemEval. Mem0's extraction misattributed sources: 16 of 40 audited LoCoMo facts cite a turn that does not state them, against none of 20 on LongMemEval. EverOS, scored through a surface that requires a cross-encoder re-ranker, scores highest (0.6455).

## Highlights

- Against Mem0 with LLM fact extraction, the released nox-mem package showed no overall retrieval difference on 2,482 LoCoMo and LongMemEval queries, under a pre-published protocol.
- Extraction drove the indexing cost, raising provider spend about 60-fold; on one host, post-hoc, the extracting Mem0 configurations took 1.78 and 4.23 times as long per query.
- Without extraction, Mem0 on its own hybrid store outperformed the released package by 0.0516 nDCG@10 (exploratory), at the same indexing spend; nox-mem's retrieval core showed no overall difference.
- Mem0's BM25 leg added 0.056 nDCG@10, and in three of four extraction contrasts the order reversed between turn-labelled LoCoMo and session-labelled LongMemEval; comparisons must name every retrieval leg.
- Mem0's extraction misattributed sources: 16 of 40 audited LoCoMo facts cited a turn that does not state them, against none of 20 on LongMemEval.

**Keywords:** LLM agents; agent memory; hybrid retrieval; reciprocal rank fusion; retrieval evaluation; reproducibility

---

## 1. Introduction

An LLM agent that runs for weeks loses what it learned whenever its context window is reset or compacted: decisions, incidents, who owns what. Memory systems for agents address this by writing what the agent should keep into an external store and retrieving from it on later turns. Several such systems are now available as libraries or services, among them Mem0 (Chhikara et al., 2025), Zep (Rasmussen et al., 2025), Letta, formerly MemGPT (Packer et al., 2023), and EverOS (C. Hu et al., 2026a). They differ in what they store (raw text, extracted facts, graphs), in how they rank, and in what they need to run: several deployments combine a relational database, a vector database and one or more paid model APIs (Table 9).

Two questions matter to someone choosing among them, and the published record answers neither well. The first is how the systems compare on retrieval quality when given the same corpus and the same queries. Vendor reports use different benchmarks, different metrics (often an LLM-judged answer accuracy, not a retrieval metric) and different backbones, and the benchmark a vendor reports on is sometimes authored by the vendor (C. Hu et al., 2026b). The second is what a memory system costs to operate: how many services, which keys, how much memory, how long each query takes.

This paper reports a system built for the second question and a comparison designed for the first. nox-mem stores each agent's memory in one SQLite file. Retrieval combines a lexical channel (SQLite FTS5 with BM25; Robertson & Zaragoza, 2009) and a dense channel (one embedding model, exact search through sqlite-vec; Garcia, 2024), fused by Reciprocal Rank Fusion (RRF; Cormack et al., 2009). Ranking adds a salience score built from hand-set weights over importance, recency, access and an operator-assignable severity we call *pain*; a change to the ranking can run first in a shadow mode that logs without reordering, a practice some changes bypassed (Section 3.4). No ranking weight is learned; the dense channel uses a pre-trained embedding model from a provider. Indexing a passage calls no language model: the only model call on that path is the embedding of each chunk, although separate maintenance jobs (topic extraction, graph relations) do call one (Section 3.2). The system has served a fleet of six agents in production since March 2026.

The comparison ran in two stages on one corpus of 6,830 documents (6,822 distinct identifiers) drawn from LoCoMo (Maharana et al., 2024) and LongMemEval (Wu et al., 2025), scored by nDCG@10 against fixed gold labels. The first stage attempted five competing systems (Mem0, Zep, Letta, agentmemory [Ghumare, 2026] and EverOS); three produced full-set scores, agentmemory produced scores on a 100-query sample, and Letta produced none. Its execution plan, principles and anti-cherry-pick rules were committed to the repository before the first run, though not registered with an external registry. Its embedding-matched run put nox-mem's retrieval core ahead of a Mem0 that stored raw passages and ranked by dense similarity alone. Auditing that run for this revision, we found that Mem0 had run without its BM25 leg and without its fact extraction, on a vector store that is not its default, and that nox-mem had been scored through the evaluation harness rather than the released package (Section 4.5.1). The second stage repeats the nox-mem–Mem0 comparison under a protocol published in the public repository before its first scored call: Mem0 2.0.10 on its default store with BM25, storing raw passages, extracting facts with an LLM, and at its documented default (which needed two repairs to run), against both the harness core and the nox-mem package as installed from npm (Section 4.5.2).

The second stage changes the main result. Against Mem0 with LLM extraction, neither pre-specified overall contrast with the released nox-mem package shows a difference, although the systems differ by dataset. Extraction is where the cost lies: it made indexing the corpus about 60 times more expensive in provider spend than embedding it, which by the same rule costs Mem0 and nox-mem the same, and in a post-hoc measurement on one host the two extracting configurations took 1.8 and 4.2 times as long per query as the package. Without extraction, Mem0 on its own hybrid store is as cheap to index as nox-mem and, in an exploratory contrast, outperforms the released package; in exploratory runs on the same queries the package's deficit against its own core disappears with OR matching and query expansion off, and nox-mem's retrieval core shows no overall difference from Mem0 without extraction. For a deployer, the expensive step of an LLM memory is the extraction, and on these benchmarks it did not improve overall retrieval.

Our contributions are:

1. **A two-stage, same-corpus retrieval comparison** of nox-mem against five memory systems (Section 4), under native embedders, a matched embedder and a second protocol published before its first scored call, with the unfavorable results and the deployment failures reported beside the favorable ones. The released package shows no overall difference from Mem0 with extraction and, in an exploratory contrast, scores below Mem0 without it; a third system, scored through a search surface that requires a cross-encoder re-ranker (4 B parameters in our runs), has the highest score on the full query set.
2. **A measurement of what extraction costs** (Sections 4.5.2 and 5.4). Indexing the corpus cost US$31.48–32.43 in provider spend with Mem0's extraction and US$0.53 without it, for Mem0 and, by the same rule, for nox-mem; on one host, in a post-hoc measurement, Mem0 with extraction took 1.78 times as long per query as nox-mem 3.11.2, Mem0 at its default 4.23 times and Mem0 without extraction 1.10 times. Separately, from production measurements, the system runs from one SQLite file with a 399 MB query process.
3. **Three findings on how memory systems should be compared** (Section 4.5.2). Enabling one retrieval leg, Mem0's BM25, on the same store moves Mem0 by +0.056 nDCG@10, most of the gap an earlier run reported between the two systems (0.5013 against 0.4331); in three of four extraction contrasts, the order of the systems reverses between turn-labelled LoCoMo and session-labelled LongMemEval, with gold granularity as a candidate explanation that this design cannot isolate; and LLM extraction credited 16 of 40 audited LoCoMo facts to turns that do not state them, a failure a document-level metric can score but cannot name.
4. **An ablation and a cross-benchmark evaluation** (Sections 4.5.2 and 5) that locate where ranking gains and losses come from: section-aware ranking carries the boost stack's gain, the severity signal the system was first built around shows no significant effect in a 31-query ablation, and, in exploratory runs on the same queries, the released package's loss of 0.047 against its own retrieval core disappears when its conjunctive lexical query is replaced by OR matching and query expansion is turned off.

Four results run against the system's own framing, and we report them for that reason. The lead of the first stage does not survive the second. In an exploratory contrast, Mem0 without extraction outperforms the released package, which also scores below its own retrieval core. The severity signal has no significant isolated effect on retrieval, and section-aware ranking, a simpler mechanism, carries the gain of the boost stack. And on the multi-hop track of EverMemBench, nox-mem trails the best published memory system on the same backbone. We do not claim state-of-the-art results: EverOS outperforms nox-mem on both datasets of the comparison, and on EverMemBench with Gemini-3-flash the full-context baseline outperforms both memory systems we compare.

### 1.1 Research objectives

This study has three objectives.

**RO1.** To measure how memory systems for LLM agents compare on retrieval quality when they receive the same corpus, the same queries and the same metric, and whether their ordering holds when the configuration changes (Section 4).

**RO2.** To assess what a single-file memory design, with conventional hybrid retrieval, no trained ranking component and no language model on its passage-indexing path, achieves against systems that run on several services or extract facts with an LLM, and what the measurements available for each configuration show about its indexing spend, query latency and operating requirements (Sections 3, 4.5.2, 4.8 and 5.4).

**RO3.** To identify which components of the ranking stack produce the measured gains, including the severity signal the design was built around (Section 5.1), and how the design behaves on benchmarks outside the comparison (Sections 5.2 and 5.3).

The rest of the paper is organized as follows. Section 2 places the design and the comparison in the literature. Section 3 describes the system. Section 4 describes the data and samples (Section 4.3) and reports the cross-system comparison. Section 5 reports the ablation, the EverMemBench and LongMemEval evaluations and the operational profile. Section 6 discusses the practical and theoretical implications of the results and their limits, and Section 7 concludes.

## 2. Related work

### 2.1 Memory systems for LLM agents

Surveys organize agent memory by what is stored and how it is written, read and managed (Z. Zhang et al., 2025), and self-evolving agents by what, when, how and where they adapt (Gao et al., 2026). Against either taxonomy nox-mem is a narrow instance: one storage substrate, one embedding model, a hand-specified write and retention policy, and no learned component.

Deployed systems and their close relatives fall into several families. Vector stores with a metadata layer, such as Mem0 (Chhikara et al., 2025), extract facts from dialogue with an LLM and index them. Operating-system-style architectures, such as MemGPT (Packer et al., 2023), page items between a fixed context and archival storage; nox-mem does not page, and an item it fails to surface is ranked low rather than evicted, which a change to the ranker can recover. Temporal and graph services, such as Zep (Rasmussen et al., 2025), build a knowledge graph with validity intervals over the conversation. Memory operating systems, such as EverMemOS (C. Hu et al., 2026a) and MemOS (Li et al., 2025), organize memory into managed units with their own lifecycle; EverMemOS also re-ranks retrieved episodes with a re-ranker model, which the EverOS release we ran requires (Section 4.2). Graph-based retrieval for RAG, such as HippoRAG (Gutiérrez et al., 2024), HippoRAG 2 (Gutiérrez et al., 2025) and LightRAG (Guo et al., 2025), spends an LLM call per chunk to build the graph; nox-mem's graph path is a SQL and regular-expression walk over extracted relations with no LLM call at query time, which makes it cheap; what it costs in multi-hop expressiveness is not isolated here. At the other end, MeMo (Quek et al., 2026) encodes new knowledge into a separately trained memory model, the opposite of an inspectable store.

### 2.2 Scoring and forgetting

The closest prior art to the salience score is Generative Agents (Park et al., 2023), which ranks a memory stream by recency, importance and relevance. We do not claim that shape as new. Two things differ. nox-mem adds a severity value persisted on each chunk and set by the operator or, by default, by a fixed keyword rule at ingest; and it has a shadow mode, in which a ranking change is logged before it reorders anything, although the salience and boost changes of May 2026 went live without it (Section 3.4). MemoryBank (Zhong et al., 2024) forgets on an Ebbinghaus-style curve per item; nox-mem uses an integer retention window per chunk type, coarser but readable and editable in place. NuggetIndex (Zerhoudi et al., 2026) goes further: each retrieval unit has its own validity interval and lifecycle state, and invalid units are removed before ranking; nox-mem's retention window is set per chunk type, not per fact (Section 3.2). What an agent stores also changes what it does next. Xiong et al. (2026) find that agents tend to repeat the output of a retrieved record whose input is similar to the task, so errors in stored records can compound, and that deleting records by their past usefulness can improve performance when usefulness is judged reliably. Their agents store task executions, not conversations, so the effect may differ for conversational memory.

A recent line of work learns the memory policy instead of fixing it: what to write (Mem-α; Wang et al., 2025), which management operation to apply (Memory-R1; Yan et al., 2026), when to curate context (Memory as Action; Y. Zhang et al., 2026), and how to keep a constant-size state across turns (MEM1; Z. Zhou et al., 2026; MemAgent, Yu et al., 2026). Each replaces a hand-written rule with a trained one and reports gains from doing so. nox-mem takes the opposite position: a policy that fits on one screen, can be diffed and reverted, and cannot discover per corpus what a trained policy finds. This paper does not measure that gap.

### 2.3 Raw history against constructed memory

Most deployed memory systems construct something from the conversation before they retrieve: extracted facts, summaries, graphs. A group of controlled studies from 2026 asks whether that construction pays for itself, and mostly finds that it does not. Y. Zhou et al. (2026a) compared six explicit memory systems with retrieval over the raw history and found localized gains but no consistent advantage over a strong raw-history baseline. Their reproduction of LightMem (Fang et al., 2026) found that changing only the retriever over a fixed constructed store moved answer accuracy substantially, and that retrieval over constructed memory did not consistently beat retrieval over raw turns (Y. Zhou et al., 2026b). Bao et al. (2026) ranked naive retrieval with re-ranking over raw turns first among the compared memory systems, EverMemOS, MemOS and Mem0 among them, in most of their benchmark and model settings; X. He et al. (2026) reached the same direction on a partly overlapping set of systems and different benchmarks. Yuan et al. (2026) crossed three write strategies (raw chunks, extracted facts, summaries) with three retrieval methods and found retrieval to matter more than write-time sophistication. Pan et al. (2025) show that the size of the stored unit matters: turn-level, session-level and summary-based units each limit retrieval accuracy; we did not vary the size of the memory unit. Xu et al. (2026) report the same pattern for construction cost: complex memory construction "incurs high costs with marginal performance gains" on LongMemEval and LoCoMo, and their lightweight construction needs about 2.7% of the tokens of complex architectures. Their metric is answer accuracy, not retrieval quality. In a pre-registered test, Sharma and Lall (2026) found raw turns selected by a typed decision model non-inferior to an LLM-extraction memory at a tight context budget on LoCoMo, while extraction was more accurate at generous budgets. Work on conversational retrieval-augmented generation in this journal also treats the dialogue history as evidence for retrieval: Mo et al. (2026) use previous search results and the dependence between turns, and report about a 10% absolute gain over the second-best method on conversational search benchmarks. Constructed-memory systems continue to report strong results on the same benchmarks (Ma et al., 2026, among others: SimpleMem, Liu et al., 2026; RecMem, Dai et al., 2026; TiMem, Li et al., 2026).

nox-mem sits mostly on the raw side of this divide: it retrieves stored passages as they were ingested, and its construction steps, the nightly extraction into topic files (Section 3.2) and the LLM-extracted knowledge graph, add to the store. One step did replace passages: a weekly compaction, run from April to October 2026 and then stopped, replaced 10,204 chunks with 210 LLM summaries (Section 3.2). The finding of Yuan et al. (2026) that the retrieval method dominates is consistent with ours, from a different direction: in Section 4 a change of configuration that included the embedder reordered two systems, although that change did not isolate the embedder (Section 4.5).

### 2.4 Comparing memory systems

Retrieval evaluation across heterogeneous collections follows the zero-shot discipline of BEIR (Thakur et al., 2021), and embedding evaluation the conventions of MTEB (Muennighoff et al., 2023). Both bear on a comparison of memory systems, because each system ships with its own embedder: a comparison under native defaults measures the system and its embedder together, and only a matched-embedder variant separates them, and then only partly (Section 4.5). Conversational memory benchmarks follow the multi-session setting of Xu et al. (2022). LoCoMo (Maharana et al., 2024) and LongMemEval (Wu et al., 2025) provide gold evidence per question, which allows a retrieval metric; EverMemBench (C. Hu et al., 2026b) targets multi-party, long-horizon collaboration and reports accuracy per category, LLM-judged for open-ended recall and multiple-choice for memory awareness and profile understanding. HaluMem (D. Chen et al., 2026) measures hallucination in memory systems, a dimension we do not evaluate. MemBench (Tan et al., 2025) scores memory by accuracy, recall, capacity and temporal efficiency; we report retrieval quality and latency, but not capacity.

Studies that place several memory systems under one protocol are recent. MemoryAgentBench (Y. Hu et al., 2026) defines four competencies and finds that no method masters all of them; Wu et al. (2026) re-implement existing methods as modules of one framework; Shao et al. (2026) show that reliability loss with scale is not a single phenomenon. The raw-history studies above also compare systems under one harness, on answer accuracy. We found no study that sets Mem0, Zep, EverOS and Letta against one corpus on a retrieval metric, with a matched-embedder variant and the deployment failures reported; Section 4 addresses that gap, with the limits it states (only nox-mem and Mem0 ran under both embedder conditions, and Letta produced no number).

## 3. System

This section describes nox-mem as it ran in production between May and September 2026, the period of the experiments in Sections 4 and 5. Several parts changed during that period, and the dates are given where they matter. The experiments did not all exercise the same parts: Section 4.1 states which code each comparison scored.

### 3.1 Storage

Each store is one SQLite file in write-ahead-logging mode: one per agent plus a shared workspace store, opened by the same binary according to an environment variable. A store holds four kinds of table.

- **Chunks.** One row per passage, with its source file, type, dates, a severity (`pain`), a retention window (`retention_days`), a section label for entity files (`section`, `section_boost`), importance, access count and last access time. Provenance is per chunk: every search result carries its source file, and the HTTP API also returns the chunk identifier; the command-line and agent (MCP) outputs added the identifier on 2026-11-07.
- **Lexical index.** An FTS5 virtual table over the chunk text, kept in sync by triggers, with the `unicode61 remove_diacritics 2` tokenizer (accent folding, no stemming; it replaced a Porter stemmer that mis-stemmed Portuguese).
- **Vector index.** A sqlite-vec virtual table of 3072-dimensional float32 embeddings from `gemini-embedding-001` (Lee et al., 2025), with a map table from vector row identifiers to chunk identifiers. Search is exact; there is no approximate index.
- **Knowledge graph.** Entities and typed relations extracted by an LLM, each relation with a confidence that decays over time, a 90-day expiry unless reconfirmed, and a link to its evidence chunk.

An append-only audit table records the destructive operations wrapped by the audit layer, and those operations take a policy-gated atomic snapshot of the file before they run. In production on 2026-09-09 the main store held 67,724 chunks, and the seven stores together held 79,220.

### 3.2 Ingestion and retention

A file watcher (`inotifywait`) re-ingests a Markdown or JSON file when it changes. Until 2026-10-14 it used a per-file debounce of 15 seconds on the leading edge: the first write triggered ingestion, and further writes in the next 15 seconds were ignored. Since then it ingests on every completed write. Ingestion splits Markdown on second- and third-level headings, sub-splits sections longer than 500 words, merges fragments shorter than 20 words into the previous chunk, and replaces all chunks of the file in one transaction, so re-ingestion is idempotent. Before storage, ingestion redacts secrets and personal identifiers (from 2026-05-19) and repairs mis-encoded characters, so a stored passage is the source text after these two steps. The type of a chunk follows from the path of its file (decisions, lessons, people, projects, pending items, daily notes, shared team documents and so on), and the type sets its retention window: never for feedback and people, 365 days for decisions and projects, 180 for lessons and digests, 120 for team documents, 90 for daily notes and for untyped chunks, 60 for graph nodes, 30 for pending items. A `retention` comment in the first 30 lines of a file overrides the type's window, and promotion to the core tier removes it. The window does not delete anything: it sets the half-life of the recency term of Section 3.4. Entity files have a fixed three-section shape (frontmatter, a compiled summary, a timeline) and are ingested section by section, so each chunk carries its section label.

A nightly job sends recent daily notes to an LLM, which extracts decisions, lessons and similar items into topic files; the watcher then re-ingests them. A `crystallize` command stores a caller-supplied procedure as one chunk, with no LLM involved. Duplicates are suppressed before they are appended (cosine similarity above 0.85, or word overlap above 70% without embeddings) and logged. One job did remove passages: from April to October 2026 a weekly `compact` run replaced 10,204 chunks with 210 LLM summaries and deleted the originals. It was stopped on 2026-10-14.

### 3.3 Retrieval

Retrieval runs in three layers (Fig. 1).

**Lexical.** FTS5 scores the query with BM25 over the chunk text, source path and type, weighted 1.0, 0.5 and 0.5. The query sanitizer replaces every character that is not a letter, digit or space with a space, and FTS5 reads the result as a conjunction: a chunk matches only if it contains every word of the query. A question in natural language therefore rarely matches in this layer.

**Query expansion.** An LLM (`gemini-2.5-flash-lite`) rewrote each query into up to two variants, and each variant was searched in the lexical layer as one more ranked list, so a search fused up to four lists. Expansion was on by default throughout the period.

**Dense.** The query is embedded with the retrieval-query task type (chunks use the retrieval-document type), and the nearest chunks are found by exact L2 search.

**Fusion.** The ranked lists are merged by RRF with the standard constant k = 60 (Cormack et al., 2009). Hits of the same chunk from different lists are joined by source file and the first 50 characters of their text, and a chunk found by both layers is marked hybrid. A diversity filter then shapes the final list: at most two results per file (three for entity sections, from 2026-05-21), no result whose first 180 characters overlap a higher-ranked one with a Jaccard similarity above 0.85, and no chunk type above 60% of the results.

Before fusion, each layer adjusts its scores with boosts that are summed, never multiplied by each other: $\mathit{score} = \mathit{base} \times (1 + \sum \delta)$. A boost with weight w contributes δ = w − 1. Entity-file sections are weighted 2.0 (compiled), 1.5 (frontmatter) and 0.8 (timeline), with 1.0 for chunks without a section. Chunks of the decision, lesson, person, project and pending types receive δ = +1.0 in the lexical layer and +0.5 in the dense layer; chunks from the last 7 days receive +0.5 and +0.2. The 7 days are counted from the chunk's source date, which for an undated typed file is the date of its last ingestion, so each re-ingestion renews the boost. From 2026-05-19 both layers also apply a source-type delta (twelve source categories, weights from 0.7 to 2.0); from 2026-05-21 it is suppressed for chunks with a section label unless the query names more than one knowledge-graph entity. The salience term of Section 3.4 enters as one more delta, bounded to [−0.5, +0.5]. These deltas replaced earlier multiplicative boosts.

A separate **knowledge-graph path** answers entity queries by walking `kg_relations` with SQL and regular expressions. It makes no model call at query time. From 2026-05-17 to 2026-10-22, search responses could also carry a block of knowledge-graph triples beside the ranked results; the ranked results themselves were unchanged.

**Figure 1.** Architecture of nox-mem: watcher and ingestion into a single SQLite file holding the chunk table, the FTS5 index, the sqlite-vec index and the knowledge graph; query expansion into the lexical layer (on by default in the period described), the lexical layer requiring every query word, the dense layer, RRF over up to four lists and the diversity filter, with summed boosts and the salience delta; the knowledge-graph path; and the read-only session brief. *(figure file: `figures/figure1.pdf`)*

### 3.4 Salience and the shadow gate

The salience score states a principle and ships in a different form. The principle is multiplicative: a memory should score high when it is recent, severe and important at once. In production it is additive,

$$\mathit{salience} = 0.55\,\mathit{importance} + 0.15\,\mathit{recency} + 0.10\,\mathit{pain} + 0.20\,\mathit{access},$$

because the product compressed 99.7% of chunks into the range [0.05, 0.40] (S1, Section 5.1). Importance follows the chunk type. Recency halves over the chunk's retention window (it is 0.5 at the end of the window and never reaches zero) and is recomputed at every retrieval from the time of last access, so no batch job ages the store and each access resets a chunk's clock. Pain is a severity in [0.1, 1.0] assigned at ingest by a fixed rule, from a base per chunk type (0.2 when the type has none) raised by 0.5 when the text matches an incident or outage pattern. Until 2026-08-19 no interface let the operator set it (only a direct write to the column); since then entity-file ingestion accepts an explicit value. Nothing changes pain after ingest, so it measures whether a chunk talks about a failure, not how severe a failure was.

An environment variable sets the score's mode: `shadow` computes and logs the score without applying it; `active` adds salience − 0.5 to each layer's boosts; `off` disables it for ablations. The intended practice is to run a ranking change in shadow mode before activation, with the score's distribution exposed on a health endpoint, and to promote it by an operator decision. The practice was not followed in May 2026. The additive salience and the reworked boosts entered production on 2026-05-19 with salience already active and the boosts on by default, and the changes of 2026-05-20 and 2026-05-21 (the entity condition on the source-type delta and the per-file limit) also shipped on by default, with an environment variable to roll them back; they were validated offline, not in shadow. Later changes, the temporal re-ranking and the diversity term of the brief, did run in shadow first.

### 3.5 Session brief

Each new session can load a brief: the top chunks by salience within a scope, returned by one HTTP call and injected at session start. The brief reads the store without touching access counts, so serving it does not feed the salience signal it ranks by. In production the first version served only 83 distinct chunks across 46.8k serves in 7 days (0.18% diversity) while 931 recent, relevant chunks were never served; after two designs that failed in production, a diversity term that ranks by time since last serve reached all 184 eligible entity files on 2026-06-27. The measured account is in the supplementary material (S3, Section S3.5; S1, Section 3.5, gives a summary).

### 3.6 Interfaces

The same store is reached through a command-line interface, an HTTP API and a Model Context Protocol server. Two primitives form the public contract: hybrid `search`, and `answer`, which retrieves 8 chunks by default, asks an LLM for an answer with inline chunk citations and retries once if a citation points outside the retrieved set. A temporal filter (`--as-of`, `--changed-since`), applied as a SQL pre-filter on the candidates rather than as a ranking boost, exists only in the npm package, from version 3.4.0 (2026-09-28); it was not part of the production system during the experiments.

## 4. Pre-specified comparison with five memory systems

### 4.1 Design

The execution plan for the comparison was first committed on 2026-05-21 (the file is named and dated for the planned sprint, 2026-05-23 to 2026-05-25), before the first run (a capped smoke on 2026-05-23), in a repository that was public at the time: it had been made public on 2026-05-05, and it was private for part of June 2026 and public again from 2026-06-30. It fixed six principles and an anti-cherry-pick statement. The principles: an identical corpus, ingested through each system's native API; an identical query set and gold labels; each system at its publicly documented default configuration; a cutoff of k = 10 for all; each system's native embedding provider, with an all-Gemini embedding-matched variant planned as a side experiment; and hardware declared per run. The anti-cherry-pick statement requires that both datasets and all query categories be reported whether favorable or not, and that a system that fails setup be reported with its reason rather than omitted. The plan named version ranges rather than exact pins, and it was not registered with an external registry. The tables in this section were written after the runs. Several principles were not met, and we state each departure here rather than only where it arises. (i) Not every system was ingested through its own interface: the nox-mem scored in this section is the evaluation harness's implementation of its retrieval core, with its own store and loader (Section 4.2). (ii) Not every system ran at its documented default: Mem0 stored raw passages without its LLM fact extraction, and Zep and EverOS ran with replaced embedders (Table 1). (iii) The plan specified LongMemEval with n = 100 shuffled with seed 42, and LoCoMo both as "full" and as n = 100; the canonical run instead scored the first 100 lines of each query file (Section 4.3). (iv) Hardware was not declared per run, and the matched run ran on a personal laptop. (v) The plan required worst-case latency as well as the median; Table 7 reports medians only.

The plan also set a success criterion: nox-mem among the top three on at least two of four metrics (nDCG@10, R@10, MRR, latency). In the canonical run only three systems produced numbers, so the criterion holds by construction on the three quality metrics and carries no evidential weight, and latency was not captured across systems. We therefore do not report the criterion as passed and rest the comparison on the results below.

### 4.2 Systems

The five competitors were chosen by GitHub stars, recent commit activity and overlap with the scope of nox-mem (Table 1). Adapters for two graph-based retrieval-augmented generation systems, LightRAG (Guo et al., 2025) and HippoRAG 2 (Gutiérrez et al., 2025), were also written and run on 20 queries in May 2026: HippoRAG 2 over the full corpus, and LightRAG with its ingestion capped at about a fifth of it, its full-corpus graph build being deferred. Neither was among the plan's competitors, the technical report treats them as retrieval references outside the memory-system comparison, and they are not scored here.

The nox-mem scored in this section is not the full system of Section 3. It is the evaluation harness's implementation of nox-mem's retrieval core, with its own SQLite store and loader: BM25 over the chunk text with OR between the query terms (production used a conjunction, Section 3.3), exact dense search with the same embedder, and RRF with k = 60. None of the boosts, the salience score, the query expansion, the diversity filter or the knowledge graph of Section 3 run in it, and no nox-mem version or commit was recorded for these runs. The first-stage comparison therefore measures the retrieval core that the production system builds on, not the production system. The second stage (Section 4.5.2) scores both: the harness core (N-core) and the released package, nox-mem 3.11.2 installed from npm (N-prod).

**Table 1.** Systems compared, with versions and configuration. Where a run departed from the documented default, both are given.

| System | Install | Version | Configuration (documented default; as run, where different) |
|---|---|---|---|
| nox-mem | harness implementation (Section 4.2); npm package (Section 4.5.2) | not recorded (harness); 3.11.2 (package) | the harness's retrieval core: FTS5 BM25 with OR between terms, `gemini-embedding-001` 3072-d exact search, RRF (k = 60); no boosts, salience, expansion, diversity filter or knowledge graph |
| Mem0 | `pip install mem0ai` | `0.1.114` (canonical); 2.0.10 (embedding-matched run and protocol v2, Section 4.5) | default: LLM fact extraction at ingest, Qdrant, OpenAI `text-embedding-3-small` 1536-d. As run in the first stage: raw passages, no extraction (`infer=False`); faiss (canonical) or Chroma (matched); telemetry off. Protocol v2: Qdrant, with and without extraction, and once at its documented default with two repairs (Section 4.5.2) |
| Zep | Docker | `0.27.2` | default: a local 384-d embedder, with summarizer, entity and intent extractors on. As run: OpenAI `text-embedding-3-small` 1536-d, extractors off; no re-ranker |
| Letta | `pip install letta` | `0.6.6` | SQLite backend; retrieval through an agent turn, the only search path of this version |
| agentmemory | daemon (REST) | 0.9.21 pinned in the adapter; installed unpinned, version run not recorded | as run: the lexical (BM25) `search` endpoint, not the hybrid `smart-search`; ingestion marks near-duplicates (Jaccard > 0.7) as superseded |
| EverOS | `pip install everos` | `1.3.1` | default: `Qwen3-Embedding-4B` and `Qwen3-Reranker-4B`. As run: `gemini-embedding-001` 3072-d (override) and `Qwen3-Reranker-4B` (hosted); an LLM (`gemini-2.5-flash-lite`) extracts topics at ingest |

### 4.3 Data, samples and metric

**Corpus.** The corpus is the union of the evidence passages of two public benchmarks. LoCoMo (Maharana et al., 2024) contributes 5,882 dialogue turns from its ten long conversations, one document per turn. LongMemEval (Wu et al., 2025) contributes 948 chat sessions from its oracle variant, one document per session. The oracle variant holds only the sessions that contain each question's evidence, without the distractor sessions of the benchmark's larger variants (Section 6.3). The union holds 6,830 documents with 6,822 distinct identifiers. The eight shared identifiers are LongMemEval sessions that appear under more than one question with different text; Section 4.5 explains how each system handled them.

**Queries and gold labels.** LoCoMo has 1,986 questions. We keep 1,982: the other four list no evidence turn, so they have no gold label. All 500 LongMemEval questions are kept, for 2,482 queries in total. The gold labels are the benchmarks' own: the evidence turns for LoCoMo and the answer sessions for LongMemEval. Every gold document exists in the corpus. Section 4.7 maps the native question types to six categories.

**Metric.** Retrieval is scored by nDCG@10 with binary relevance, with recall@10 (R@10) and mean reciprocal rank (MRR) alongside. A retrieved identifier counts once, at the rank of its first occurrence. Latency is wall-clock time around the adapter call.

**Samples.** Table 2 lists every query sample used in this paper, with its size, how it was drawn and the section that uses it.

**Table 2.** Query samples used in this paper.

| Sample | Drawn from | Size | How it was drawn | Section |
|---|---|---|---|---|
| Comparison, canonical run | the comparison query set | 100 queries per dataset | first 100 lines of each query file built for the run; not retained (see below) | 4.4 |
| Comparison, full set | the comparison query set | 2,482 queries | all queries | 4.5–4.7 |
| Ablation set | a synthetic set generated with 500 chunks | 100 queries | generated by a script (seed 42) that picks gold chunks the boost stack promotes | 5.1 |
| Severity ablation | internal queries whose answer is an incident or an operational lesson | 31 queries | six chosen by hand, the rest by keyword and category match | 5.1 |
| Severity follow-up | internal golden set | 60 queries | the whole set; lexical layer only | 5.1 |
| EverMemBench | the five released batches | 3,121 queries | all queries | 5.2 |
| Fact-to-source audit | the 18,983 records of Mem0 with extraction (M1) | 60 records | rule frozen before the run (seed 42), stratified by dataset, with 10 LoCoMo records at conversation or dataset boundaries | 4.5.2 |
| Latency, one host | the comparison query set | 300 queries | seed 42, 240 LoCoMo and 60 LongMemEval, in six blocks of 50 | 5.4 |
| LongMemEval task accuracy | LongMemEval, oracle variant | 300 questions | stratified: 30 per cell over ten cells, formed by the six question types and whether the question tests abstention (seed 42) | 5.3 |

The internal query sets of Section 5.1 come from the system's own development, and no record shows a second annotator; their scores describe retrieval on this system's operational questions and are not comparable with benchmark scores.

**The canonical-run sample.** The canonical run scored the first 100 queries of each dataset's query file. The files were built for that run, and notes kept at the time specify that LoCoMo questions were interleaved across the ten conversations; no order is recorded for LongMemEval. The files and the per-query outputs were not retained. The exact 200 queries therefore cannot be reconstructed, and the canonical figures cannot be rescored.

To check whether a 100-query sample could by itself produce the reversal reported in Section 4.5, we resampled the embedding-matched run, which kept per-query outputs for all 2,482 queries. Over 10,000 random subsets of 100 queries per dataset, Mem0 scored above nox-mem in 3.4% of LoCoMo subsets and in none of the LongMemEval subsets. Sample size alone is therefore an unlikely explanation. This check does not separate the effect of the sample from the effect of the configuration in the canonical run, because the canonical sample itself is lost.

The numbers reported here come from these runs:

- the **canonical run** (2026-06-15), on a dedicated cloud pod, 100 queries per dataset, native embedders;
- the **embedding-matched run** (2026-06-29), on a personal laptop, nox-mem and Mem0 both on `gemini-embedding-001` at 3072 dimensions, all 2,482 queries;
- the **generic-embedding re-run** of nox-mem (2026-06-29 to 06-30), on the same laptop, without Gemini's task types (Section 4.5);
- the **EverOS and Zep runs** (2026-09-10), all 2,482 queries, on a later host with a working Docker daemon;
- the **protocol v2 runs** (2026-11-29 to 2026-12-01), Mem0 and nox-mem, all 2,482 queries; the Mem0 arms and the released package searched on one research host, and N-core searched a copy of its earlier store on a personal laptop (Section 4.5.2); followed by a latency run with every arm on the research host on 2026-12-02 (Section 5.4).

### 4.4 Native embedders: a split result

In the canonical run, two of the five competitors produced quality numbers (Table 3). The three others were documented non-runs of that environment. Zep needs a Docker daemon, which could not start on the unprivileged pod (the kernel denied the network and namespace operations Docker requires); it ran later on a different host (Section 4.6). Letta installed and ran, but it routes retrieval through a full agent turn, the only search path of Letta 0.6.6, at about 16 minutes per query (an indicative figure: no archived artifact holds the timing), so 100 queries per dataset would have taken days. EverOS then ran only as an HTTP service requiring two third-party credentials the run did not have; a later release removed that requirement (Section 4.6).

**Table 3.** Canonical run, native embedders, 100 queries per dataset, k = 10.

| Dataset | System | nDCG@10 | R@10 | MRR |
|---|---|---:|---:|---:|
| LongMemEval | **nox-mem** | **0.5234** | 0.6535 | **0.5494** |
| | Mem0 | 0.4764 | 0.6372 | 0.5107 |
| | agentmemory | 0.2803 | n/c | n/c |
| LoCoMo | **Mem0** | **0.4686** | 0.6171 | 0.4656 |
| | nox-mem | 0.4263 | 0.5504 | 0.4464 |
| | agentmemory | 0.1587 | n/c | n/c |

n/c: not captured in this run.

Each of the two leading systems wins one dataset: nox-mem LongMemEval (+0.047 nDCG@10) and Mem0 LoCoMo (+0.042). agentmemory is a distant third on both. Because nox-mem and agentmemory were queried from a union store holding both datasets, an early reading was inflated by cross-dataset distractors (14.6% of nox-mem's raw top-10 were off-dataset chunks). According to the run's report, the canonical numbers therefore re-query at k = 30 and keep the top 10 within the active dataset, which raised nox-mem's LoCoMo score from 0.4173 to 0.4263; Mem0 still wins LoCoMo. No code or per-query output for this step was retained, so these three figures rest on the report alone.

Three differences in composition are declared rather than corrected. The embedders differ (Gemini 3072-d, OpenAI 1536-d), which is the point of the native-default stance. Mem0 used single-namespace stores while the other two used the filtered union store. And Mem0's LoCoMo store lost about 5% of its vectors at ingest, to a thread leak in its default telemetry (Section 4.8). The per-query outputs of this run were not retained, so its figures are carried from the run's report; Section 4.3 describes what is known about its sample.

### 4.5 Matched embedder, then Mem0 on its own store

#### 4.5.1 The embedding-matched run

This run is reported as a record of how the comparison failed, not as a result: Section 4.5.2 shows that the lead below does not survive Mem0 on its own store.

The most obvious confound in Table 3 is the embedder. In the embedding-matched run Mem0 was re-pointed to `gemini-embedding-001` at 3072 dimensions, the model nox-mem uses, and both systems answered all 2,482 queries over the full corpus (Table 4).

**Table 4.** Embedding-matched run (both systems on `gemini-embedding-001`, 3072-d). nDCG@10, mean ± 1.96 standard errors.

| System | LongMemEval (n = 500) | LoCoMo (n = 1,982) | Overall (n = 2,482) |
|---|---:|---:|---:|
| nox-mem | 0.5255 ± 0.033 | 0.4952 ± 0.017 | 0.5013 ± 0.015 |
| Mem0 | 0.4030 ± 0.035 | 0.4407 ± 0.017 | 0.4331 ± 0.016 |

nox-mem leads on both datasets (LongMemEval +0.123, LoCoMo +0.054) and in all five represented categories (Section 4.7), and the intervals are disjoint on both datasets and overall. These intervals treat queries as independent draws, so they rule out query-sampling noise on this fixed query set; LoCoMo's queries come from ten conversations, and intervals that account for that clustering were not computed, so the result does not generalize to other conversations by this argument (Section 4.5.2 computes clustered intervals). The LoCoMo ordering of Table 3 reverses.

The reversal does not attribute Mem0's canonical win to its embedder, nor the matched-run lead to nox-mem's architecture. Five other things changed with the embedder, and we declare them as (a)–(e):

(a) **Mem0 version.** The adapter's declared pin was 0.1.114, but the run executed under mem0ai 2.0.10. Two strings exclusive to the 2.x line establish this: a warning in the run log, and a metadata column present in all 6,830 rows of the vector store. Under 2.0.10 the 0.1.x call signature raises an error on entry, and all 2,482 queries returned without error, so the run used the 2.x signature. The adapter version with that signature was committed about two hours after the run ended; the code that produced the run is known only through that later commit.

(b) **Vector backend and ranking.** The canonical Mem0 used faiss, a swap made on the pod to stop a thread leak; the matched run used Chroma, the adapter's base configuration, in a fresh collection because the existing one held 1536-d vectors. Neither is Mem0's default store (Qdrant). In Mem0 2.0.10, Chroma has no keyword search, so Mem0's BM25 scoring was off, and spaCy was not installed, so its entity boost was off too: Mem0 ranked by dense similarity alone. In both runs Mem0 stored raw passages, without its LLM fact extraction, and its telemetry was off.

(c) **Sample.** 100 queries per dataset against all 2,482: a larger and differently distributed set, not a re-score of the same queries. Resampling the matched run (Section 4.3) makes sample size alone an unlikely cause of the reversal, but it cannot rule out the particular composition of the lost canonical sample.

(d) **Corpus retention.** nox-mem's loader inserts with `INSERT OR IGNORE` and kept the first document of each of the eight colliding pairs (6,822 rows). Mem0's collection held 6,826 rows at query time, keeping both documents of each pair, less four chunks lost to transient errors and back-filled after the run. Ten of the 2,482 queries (0.40%) have a gold identifier in a colliding pair. An earlier scorer counted a repeated identifier at every occurrence, which overstated Mem0 by at most 0.004 on nine printed values; the values here use the corrected scorer, and no order or sign changed. EverOS, given the same corpus in its own run, also ended with 6,822 documents, though it did not handle the eight pairs uniformly (S1, Section 6.3.2).

(e) **Store composition.** The canonical run filtered each query to its own dataset. In the matched run both systems answered every query from the single 6,830-document store with no dataset filter, and 20.5% of nox-mem's and 9.0% of Mem0's top-10 results were documents of the other dataset.

One more asymmetry favored nox-mem by design: it sends Gemini's retrieval task types, and Mem0's embedder call does not. We removed it from both arms, re-running nox-mem with a generic embedding (no task type, as Mem0 calls the model). nox-mem's overall nDCG@10 fell from 0.5013 to 0.4979 (−0.34 pp) and still led Mem0 overall, on both datasets (LoCoMo 0.4920 vs 0.4407; LongMemEval 0.5215 vs 0.4030) and in all five categories. The 0.34 pp does not bound the task-type contribution, because the re-ingested generic corpus reached 99.03% gold coverage (23 of 2,370 distinct gold chunks absent) and the run logged 33 dense-search errors, on each of which the adapter fused the lexical list alone.

The matched run is therefore best read as: same embedding model and dimensionality; Mem0 at version 2.0.10, storing raw passages and ranking by dense similarity alone on Chroma; nox-mem as the harness's retrieval core; and on that footing nox-mem led. It is not a comparison of either system at its documented default, and Section 4.5.2 finds item (b) consistent with being the main contributor to the lead, without establishing it.

#### 4.5.2 Protocol v2: Mem0 with its own store, its extraction and its default

The audit for this revision found the departures (a) to (e), and one more on the nox-mem side: the scored nox-mem was the harness core, not the released package (Section 4.2). We therefore repeated the comparison of the two systems under a second protocol, approved and frozen in the public repository on 2026-11-29 before its first scored call (not registered with an external registry), with its code, gates and analysis committed with it. Changes made before the first scored call are dated in the protocol; an exploratory analysis of the package (its Section 11) and three groups of additions made after the results (its Section 12) are marked there and here as such. Corpus, queries, gold labels and k are those of Section 4.3, and both systems use `gemini-embedding-001` at 3072 dimensions except where stated. Mem0 is version 2.0.10 on Qdrant, its default store, in local mode. The arms are:

- **M0**: Mem0 storing raw passages, with its hybrid search (BM25 on, the default with Qdrant);
- **M0-off**: the same store with BM25 disabled at search, Mem0's own fallback when keyword search is unavailable;
- **M1**: Mem0 extracting facts with its default LLM (`gpt-5-mini`) at every write, hybrid search; other departures from its default are the Gemini embedder, a similarity threshold of 0.0 instead of 0.1, no `[nlp]` extra and top-k 10 instead of 20;
- **M-default**: Mem0 at its documented default (extraction, OpenAI `text-embedding-3-small`, threshold 0.1, the `[nlp]` extra, top-k 20 cut to 10 at scoring), with two repairs without which it does not run as documented. Mem0's BM25 on Qdrant needs the `fastembed` package, which neither the plain install nor the `[nlp]` extra brings, so it was installed in every Mem0 arm. And the literal default stores nothing: Mem0 2.0.10 sends a sampling temperature that `gpt-5-mini` rejects, receives an HTTP 400 error and returns an empty extraction without raising (three of three smoke documents, zero records); the documented option that declares the model a reasoning model was set in M1, M1s and M-default. Its embedder is not matched;
- **N-core**: the harness core of Table 4, searching a copy of its store on the personal laptop of the first stage;
- **N-prod**: nox-mem 3.11.2 as installed from npm, ingesting through its own write path into an isolated database (10,536 chunks, long sessions split) and searching with its shipped defaults (query expansion, boosts, diversity filter); its knowledge-graph path is off, as in N-core.

All union arms search one namespace holding the whole corpus, as the June embedding-matched run did; for M1 this also makes the write context of each document span the previous documents of the corpus. A scoped sensitivity, pre-specified for LoCoMo, restricts every system to the query's conversation (M1 is re-ingested with one Mem0 user per conversation as M1s; the nox-mem arms are marked -s). Intervals are cluster-bootstrap 95% intervals (LoCoMo resampled by conversation, LongMemEval by question; 10,000 resamples, seed 42), and an interval that includes zero is reported as no difference shown, which is not a demonstration of equivalence. Every arm completed every query of its population with no reported error (Table 5).

**Table 5.** Protocol v2 runs (2026-11-29 to 2026-12-01), nDCG@10. Document view: the pre-specified sensitivity that fetches 50 results, collapses them by document and refills the top 10. Distinct ids: mean number of distinct document identifiers in the native top 10. Bold: highest value in the Overall, LoCoMo and LongMemEval columns; whether a difference is shown is in Table 6. N-prod's overall value equals Zep's first-stage overall in Table 7 by coincidence; their per-dataset values differ.

| Arm | Overall (n = 2,482) | LoCoMo (n = 1,982) | LongMemEval (n = 500) | Document view | Distinct ids | Ingest provider spend |
|---|---:|---:|---:|---:|---:|---:|
| M0, raw passages | **0.5062** | 0.4924 | 0.5610 | 0.5112 | 9.98 | US$0.53 |
| M0-off, BM25 off | 0.4502 | 0.4460 | 0.4670 | 0.4504 | 9.99 | (M0's store) |
| M1, LLM extraction | 0.4758 | 0.4185 | **0.7030** | 0.4835 | 8.81 | US$31.48 |
| M-default, documented default with two repairs | 0.4360 | 0.3796 | 0.6599 | 0.4213 | 8.83 | US$32.43 |
| N-core, harness core | 0.5013 | **0.4952** | 0.5255 | not computed | 10.00 | |
| N-prod, nox-mem 3.11.2 | 0.4546 | 0.4499 | 0.4734 | 0.4586 | 9.70 | US$0.53 |

Scoped to the query's conversation (LoCoMo only): M1s 0.4285, N-core-s 0.5022, N-prod-s 0.4581. Ingest provider spend is the run's ledger: tokens reported by the provider for LLM calls, and characters / 4 at the list price for embeddings (M1s US$21.32). nox-mem was not in the ledger; its figure applies the same rule to the 14,135,911 characters N-prod embedded, against 14,139,763 for M0 (post-hoc, protocol Section 12.3).

**Table 6.** Contrasts, nDCG@10, with cluster-bootstrap 95% intervals. "n.d.": interval includes zero (no difference shown). The last two rows are exploratory (protocol Section 12.3). Contrasts are computed from unrounded per-query values, so they can differ in the last digit from differences of the rounded means in Table 5.

| Contrast | Overall | LoCoMo | LongMemEval |
|---|---|---|---|
| M0 − M0-off (Mem0's BM25 leg) | +0.056 [0.041, 0.070] | +0.047 [0.028, 0.064] | +0.094 [0.078, 0.111] |
| M1 − M0 (turning extraction on) | −0.031 [−0.049, −0.011] | −0.074 [−0.093, −0.055] | +0.142 [0.114, 0.171] |
| M1 − N-core | −0.026 [−0.051, −0.002] | −0.077 [−0.106, −0.052] | +0.178 [0.149, 0.206] |
| M1 − N-prod | +0.021 [−0.009, 0.052], n.d. | −0.031 [−0.067, 0.003], n.d. | +0.230 [0.199, 0.259] |
| M-default − N-prod | −0.019 [−0.049, 0.015], n.d. | −0.070 [−0.107, −0.031] | +0.187 [0.157, 0.216] |
| N-prod − N-core | −0.047 [−0.060, −0.030] | −0.045 [−0.060, −0.025] | −0.052 [−0.077, −0.028] |
| M1s − N-core-s, scoped | | −0.074 [−0.107, −0.041] | |
| M1s − N-prod-s, scoped | | −0.030 [−0.066, 0.012], n.d. | |
| N-prod-s − N-core-s, scoped | | −0.044 [−0.062, −0.025] | |
| M0 − N-prod, exploratory | +0.0516 [0.0326, 0.0685] | +0.0426 [0.0193, 0.0626] | +0.0875 [0.0660, 0.1095] |
| M0 − N-core, exploratory | +0.0050 [−0.0054, 0.0145], n.d. | −0.0027 [−0.0145, 0.0077], n.d. | +0.0354 [0.0143, 0.0562] |

Leave-one-conversation-out keeps the sign of every LoCoMo contrast.

**What the contrasts show.** Against Mem0 with extraction, neither pre-specified overall contrast with the released package shows a difference: +0.021 against M1 and −0.019 against M-default, with intervals that allow differences up to about 0.05 in either direction. The overall figure hides opposite dataset results, examined below. The harness core is ahead of M1 overall by 0.026, with an interval that nearly reaches zero. Without extraction, Mem0 on its own store outperforms the released package by 0.0516 overall and on both datasets, and shows no overall difference from the harness core (exploratory).

**Mem0's BM25 leg.** Switching Mem0's keyword search off on the same store costs 0.056 overall (M0 − M0-off), most of the 0.068 between the two systems in Table 4, and M0-off (0.4502) sits closer to the June Mem0 on Chroma, which had no keyword search (0.4331). This is consistent with the missing leg as the main contributor to the lead reported in Section 4.5.1. It does not establish it: the June run also differed in store and code, and protocol v2 does not treat it as a control. A comparison of hybrid memory systems can turn on whether one component is present, and a report should state, for every system, which retrieval legs ran.

**The order differs between the two datasets.** Turning extraction on lowers Mem0 by 0.074 on LoCoMo and raises it by 0.142 on LongMemEval (M1 − M0), and the extracting arms trail the nox-mem arms on LoCoMo and lead them on LongMemEval (M1 − N-core: −0.077 and +0.178; M-default − N-prod: −0.070 and +0.187; M1 − N-prod: −0.031, no difference shown, and +0.230). One candidate explanation is the granularity of the gold label: a LoCoMo label names one dialogue turn, a LongMemEval label a whole session. Extraction turns a session into many short facts (10.76 records per document of 3,000 characters or more), each credited to the session, so a query that matches any of them retrieves the gold session, and the top 10 holds fewer distinct documents (8.81). A LoCoMo turn yields 1.45 facts on average under 200 characters and 1.88 between 200 and 500, 1,137 turns yield none, on average 3.1% of a LoCoMo query's gold turns hold no fact, and 46 queries have none of their gold covered. The datasets differ in more than granularity (questions, document length, evidence structure), so this design cannot isolate its effect; testing it needs the same queries scored against turn-level and session-level labels.

**Extraction misattributes sources.** A fact-level memory can return the right fact credited to the wrong source, and a document-level metric can score that as a miss. We audited 60 M1 records drawn by a rule frozen before the run (seed 42; 40 LoCoMo, 10 of them at conversation or dataset boundaries; 20 LongMemEval) against the text of the document each record is credited to. The credited document states the record's central fact in 24 of 40 LoCoMo records (0.60, Wilson 95% interval [0.45, 0.74]) and 20 of 20 LongMemEval records. A mechanism consistent with this is in Mem0's source: in version 2.0.10 the extraction prompt receives, beside the new document, the last 10 messages of the user's scope and the 10 nearest stored memories, and a fact drawn from that context is written with the metadata of the document being added. With one namespace for the corpus, four of the 16 unsupported facts come from another LoCoMo conversation. Every sampled record is a single ADD event; the store holds no update. Both readings were made by LLMs. The first (Claude, working under the author's direction) was not blind to the arm or the hypothesis; a second, post-hoc reading by OpenAI's Decisions API (`gpt-6-luna`), shown only each record and the full credited text in a seeded order, marked the same 44 of 60 records at its pre-stated cut (Cohen's kappa 1.00; 0.958 at the stricter cut p > 0.7). This shows misattribution in this configuration, with a write context that spans the corpus, not a general rate for LLM extraction, and the audit does not measure how often a misattributed record reaches a scored ranking.

**What extraction costs.** Indexing the corpus without extraction cost US$0.53 in embeddings, for M0 and, by the same rule, for N-prod; with extraction it cost US$31.48 (M1, matched embedder) and US$32.43 (M-default, which also changes the embedder): 59.4 and 61.2 times as much. Under the matched embedder the extraction lowered overall retrieval (M1 − M0 = −0.031). On one host, with every arm run alone and the arm order rotated, M1 took 1.78 times and M-default 4.23 times as long per query as nox-mem 3.11.2, and M0 1.10 times (Section 5.4). These are provider spend and end-to-end search time; local compute, storage and indexing time were not compared.

**The released package against its own core.** N-prod scores 0.047 below N-core overall, 0.045 on LoCoMo and 0.052 on LongMemEval. Exploratory runs on copies of the N-prod store, reported as diagnosis and not as an estimate because they were chosen by looking at these queries, locate the loss in two package behaviours. The package passed the question to FTS5 as an implicit conjunction, every word required, so its lexical leg rarely returned the chunks the dense leg returned (in a re-run of N-prod, the top result of 2,423 of 2,482 queries came from one list alone, against 172 in N-core); and query expansion added up to two lexical batches, each fused with the weight of the single dense batch. LLM query expansion is reported to help lexical retrieval in web search (Wu & Wang, 2026), and indiscriminate expansion can also add terms that move the query away from the user's intent (Venktesh et al., 2026). Here expansion was nearly inert while the conjunction held; the OR query alone did not recover the score (0.4404), and with the OR query, turning expansion off gained +0.0766 nDCG@10 on LoCoMo. Together, the OR query and expansion off recovered the core's score (0.5020). A later release (3.11.3) makes both changes; it was not scored on this benchmark.

**Run-clock dating.** LoCoMo turns carry no session date, so Mem0's extractor dates facts with the clock of the run (for example "November 28, 2026" for a 2023 conversation). On temporal questions M1 scores 0.5589 against 0.5453 for M0 (exploratory, protocol Section 12.3); these scores do not isolate an effect of run-clock dating, and its effect on answers was not measured.

### 4.6 EverOS and Zep: the lead goes to a re-ranked pipeline

By September, both remaining Docker- and credential-bound gaps had closed. `pip install everos` resolved to a local library (v1.3.1) that no longer needed an OpenRouter credential; it still needed a Gemini key, for its LLM extraction and its embeddings, and a DeepInfra key for a hosted re-ranker. Zep's open-source stack ran on a host with a real Docker daemon and an OpenAI key for its embeddings. Both answered all 2,482 queries with zero errors, scored by the same aggregator (Table 7). The two search runs overlapped on that host: the EverOS run (21:34 to 22:49 UTC) fell inside the Zep run (20:31 to 00:44 UTC). Zep's median latency stayed within about 3% across that window; the effect on EverOS's latency was not measured.

**Table 7.** First-stage runs with full-set numbers, 2,482 queries; protocol v2 is in Tables 5 and 6. Latency is the p50 of this harness; the nox-mem and Mem0 latencies come from the matched run and are not normalized for transport, and EverOS's includes two remote calls per query (Gemini embedding, hosted re-ranking). nox-mem is the harness's retrieval core (Section 4.2).

| System | Overall nDCG@10 | LoCoMo | LongMemEval | R@10 | MRR | p50 latency |
|---|---:|---:|---:|---:|---:|---:|
| EverOS 1.3.1 (2026-09-10) | **0.6455** | **0.6585** | **0.5942** | 0.7629 | 0.6403 | 1,592 ms |
| nox-mem (2026-06-29) | 0.5013 | 0.4952 | 0.5255 | 0.6656 | 0.4749 | 515.6 ms |
| Zep 0.27.2 (2026-09-10) | 0.4546 | 0.4793 | 0.3567 | 0.6108 | 0.4279 | 6,002 ms |
| Mem0 (2026-06-29) | 0.4331 | 0.4407 | 0.4030 | 0.5842 | 0.4092 | 349.8 ms |

EverOS outperforms nox-mem on both datasets (+0.163 LoCoMo, +0.069 LongMemEval, +0.144 overall). Zep ranks third overall, ahead of Mem0, with the widest spread between datasets (its LongMemEval score is 0.123 below its LoCoMo score).

**The pipeline confound.** The systems differ in shape, and the difference is a cross-encoder re-ranking stage (Nogueira & Cho, 2019). The EverOS surface we scored needs one: its knowledge search raises an error before any search path when no re-ranker is configured, so a re-ranker is part of any working configuration of that surface, not a generous setting we chose. The one we configured was `Qwen3-Reranker-4B` (Y. Zhang et al., 2025), EverOS's default, and we did not test whether a smaller one would do. LLM-based re-rankers are also sensitive to the quality of the first-stage candidates and add computing cost (Xiong et al., 2025), so a re-ranked pipeline and a single-stage system differ in cost as well as in quality. EverOS's episodic-memory search runs keyword search without an embedder, a re-ranker or an LLM; we did not score it. EverOS is also the only first-stage system that builds memory with an LLM at ingest: one extraction per document (`gemini-2.5-flash-lite`) into topics, which the knowledge surface ranks and the adapter maps back to documents. nox-mem has no cross-encoder and no knowledge-graph term in this run: its harness core fuses the lexical and dense lists by RRF alone (Section 4.2). Zep embeds the query and does not re-rank. Retrieval systems in practice are often cascades in which each stage re-ranks a limited number of documents, trading ranking quality against computing cost (Oosterhuis et al., 2025). The magnitude of the re-ranking effect is not measured here. Our only measurement of a cross-encoder inside nox-mem (Section 5.2) used a 22 M-parameter MiniLM model, about 180 times smaller, on a different benchmark and code path, and it does not transfer. Nothing in this paper licenses attributing the 0.144 gap to the re-ranker, in whole or in part. Adding the stage to nox-mem would measure what it adds to nox-mem's candidates; what it adds to EverOS would need EverOS's own candidate lists scored before and after re-ranking.

The harness asked EverOS for 50 topics per query: ten results times an over-fetch of five, equal to EverOS's `rerank_n` of 50 (it also exposes a parameter named `top_k_cap` of 100). Every query returned 50 topics, which the adapter collapsed by document identifier to the ten documents scored. A re-ranker can only reorder what the first stage returns, and its result depends on that stage (Rathee et al., 2025), so the cap of 50 bounds what the EverOS pipeline can show. The adapter code that did this was first committed 26 minutes after the run ended, so the executed code is known only through that later commit.

**Zep's latency is a property of the surface we measured.** Under a one-conversation-per-session mapping, a query fans out to 510 sessions and the client merges the results; we ran the fan-out in parallel with 96 workers, the fastest of the four settings tried (16, 48, 96 and 192; at 192 the server degraded and dropped sessions; settings between 96 and 192 were not tried). Zep also exposes a corpus-wide document search, which we did not populate or measure. A single-session deployment would not pay this cost. We disabled Zep's summarizer, entity and intent extractors, which require LLM completions, and replaced its default local 384-d embedder with OpenAI's `text-embedding-3-small`; both are departures from its default (Table 1). Of 1,265,820 session sweeps, 47 failed (0.0037%), at most two per query and none near the harness's 1% per-query abort threshold; each failure dropped one session from that query's candidates.

**Vendor numbers.** EverMind-AI reports EverMemOS at 93.05% on LoCoMo and 83.00% on LongMemEval (C. Hu et al., 2026a). Those are LLM-judged answer accuracies; ours is retrieval nDCG@10 over a fixed corpus, so 0.6455 neither confirms nor contradicts them. The vendor also authored EverMemBench, on which we report nox-mem in Section 5.2; a reader should hold those numbers of ours to the same standard. As far as we can establish, Table 7 is an independent third-party run of EverOS, and it places EverOS first.

Over the full set, nox-mem's retrieval core ranks second of four on nDCG@10, R@10 and MRR against the systems as they ran in their first-stage runs. Under protocol v2, Mem0 storing raw passages on its own store with BM25 scores 0.5062 against the core's 0.5013, with no difference shown, and above the released package (Section 4.5.2); no run compares these configurations with EverOS directly. On LongMemEval, both extracting Mem0 arms of protocol v2 (M1 0.7030, M-default 0.6599) score above EverOS's first-stage 0.5942; the runs are separate and no interval compares them.

### 4.7 Query categories

The runs carry per-category gold labels (the datasets' native question types mapped to six buckets). Table 8 breaks down the four systems with full-set numbers: nox-mem and Mem0 from the embedding-matched run, EverOS and Zep from their 2026-09-10 runs, each on its own embedder (Sections 4.2 and 4.6), so only the first two columns are an embedding-matched comparison. The Mem0 column is the first-stage run, which had no BM25 leg (Section 4.5.1); the protocol v2 arms are broken down by category post-hoc (protocol Section 12.3) and summarized in the last paragraph of this section, so the nox-mem margins in Table 8 describe the first-stage run and not the result of Section 4.5.2. agentmemory has no breakdown: its server-side embedder could not be re-pointed.

**Table 8.** nDCG@10 by query category. nox-mem and Mem0: embedding-matched run (2026-06-29). EverOS and Zep: 2026-09-10 runs, own embedders. All cells are recomputed from the run outputs with the corrected LoCoMo mapping (`paper/measurement/recompute-sep-categories.py`, which also reproduces Table 7's overall values).

| Category | n | nox-mem | Mem0 | Δ (nox-mem − Mem0) | EverOS | Zep |
|---|---:|---:|---:|---:|---:|---:|
| single-hop | 997 | 0.5922 | 0.5607 | +0.031 | **0.7397** | 0.5594 |
| multi-hop | 415 | 0.3641 | 0.3218 | +0.042 | **0.5190** | 0.3329 |
| temporal | 454 | 0.5502 | 0.4565 | +0.094 | **0.6837** | 0.4857 |
| adversarial | 524 | 0.4370 | 0.2930 | +0.144 | **0.5746** | 0.3595 |
| open-domain | 92 | 0.2592 | 0.2351 | +0.024 | **0.4116** | 0.2578 |
| numeric | 0 | no query maps to this category | | | | |

The largest margins are on adversarial (+0.144) and temporal (+0.094) queries, where one would expect a lexical channel to help a dense-only retriever; no per-channel ablation here measures that. The adversarial bucket combines LoCoMo's 446 adversarial queries with 78 LongMemEval knowledge-update queries, a mapping the labeling audit flags as ambiguous, so the cell should be read as "adversarial plus knowledge-update". With a generic embedding, nox-mem still leads in all five categories, the last by a near-tie (open-domain 0.2365 vs 0.2351). EverOS leads in all five categories, by 0.134 to 0.155 over nox-mem, a margin that is roughly uniform across categories rather than concentrated where a lexical channel would matter. Zep is below nox-mem in all five, by less than 0.002 on open-domain (92 queries) and by 0.03 to 0.08 elsewhere. A published earlier version of this table permuted four LoCoMo categories, and the per-category table printed beside the September outputs still uses the old mapping; Table 8 is recomputed from the run outputs with the corrected one.

For the released package, the protocol v2 arms point the other way. In their post-hoc breakdown by the same buckets (protocol Section 12.3; no intervals computed), the released package scores below Mem0 without extraction on multi-hop (0.3327 vs 0.3946), temporal (0.4443 vs 0.5453) and adversarial (0.3083 vs 0.4333) queries, and within 0.01 of it on single-hop (0.6054 vs 0.5964) and open-domain (0.2547 vs 0.2560); Mem0 with extraction is also above the package on those three categories (0.3987, 0.5589 and 0.3687).

### 4.8 What each system needed to run

Retrieval quality is one axis; operation is another. Table 9 lists the services and mandatory third-party keys of each system, from its shipped compose files and documentation at the version given. The nox-mem row describes the npm product, which is the code path scored as N-prod in Tables 5 and 6 and not the harness core scored in Tables 3, 4, 7 and 8 (Section 4.2).

**Table 9.** Services and mandatory third-party keys, from each system's shipped configuration.

| System | Services | Mandatory third-party keys |
|---|---|---|
| nox-mem (npm product) | none beyond one SQLite file; one Node process serves queries, with a watcher service and scheduled jobs beside it | 0 for lexical search; 1 (embeddings) for dense search; an LLM key for the knowledge graph and the nightly extraction |
| Mem0 (library default) | none (in-process Qdrant, local SQLite history); the self-hosted server adds Postgres and Neo4j (0.1.114) or Postgres and a dashboard (2.0.10) | 1 (OpenAI, for LLM extraction and embeddings) |
| Letta 0.6.6 | 3 (Postgres, server, nginx) | 1 LLM provider key, OpenAI among several |
| Zep 0.27.2 (open source) | 3 (Postgres, an NLP server, Zep); our harness dropped the NLP server | 1 OpenAI key variable, which must be non-empty to start; a valid paid key only for OpenAI embeddings and the extractors |
| EverOS 1.3.1 (library, as run) | none (in-process library) | 2 (Gemini, for extraction and embeddings; DeepInfra, for the hosted re-ranker) |
| LightRAG 1.4.10 | none (local files, in-process library) | an LLM and an embedding provider; one Gemini key covered both in our harness |

The runs also recorded what each system needed to produce a number. The harness's nox-mem core ingested the corpus into one file in one process without incident. Mem0 repeatedly exhausted the pod's process limit, because its default telemetry leaked a thread per operation; ingest and search had to be split into separate processes, telemetry disabled and the vector backend swapped before it stabilized. agentmemory silently persisted state across sessions, contaminating a LoCoMo run with LongMemEval vectors until the store was reset. Letta ran at about 16 minutes per query. Zep did not run on the pod because Docker could not run there; separately, it refuses to start without a non-empty OpenAI key variable, though any string will do. These observations come from the author's working notes of 2026-06-14 and 15, not from archived run logs; they describe one environment and say nothing about retrieval quality.

## 5. Ablation, further benchmarks and operation

### 5.1 Where the ranking gain comes from

An ablation series toggled each ranking component through environment flags and scored nDCG@10 on a set of 100 queries. The set is synthetic: a script (seed 42) generated it together with 500 chunks, and chose the gold chunks so that a hybrid pipeline with the section boost would rank them higher (79% of the gold chunks are compiled entity sections). The set therefore rewards the boost stack by construction. The run records also disagree on whether the series searched a copy of the production store or the 500-chunk store, and no versioned result file holds the series' figures; a later internal check on the 500-chunk store measured the full stack at 0.5845. The series is single-run, with no confidence intervals. We therefore use it only as a test of mechanism, to see which component moves the score on a set built to reward them, and not as an estimate of how much the ranking gains on real queries.

Within the series, most of the difference between the configuration before it (multiplicative salience with the tier boost on) and the final stack came from leaving that configuration, not from the boosts: hybrid retrieval with no boosts recovered most of it, and the boost stack added +21.7% on top.

Section-aware ranking carries that boost-stack gain, not the larger rise from the earlier configuration. One component of the stack did nothing in this series: the source-type boost was inert because of a key mismatch, so "full stack" below means the stack with that boost inoperative. With only the section boost enabled, nDCG@10 is 0.6228, 99.86% of the full stack. Removing only the section boost drops the full stack to 0.5646 (−9.5%). Salience in active mode against shadow mode adds +1.3% (0.6237 vs 0.6155, +0.0082 nDCG@10, n = 100, no significance test). In the production store at the time, pain and recency were nearly constant (90.67% of 68,995 chunks at the default pain; 99.76% aged 7–30 days after a restore), which is why the multiplicative score reduced to a scaled importance and was replaced by the additive form.

**Pain in isolation.** A dedicated ablation of the severity term measured Δ = +0.0065 nDCG@10, 95% CI [−0.0143, +0.0338], n = 31: no effect shown. Most production chunks carry the default severity (89% in the snapshot used), but low variance is not shown to be the cause: a follow-up that replaced the real distribution with wider artificial spreads (n = 60, lexical layer only) did not improve on it, and only 8.3% of its queries had a gold chunk in the BM25 candidate pool at all. A conclusive test needs queries whose gold chunks the first stage reaches. The system was first framed around this signal; on present evidence it is one weight among four with no measured effect.

### 5.2 EverMemBench

EverMemBench (C. Hu et al., 2026b) scores answers in nine sub-dimensions over multi-party conversations of about 1M tokens per project. In the five released batches, 1,937 of the 3,121 questions (62.1%) are multiple choice, scored by exact letter match; the 1,184 open-ended questions are scored by an LLM judge, in our runs Gemini-2.5-flash. The judge behind the published MemOS figures is not stated, so our comparison with them assumes a comparable judge. We ran nox-mem on its five released batches (3,121 queries) with top-k = 20 and no re-ranker, and compare against the MemOS row of the benchmark paper's Table 4, which we did not re-run. Two cautions apply to every number here. The five batches hold 2,733 questions in the nine categories of the benchmark's Table 4 against the paper's 2,400 after filtering; and that table averages its nine sub-dimensions unweighted, while our "Overall" weights by query count and includes a category Table 4 does not report, so we give both aggregations. The per-question files of our two headline runs (51.68% and 63.28% below) were not retained; those two figures can be recomputed only from the per-batch aggregate tables.

On GPT-4.1-mini, nox-mem reaches 51.68% Overall (95% CI [49.87, 53.48] over the five batches) against 42.55% for MemOS (+9.13 pp; +9.10 pp in the benchmark's aggregation). On Gemini-3-flash it reaches 63.28% against 59.27% (+4.01 pp; +4.50 pp in the benchmark's aggregation, where nox-mem scores 63.77%), and the Memory Awareness composite (the mean of constancy, proactivity and update) is 88.42% against 86.70%, with the memory-update dimension below MemOS (86.06% vs 90.67%). On that backbone the full-context baseline reaches 72.61%, above both memory systems, so this is not a state-of-the-art result.

On the multi-hop track nox-mem is behind: 3.21% on GPT-4.1-mini against 18.88% for MemOS, and 6.02% on Gemini-3-flash against 10.84%. We do not have an established explanation. The track chains evidence across speakers and days over very long histories and scores a partly resolved chain as wrong; the benchmark's own oracle runs (GPT-4.1-mini from 2.41% with full context to 97.99% given the ground-truth evidence) point at evidence retrieval and attribution, which is the memory system's job. Multi-hop questions over personal information are hard for memory methods in general: Z. Zhang et al. (2026) report that such tasks pose significant challenges for current memory approaches, and that methods with only partial retrieval lose a global view of the evidence. On classical multi-hop QA, where each question brings its own candidate paragraphs, the same pipeline reaches answer F1 58.62% on MuSiQue-Ans dev (Trivedi et al., 2022) and 73.37% on HotPotQA distractor dev (Yang et al., 2018), above the conventional reference readers and 10.58 and 11.67 points below Beam Retrieval (J. Zhang et al., 2024), whose figures are on the test splits, so both gaps compare our development-split scores with test-split scores. These results suggest that the reader can compose an answer when the evidence is in its candidates; they do not rule out a contribution of composition errors to the EverMemBench result. Retrieval-stage add-ons (knowledge-graph expansion, multi-query fan-out, section bypass) raised multi-hop accuracy on GPT-4.1-mini to at most 8.02%, and every combination was sub-additive. The section bypass exempts chunks from a cross-encoder, so the bypass and the combinations that include it ran with the cross-encoder of the next paragraph on; the bypass alone gained +4.02 pp on multi-hop but cost −1.24 pp Overall and −6.55 pp on Memory Awareness; a ReAct loop (Yao et al., 2023) on Gemini-3-flash raised it from 6.02% to 8.03%, not significantly. These runs are reported in full in the supplementary material (S1, Sections 5.1.8–5.1.9, 5.2, 5.4 and 5.5).

**A cross-encoder inside nox-mem.** A 22 M-parameter MiniLM cross-encoder (Wang et al., 2020; Reimers & Gurevych, 2019) re-ranking the top-20 pool, with Gemini-2.5-flash as backbone, cost −0.96 pp Overall on EverMemBench (not significant), gained +1.61 pp on multi-hop (the 95% interval of the re-ranked multi-hop level, [3.97, 9.69], contains the level without it; no interval on the difference was computed), and lost −2.80 to −4.00 pp on Memory Awareness (one of the three drops borderline, two not significant). Median search latency rose from about 1.1 s to 4.8 s on one batch. It is off by default.

**Why five batches.** In the three cases we tabulated, an effect measured on one batch overstated the five-batch result: a multi-hop gain of +8.00 pp on one batch was +1.61 pp over five (5×), and the GPT-4.1-mini margin over MemOS was +11.60 pp on one batch and +9.13 pp over five (1.27×). The single-batch gate also missed the Memory Awareness regression of the cross-encoder entirely, because its baseline carried no Memory Awareness scores. Every EverMemBench accuracy above is a five-batch mean, except the one-batch figures this paragraph contrasts with it; the cross-encoder latency is from one batch.

### 5.3 LongMemEval task accuracy

With oracle session retrieval, GPT-4.1-mini as generator and Gemini-2.5-flash as judge, on a stratified sample of 300 LongMemEval questions, retrieval is at its ceiling (nDCG@10 = 1.0000 on the 297 scored) and task accuracy is 68.16% (Wilson 95% CI [0.6143, 0.7421]) on the 201 questions judged; 96 judge errors and 3 generator failures were excluded, and the run is a single batch. By category, single-session questions score highest (87.10% for assistant turns) and temporal reasoning (54.76%) and preference questions (31.25%, n = 16) lowest. Because retrieval is at ceiling, these differences arise in generation, judging or question difficulty and cannot be attributed to the retrieval design. No competitor was run under this protocol, so the result is descriptive.

### 5.4 Operational profile

The measurements below were taken on the production host of 2026-05-29, a 4-vCPU, 16 GB virtual server serving six agents, with the main store at 69,135 chunks (Table 10).

**Table 10.** Retrieval latency in production.

| Path | p50 | p95 | p99 | n |
|---|---:|---:|---:|---:|
| Knowledge-graph path (SQL and regex, no model call) | 2.5 ms | 6.1 ms | 7.9 ms | 120 timings (8 entity pairs, 15 each) |
| Hybrid (BM25 + dense + RRF), no re-ranker | 529 ms | 698 ms | 744 ms | 100 timings (25 queries, 4 each) |

The hybrid path was timed as that release served it, with query expansion on: the search log of the run window (2026-05-30, 02:17 to 02:47 UTC) records 645 searches, of which 259 were rewritten into two or three variants, 383 were left alone because they had fewer than three words, and 3 fell back after a failed expansion call. The expansion call runs in parallel with the original query's searches, and the expanded searches took about as long on average as the others (621 against 649 ms). The query-embedding call to the provider dominates the hybrid path. An earlier archived run of the hybrid path, with a different mix of 100 queries that were longer on average (4.99 against 3.92 words), measured about 940 ms at p50; the two runs are not a drift measurement. Vendor figures stated without a percentile (Zep under 100 ms, Mem0 under 200 ms) are not used as operands.

**Latency against Mem0 on one host.** The latencies of Table 7 come from different hosts and runs. For nox-mem and Mem0 we measured them again, post-hoc (protocol Section 12.2), on one research host (8 vCPU) on 2026-12-02, with the protocol v2 stores: 300 queries (240 LoCoMo, 60 LongMemEval, seed 42) in six blocks of 50, each arm run alone as a fresh process per block, the arm order rotated so that each arm took each position once, and five warm-up queries per process discarded. The 1,800 timed searches had no error, and CPU time stolen by the hypervisor averaged 1.1% to 2.9% per arm. Each figure is the arm's own wall time per query, which includes one network call to embed the query (Gemini, or OpenAI for M-default) and, for N-prod, its query-expansion call (Table 11).

**Table 11.** Per-query latency on one host, protocol v2 stores, 300 queries. Ratio: paired median of each query's latency over N-prod's, with a bootstrap 95% interval over queries.

| Arm | Median | p90 | Ratio to N-prod |
|---|---:|---:|---:|
| N-core, harness core | 466 ms | 519 ms | 0.37 [0.37, 0.37] |
| N-prod, expansion off | 996 ms | 1,066 ms | 0.74 [0.71, 0.77] |
| N-prod, released package | 1,271 ms | 1,429 ms | 1 |
| M0, Mem0 raw passages | 1,404 ms | 1,563 ms | 1.10 [1.09, 1.12] |
| M1, Mem0 with extraction | 2,268 ms | 2,658 ms | 1.78 [1.76, 1.80] |
| M-default, Mem0 default with two repairs | 5,578 ms | 7,365 ms | 4.23 [4.05, 4.42] |

Mem0 with extraction took 1.78 times as long per query as nox-mem 3.11.2, Mem0 at its default 4.23 times and Mem0 storing raw passages 1.10 times; the harness core answers in about a third of the time of the released package or of Mem0 storing raw passages. The ratios are medians of per-query ratios (the ratio of the M-default and N-prod medians is higher), with intervals over queries in one time window, not over deployments or days. Two limits apply. Mem0 ran Qdrant in local mode, which Mem0 itself advises against above 20,000 points (M-default holds 20,028 memories and 47,703 entity points); a Qdrant server may answer faster. And every figure includes the round trip to an embedding provider (two different providers across the arms); the shares of network and local time were not measured. The N-prod arm with expansion off is 3.11.2 with its own expansion setting off, not the 3.11.3 release, which was not timed.

The API process idles at a 399 MB resident set and peaks at 423 MB under ten concurrent requests. The knowledge-graph path costs nothing per query beyond the host. The embedding call of the hybrid path costs, at the US$0.13 per million input tokens recorded with the May 2026 measurement (Table 5 uses the provider's list price when protocol v2 ran, as recorded in the protocol) and assuming about 10 tokens per query, about US$0.0000013 per query, or US$1.30 per million queries; this is an embedding-only lower bound, since the query-expansion calls of that release were not costed. We measured none of the other systems' footprints.

## 6. Discussion and implications

### 6.1 Practical implications: choosing and comparing memory systems

For a reader choosing a memory system, the comparison separates two questions that vendor reports run together: what an LLM memory retrieves, and what its extraction step costs. Against Mem0 with extraction, under protocol v2, the released nox-mem package shows no overall difference, while the systems differ by dataset: both extracting configurations score higher on LongMemEval, and on LoCoMo M-default scores lower while the M1 contrast shows no difference. Extraction raised indexing provider spend about 60-fold; in a post-hoc measurement on one host, the extracting configurations took 1.78 and 4.23 times as long per query as the released package. Without extraction, Mem0 on its own hybrid store is as cheap to index as nox-mem, takes 1.10 times as long per query, and, in an exploratory contrast, outperforms the released package. The package's deficit against its own core disappears, in exploratory runs on the same queries, with OR matching and query expansion turned off; nox-mem's retrieval core shows no overall difference from Mem0 without extraction. On these benchmarks the extraction step, which accounts for nearly all of the indexing spend, did not improve overall retrieval: under the matched embedder it lowered it by 0.031. Which configuration suits a deployer depends on whether its queries resemble the turn-level or the session-level dataset, and on what it pays for each write.

The first stage shows how fragile such comparisons are. Under native embedders nox-mem and Mem0 split the two datasets; the June matched run gave nox-mem's core the lead on both; under protocol v2, with Mem0 on its own store and its BM25 leg, that lead is gone. Each of the three reports would have supported a different headline, and the one that favored our system was the one in which Mem0 ran, undeclared, without one of its two retrieval legs. A third system, whose scored search surface cannot run without a cross-encoder re-ranker (4 B parameters in our runs), has the highest score on the full set, and we cannot say how much of its lead the re-ranker explains. The plan's anti-cherry-pick rules required both datasets, all categories, per-system per-category results and worst-case latency to be reported; this paper reports both datasets and all categories, gives per-category results for the four first-stage systems with full-set numbers (the protocol v2 breakdown is summarized in Section 4.7), and reports medians and upper percentiles (p90, p95, p99) of latency but not the worst case.

We draw four practical conclusions. First, a comparison of memory systems should state, for every system, which retrieval legs ran: here one leg moved Mem0 by most of the gap the first stage reported between the two systems. Second, results should be reported per dataset and with the granularity of the gold label stated: a memory that extracts facts gained where the label is a session and lost where it is a turn (M1 − M0), and an overall mean hides that reversal. Third, when a system rewrites what it stores, its provenance should be audited: a document-level metric can score a misattributed fact as a retrieval miss, and a user of the memory sees a citation to a document that does not say what is attributed to it. Fourth, cost should be reported beside quality, with each arm named: the services, keys and model calls the systems need differ widely (Table 9), and here the extraction step multiplied indexing spend by about 60 without improving overall retrieval. Vendor-reported answer accuracies, some on vendor-authored benchmarks, are not a substitute for a shared retrieval protocol: the system that leads our comparison reports 93.05% on LoCoMo, and our retrieval measurement neither confirms nor contradicts that number. Table 9 describes shipped configurations, not the measured runs, and its nox-mem row is the npm product, while the first-stage nox-mem was the harness's retrieval core with a provider key for embeddings. We did not vary services or keys, so the comparison does not measure what they buy in quality.

### 6.2 Theoretical implications: what an extraction step buys

A single-file store with conventional lexical and dense retrieval, fused by RRF, showed no overall retrieval difference from a memory that extracts facts with an LLM: its released package shows no overall difference from Mem0 with extraction, and its retrieval core none from Mem0 without it. These intervals include zero, so they show that no difference was detected, not that the systems are equivalent. The store has no trained ranking component (its dense channel uses a pre-trained provider embedding) and no language model on its passage-indexing path. Cost is part of such a comparison: Arjona-Giner et al. (2027) frame retrieval as a trade-off between an inexpensive hybrid retriever and a reasoning-based retriever that costs much more. Here no overall difference was shown between the inexpensive design and a memory that calls a language model at every write, and the re-ranked pipeline scored higher than both overall, in a separate run. That does not make the design better than the alternatives. Mem0 configured without extraction scores higher than the released package at the same indexing spend (exploratory; the package's deficit against its own core disappears, in exploratory runs on the same queries, with OR matching and query expansion turned off, a configuration not contrasted with Mem0), and no ablation of nox-mem's two retrieval channels was run on the comparison's query set to say which part of its pipeline earns the result. What the evidence supports is narrower: on these benchmarks, an LLM extraction step was the expensive part of a memory system and showed no gain in overall retrieval, and a design without it, with every result traceable to the stored text it came from, showed no overall difference from it at a small fraction of the indexing spend.

The ablation contradicts the framing the system started with. The severity signal, around which the system was first designed, has no significant isolated effect in a 31-query ablation, and section-aware ranking over structured entity files carries nearly all of the boost stack's gain over plain hybrid retrieval on the synthetic set, which was built to reward it (Section 5.1). We keep the signal in the score, at its weight, with its measured effect stated, and do not present it as the design's distinguishing feature.

### 6.3 Threats to validity

**Single author and system developer.** The author built nox-mem and ran every comparison. The pre-specification limits but does not remove the room this leaves: the first plan named version ranges rather than pins, and its success criterion turned out to carry no information. The second protocol pinned versions, froze its gates and analysis code before the first scored call, and was challenged before approval by two LLM reviewers from other model families; its post-hoc additions (the second audit reader, the one-host latency, and the M0 contrasts, the per-category breakdown and the nox-mem spend estimate) are marked as such.

**Run dates and versions.** The cross-system runs span 2026-06-15 to 2026-12-02, and the runs of Section 5 were done between 2026-05-19 and 2026-05-30, except the one-host latency comparison of Section 5.4 (2026-12-02); the results describe the versions in Table 1. The compared systems are under active development, and later versions may rank differently; the harness and adapters are public, the per-query outputs of the first-stage full-set runs are versioned, and those of protocol v2 are preserved outside the repository with checksums.

**Corpus.** One corpus of English conversational data from two benchmarks. Its LongMemEval half comes from the oracle variant, which contains only evidence sessions; the benchmark's larger variants add distractor sessions, a harder setting this study does not measure. The production corpus of the system is mostly Portuguese, and the lexical layer applies no Portuguese stemming; we report no multilingual evaluation. Both benchmarks are also shallow in one respect. Uddin et al. (2026) report that 94% of LoCoMo questions, and 85% of LongMemEval questions, need evidence from no more than two earlier sessions, so a system is rarely asked to reconcile several versions of the same fact; the shares may differ in our query pool. Z. He et al. (2026) report that agents with near-saturated performance on LoCoMo perform poorly when memory must guide later actions, and T. Chen et al. (2026) note that long-term dialogue benchmarks focus on explicit fact retrieval and that retrieval-augmented generation struggles with evolving user states. Our retrieval scores say little about these uses of memory.

**Mem0's configuration.** Mem0 ran Qdrant in local mode, which its documentation advises against for stores of this size, and its extraction ran with its default model; another extraction model or namespace scheme could change both its scores and its attribution errors. Restricting every system to the query's conversation, with one Mem0 user per conversation, did not change the LoCoMo conclusion (Table 6).

**One realization.** Each protocol v2 arm was ingested in one document order, and Mem0's extraction is stochastic; the query bootstrap does not cover the variability of another extraction run. The Mem0 arms that call OpenAI at ingest (M1, M1s, M-default) were interrupted once, on 2026-11-30 (UTC), when the provider account ran out of credit and Mem0 returned an empty result for each failed call without raising an error; each ingest log was cut at the first failed document and the arm resumed from that document in the same order. Whether a failed call left a trace in Mem0's write context was not checked. The provenance audit was read by two LLMs and not adjudicated by a human, and no run separates the granularity of the gold label from the dataset.

**Benchmark authorship.** EverMemBench is authored by the developers of EverOS, and we compare against its published MemOS figures without re-running MemOS.

**Missing system.** Letta produced no number in this environment. That is a deployability observation and not a quality claim about Letta.

**Canonical outputs.** The query files and per-query outputs of the 2026-06-15 run were lost with its pod, so its exact sample is unknown (Section 4.3); the full-set runs retain theirs, and an evidence dataset with a verifier checks 132 values and statements of Section 6 of the technical report, the section this article's Section 4 condenses, against them; the figures it cannot recompute are listed there with the reason.

### 6.4 Limitations of the system

nox-mem retrieves only what has been ingested; a corpus never ingested yields zero recall. Its dense layer depends on one provider's embedding API, and a keyless deployment falls back to lexical retrieval. It runs one SQLite file per store on one host, with no sharding or replication, and has no write-side concurrency control beyond the transaction of each ingest. We did not test how the system handles facts that later change: retention is by chunk type and age, and a benchmark that penalizes the reuse of outdated memory (Uddin et al., 2026) would test a different property from the one we measured. Its vector search is exact, which we expect, without having measured it, to start to matter near 100k vectors. Our corpus is conversation text, while Zhao et al. (2026) argue that agent memory is a stream of states, actions, observations and tool outputs, and report that memory systems relying on similarity-based retrieval underperform on such trajectories; we did not test nox-mem on them. nox-mem also retrieves once and passes the result to the reader; Ji et al. (2026) argue that such a retrieve-then-reason design cannot adapt memory access to evidence found during inference, and report gains of up to 23% from an iterative method on LoCoMo and LongMemEval. We did not test an iterative design. The shadow gate is an operator procedure, not an automated statistical test, and in May 2026 it was bypassed (Section 3.4).

## 7. Conclusion

We described a memory system for LLM agents that keeps each store in one SQLite file, retrieves with BM25 and dense embeddings fused by RRF, ranks with a hand-specified salience score and indexes passages without a language model, and we set it against five memory systems, four of which produced scores, in two stages, each planned before its first run. Against Mem0 with LLM fact extraction, the released package showed no overall difference in retrieval, with the extracting configurations ahead on the session-labelled dataset; on the turn-labelled one, one scored lower and the other showed no difference. The extraction was where the cost lay: it multiplied indexing provider spend by about 60, and in a post-hoc measurement on one host the extracting configurations took 1.78 and 4.23 times as long per query. In an exploratory contrast, Mem0 without extraction on its own hybrid store outperformed the released package, which scored 0.047 below its own core (a loss that exploratory runs remove with OR matching and query expansion off), and showed no overall difference from that core; EverOS, scored through a surface that requires a cross-encoder re-ranker, scored highest. The comparison's other findings are about comparison itself: enabling one retrieval leg moved a system by most of an earlier gap, the system order differed between turn-level and session-level gold, and extracted facts were credited to sources that do not state them. An earlier lead of our own system did not survive the second protocol, and the signal the system was first built around showed no significant effect in a 31-query ablation.

Four experiments would settle what this paper leaves open: scoring EverOS's candidate lists before and after its re-ranker, and adding a cross-encoder stage to nox-mem on the full corpus, to measure what re-ranking contributes to each; a pre-registered comparison of the current nox-mem release with Mem0 without extraction on a benchmark not used to choose the release's search settings, timed on one host with Mem0 on a Qdrant server; running MemOS and EverOS through the same EverMemBench harness instead of comparing against published figures; and scoring the same queries and retrieved outputs against fact-, turn- and session-level relevance labels, to separate what extraction does to retrieval from what it does to attribution.

---

## Declaration of generative AI and AI-assisted technologies in the manuscript preparation process

During the preparation of this work the author used Anthropic's Claude models (Opus and Sonnet), through the Claude Code command-line agent, to write and run code and evaluation scripts, to build the mechanical checks that test the manuscript's numbers against the experiment artifacts, and to draft and edit the text. Drafts of the technical report from which this article derives were also reviewed read-only by LLM-based reviewers from other model families (GLM, Grok, Kimi and Codex) and by a further Anthropic model (Fable), and this manuscript was challenged read-only by Codex, Grok and Kimi and, in a final read of the resubmission, by Fable; their findings were checked against the artifacts before being accepted or rejected. After using these tools, the author reviewed and edited the content as needed and takes full responsibility for the content of the published article. Models that are components of the system or of the evaluation (the embedding model, the extraction model, the answer-generation backbones and the judges) are part of the method and are named where they are used.

## Data availability

The source code (MIT license), the evaluation harness and adapters, the per-query outputs of the first-stage full-set runs, the protocol, code and aggregate results of protocol v2 (its per-query outputs are preserved outside the repository with checksums), and an evidence dataset with a verifier that recomputes the figures of Section 6 of the technical report (condensed here as Section 4) are publicly available. Their links are withheld for double-anonymized review and are given on the title page; Supplementary material S4 is an anonymized copy of the code, the two evaluation harnesses, the execution plan and the evidence dataset; it was built before protocol v2 and does not contain it, so the protocol, code and aggregate results of protocol v2 are in the repository only and can be made available to reviewers through the editor.

## Declaration of competing interest

The author developed the system evaluated in this paper. The author has no financial relationship with the developers of the compared systems.

## Funding

This research did not receive any specific grant from funding agencies in the public, commercial, or not-for-profit sectors.

## Supplementary material

S1. The full technical report from which this article is condensed (anonymized), with the sections moved out of this article: classical multi-hop QA, LoCoMo cross-benchmark results, the EverMemBench multi-hop analysis, the orchestration experiments, the five-batch protocol, and a summary of the session-brief measurements.

S2. Cross-backbone analysis and the retrieval add-on experiments on EverMemBench.

S3. Operational appendices: interfaces, schedule, backups, observability and error-rate monitoring, the measured account of the session brief, and the author's unmeasured estimates of the compared systems' footprints.

S4. Code and evidence (anonymized, zip): the system's source and tests, the cross-system harness with one adapter per system, the EverMemBench harness of Section 5, the execution plan (its 2026-11-08 revision, whose methodology text is identical to the version committed on 2026-05-21 before the first run), and the per-query outputs with the verifier that recomputes the figures of Section 6 of the technical report.

S5. Erratum to the technical report in S1 (anonymized): the errors an audit of the report found, deposited with the report as a new version of its record; this article already reflects them.

---

## References

Arjona-Giner, S., Llorens-Largo, F., Real-Fernández, A., & Molina-Carmona, R. (2027). When is LLM-based reasoning retrieval worth the cost? Lightweight cost-aware query routing for retrieval-augmented generation. *Information Processing & Management, 64*(2), Article 105287. https://doi.org/10.1016/j.ipm.2026.105287

Bao, Z., Zhang, S., Zhang, H., Lou, S., Wen, M., & Luo, M. (2026). *Is complex agentic memory always needed? Naive RAG is stronger than we thought* (arXiv:2610.30755). arXiv. https://doi.org/10.48550/arXiv.2610.30755

Chen, D., Niu, S., Li, K., Liu, P., Zheng, X., Tang, B., Li, X., Xiong, F., & Li, Z. (2026). HaluMem: Evaluating hallucinations in memory systems of agents. In *Proceedings of the 2026 Conference on Empirical Methods in Natural Language Processing* (pp. 5073–5108). Association for Computational Linguistics. https://doi.org/10.18653/2026.emnlp-main.220

Chen, T., Lu, J., Shen, Y., & Zhang, L. (2026). ES-MemEval: Benchmarking conversational agents on personalized long-term emotional support. In *Proceedings of the ACM Web Conference 2026* (pp. 5810–5821). Association for Computing Machinery. https://doi.org/10.1145/3774904.3792143

Chhikara, P., Khant, D., Aryan, S., Singh, T., & Yadav, D. (2025). Mem0: Building production-ready AI agents with scalable long-term memory. In *ECAI 2025* (pp. 2993–3000). IOS Press. https://doi.org/10.3233/FAIA251160

Cormack, G. V., Clarke, C. L. A., & Buettcher, S. (2009). Reciprocal rank fusion outperforms Condorcet and individual rank learning methods. In *Proceedings of the 32nd International ACM SIGIR Conference on Research and Development in Information Retrieval* (pp. 758–759). ACM. https://doi.org/10.1145/1571941.1572114

Dai, Z., Deng, S., Guan, S., Tian, Y., Yao, X., Yan, X., & Cheng, J. (2026). RecMem: Recurrence-based memory consolidation for efficient and effective long-running LLM agents. In *Findings of the Association for Computational Linguistics: ACL 2026* (pp. 32353–32376). Association for Computational Linguistics. https://doi.org/10.18653/v1/2026.findings-acl.1619

Fang, J., Deng, X., Xu, H., Jiang, Z., Tang, Y., Xu, Z., Deng, S., Yao, Y., Wang, M., Qiao, S., Chen, H., & Zhang, N. (2026). LightMem: Lightweight and efficient memory-augmented generation. In *International Conference on Learning Representations (ICLR 2026)*. OpenReview. https://openreview.net/forum?id=dyJ0GWpjJB

Gao, H.-A., Geng, J., Hua, W., Hu, M., Juan, X., Liu, H., Liu, S., Qiu, J., Qi, X., Ren, Q., Wu, Y., Wang, H., Xiao, H., Zhou, Y., Zhang, S., Zhang, J., Xiang, J., Fang, Y., Zhao, Q., . . . Wang, M. (2026). A survey of self-evolving agents: What, when, how, and where to evolve on the path to artificial super intelligence. *Transactions on Machine Learning Research*. https://openreview.net/forum?id=CTr3bovS5F

Garcia, A. (2024). *sqlite-vec* [Computer software]. GitHub. https://github.com/asg017/sqlite-vec

Ghumare, R. (2026). *agentmemory* (Version 0.9.21) [Computer software]. GitHub. https://github.com/rohitg00/agentmemory

Guo, Z., Xia, L., Yu, Y., Ao, T., & Huang, C. (2025). LightRAG: Simple and fast retrieval-augmented generation. In *Findings of the Association for Computational Linguistics: EMNLP 2025* (pp. 10746–10761). Association for Computational Linguistics. https://doi.org/10.18653/v1/2025.findings-emnlp.568

Gutiérrez, B. J., Shu, Y., Gu, Y., Yasunaga, M., & Su, Y. (2024). HippoRAG: Neurobiologically inspired long-term memory for large language models. In *Advances in Neural Information Processing Systems* (Vol. 37, pp. 59532–59569). https://proceedings.neurips.cc/paper_files/paper/2024/hash/6ddc001d07ca4f319af96a3024f6dbd1-Abstract-Conference.html

Gutiérrez, B. J., Shu, Y., Qi, W., Zhou, S., & Su, Y. (2025). From RAG to memory: Non-parametric continual learning for large language models. In *Proceedings of the 42nd International Conference on Machine Learning* (Vol. 267, pp. 21497–21515). PMLR. https://proceedings.mlr.press/v267/gutierrez25a.html

He, X., Zhoubian, S., Yang, R., Wen, Y., Wang, Z., Hu, Y., Yang, K., Zhang, Y., Nie, P., Han, J., & Zhai, C. (2026). *Memory tax: Dissecting the net value of agent memory* (arXiv:2610.34073). arXiv. https://doi.org/10.48550/arXiv.2610.34073

He, Z., Wang, Y., Zhi, C., Hu, Y., Chen, T.-P., Yin, L., Chen, Z., Wu, T. A., Ouyang, S., Wang, Z., Pei, J., McAuley, J., Choi, Y., & Pentland, A. (2026). *MemoryArena: Benchmarking agent memory in interdependent multi-session agentic tasks* (arXiv:2602.16313). arXiv. https://arxiv.org/abs/2602.16313

Hu, C., Gao, X., Zhou, Z., Xu, D., Bai, Y., Li, X., Zhang, H., Li, T., Zhang, C., Bing, L., & Deng, Y. (2026a). EverMemOS: A self-organizing memory operating system for structured long-horizon reasoning. In *Proceedings of the 64th Annual Meeting of the Association for Computational Linguistics (Volume 1: Long Papers)* (pp. 45836–45853). Association for Computational Linguistics. https://doi.org/10.18653/v1/2026.acl-long.2125

Hu, C., Li, T., Gao, X., Chen, H., Bai, Y., Xu, D., Lin, T., Li, X., Han, Y., Pei, J., & Deng, Y. (2026b). Evaluating long-horizon memory for multi-party collaborative dialogues. In *Proceedings of the 32nd ACM SIGKDD Conference on Knowledge Discovery and Data Mining V.2* (pp. 9082–9090). ACM. https://doi.org/10.1145/3770855.3817589

Hu, Y., Wang, Y., & McAuley, J. (2026). Evaluating memory in LLM agents via incremental multi-turn interactions. In *International Conference on Learning Representations (ICLR 2026)*. OpenReview. https://openreview.net/forum?id=DT7JyQC3MR

Ji, S., Li, Y., & Hooi, B. (2026). *Memory is reconstructed, not retrieved: Graph memory for LLM agents* (arXiv:2606.06036). arXiv. https://arxiv.org/abs/2606.06036

Lee, J., Chen, F., Dua, S., Cer, D., Shanbhogue, M., Naim, I., Ábrego, G. H., Li, Z., Chen, K., Vera, H. S., Ren, X., Zhang, S., Salz, D., Boratko, M., Han, J., Chen, B., Huang, S., Rao, V., Suganthan, P., . . . Duerig, T. (2025). *Gemini Embedding: Generalizable embeddings from Gemini* (arXiv:2503.07891). arXiv. https://doi.org/10.48550/arXiv.2503.07891

Li, K., Yu, X., Ni, Z., Zeng, Y., Xu, Y., Zhang, Z., Li, X., Sang, J., Duan, X., Wang, X., Liu, C., & Tan, J. (2026). TiMem: Temporal-hierarchical memory consolidation for long-horizon conversational agents. In *Findings of the Association for Computational Linguistics: ACL 2026* (pp. 21700–21720). Association for Computational Linguistics. https://doi.org/10.18653/v1/2026.findings-acl.1091

Li, Z., Xi, C., Li, C., Chen, D., Chen, B., Song, S., Niu, S., Wang, H., Yang, J., Tang, C., Yu, Q., Zhao, J., Wang, Y., Liu, P., Lin, Z., Wang, P., Huo, J., Chen, T., Chen, K., . . . Xiong, F. (2025). *MemOS: A memory OS for AI system* (arXiv:2507.03724). arXiv. https://doi.org/10.48550/arXiv.2507.03724

Liu, J., Su, Y., Xia, P., Han, S., Zheng, Z., Xie, C., Ding, M., & Yao, H. (2026). SimpleMem: Efficient lifelong memory for LLM agents. In *Proceedings of the 43rd International Conference on Machine Learning* (Vol. 306, pp. 78500–78513). PMLR. https://proceedings.mlr.press/v306/liu26dx.html

Ma, W., Nan, J., & Wu, W. (2026). What deserves memory: Adaptive memory distillation for LLM agents. In *Proceedings of the 64th Annual Meeting of the Association for Computational Linguistics (Volume 1: Long Papers)* (pp. 34789–34812). Association for Computational Linguistics. https://doi.org/10.18653/v1/2026.acl-long.1607

Maharana, A., Lee, D.-H., Tulyakov, S., Bansal, M., Barbieri, F., & Fang, Y. (2024). Evaluating very long-term conversational memory of LLM agents. In *Proceedings of the 62nd Annual Meeting of the Association for Computational Linguistics (Volume 1: Long Papers)* (pp. 13851–13870). Association for Computational Linguistics. https://doi.org/10.18653/v1/2024.acl-long.747

Mo, F., Gao, Y., Wu, Z., Liu, X., Chen, P., Li, Z., Wang, Z., Li, X., Jiang, M., & Nie, J.-Y. (2026). Leveraging historical information to boost retrieval-augmented generation in conversations. *Information Processing & Management, 63*(2), Article 104449. https://doi.org/10.1016/j.ipm.2025.104449

Muennighoff, N., Tazi, N., Magne, L., & Reimers, N. (2023). MTEB: Massive text embedding benchmark. In *Proceedings of the 17th Conference of the European Chapter of the Association for Computational Linguistics* (pp. 2014–2037). Association for Computational Linguistics. https://doi.org/10.18653/v1/2023.eacl-main.148

Nogueira, R., & Cho, K. (2019). *Passage re-ranking with BERT* (arXiv:1901.04085). arXiv. https://doi.org/10.48550/arXiv.1901.04085

Oosterhuis, H., Jagerman, R., Qin, Z., & Wang, X. (2025). Optimizing compound retrieval systems. In *Proceedings of the 48th International ACM SIGIR Conference on Research and Development in Information Retrieval* (pp. 2361–2371). Association for Computing Machinery. https://doi.org/10.1145/3726302.3730051

Packer, C., Wooders, S., Lin, K., Fang, V., Patil, S. G., Stoica, I., & Gonzalez, J. E. (2023). *MemGPT: Towards LLMs as operating systems* (arXiv:2310.08560). arXiv. https://doi.org/10.48550/arXiv.2310.08560

Pan, Z., Wu, Q., Jiang, H., Luo, X., Cheng, H., Li, D., Yang, Y., Lin, C.-Y., Zhao, H. V., Qiu, L., & Gao, J. (2025). SeCom: On memory construction and retrieval for personalized conversational agents. In *The Thirteenth International Conference on Learning Representations (ICLR 2025)*. https://openreview.net/forum?id=xKDZAW0He3

Park, J. S., O'Brien, J. C., Cai, C. J., Morris, M. R., Liang, P., & Bernstein, M. S. (2023). Generative agents: Interactive simulacra of human behavior. In *Proceedings of the 36th Annual ACM Symposium on User Interface Software and Technology* (pp. 1–22). ACM. https://doi.org/10.1145/3586183.3606763

Quek, R. W. H., Lee, S., Leong, A. W. L., Verma, A., Prakash, A., Chen, N. F., Low, B. K. H., Rus, D., & Solar-Lezama, A. (2026). *MeMo: Memory as a model* (arXiv:2605.15156). arXiv. https://doi.org/10.48550/arXiv.2605.15156

Rasmussen, P., Paliychuk, P., Beauvais, T., Ryan, J., & Chalef, D. (2025). *Zep: A temporal knowledge graph architecture for agent memory* (arXiv:2501.13956). arXiv. https://doi.org/10.48550/arXiv.2501.13956

Rathee, M., Venktesh, V., MacAvaney, S., & Anand, A. (2025). Breaking the lens of the telescope: Online relevance estimation over large retrieval sets. In *Proceedings of the 48th International ACM SIGIR Conference on Research and Development in Information Retrieval* (pp. 2287–2297). Association for Computing Machinery. https://doi.org/10.1145/3726302.3729910

Reimers, N., & Gurevych, I. (2019). Sentence-BERT: Sentence embeddings using Siamese BERT-networks. In *Proceedings of the 2019 Conference on Empirical Methods in Natural Language Processing and the 9th International Joint Conference on Natural Language Processing (EMNLP-IJCNLP)* (pp. 3982–3992). Association for Computational Linguistics. https://doi.org/10.18653/v1/D19-1410

Robertson, S., & Zaragoza, H. (2009). The probabilistic relevance framework: BM25 and beyond. *Foundations and Trends in Information Retrieval, 4*(1–2), 1–174. https://doi.org/10.1561/1500000019

Shao, J., Lu, Y., Zhang, Y., & Luo, B. (2026). When stored evidence stops being usable: Scale-conditioned evaluation of agent memory. In *Advances in Neural Information Processing Systems* (NeurIPS 2026 Evaluations and Datasets Track). OpenReview. https://openreview.net/forum?id=LXvDQgan2w

Sharma, R., & Lall, R. (2026). *When does selection replace extraction? A pre-registered test of agent memory with a typed decision model* (arXiv:2609.34227). arXiv. https://doi.org/10.48550/arXiv.2609.34227

Tan, H., Zhang, Z., Ma, C., Chen, X., Dai, Q., & Dong, Z. (2025). MemBench: Towards more comprehensive evaluation on the memory of LLM-based agents. In *Findings of the Association for Computational Linguistics: ACL 2025* (pp. 19336–19352). Association for Computational Linguistics. https://doi.org/10.18653/v1/2025.findings-acl.989

Thakur, N., Reimers, N., Rücklé, A., Srivastava, A., & Gurevych, I. (2021). BEIR: A heterogenous benchmark for zero-shot evaluation of information retrieval models. In *Proceedings of the Neural Information Processing Systems Track on Datasets and Benchmarks*. arXiv. https://doi.org/10.48550/arXiv.2104.08663

Trivedi, H., Balasubramanian, N., Khot, T., & Sabharwal, A. (2022). MuSiQue: Multihop questions via single-hop question composition. *Transactions of the Association for Computational Linguistics, 10*, 539–554. https://doi.org/10.1162/tacl_a_00475

Uddin, M. N., Shubham, K., Blanco, E., Baral, C., & Wang, G. (2026). From recall to forgetting: Benchmarking long-term memory for personalized agents. In *Findings of the Association for Computational Linguistics: ACL 2026* (pp. 26814–26841). Association for Computational Linguistics. https://doi.org/10.18653/v1/2026.findings-acl.1337

Venktesh, V., Rathee, M., & Anand, A. (2026). When more reformulations hurt: Avoiding drift using ranker feedback. In *Proceedings of the 49th International ACM SIGIR Conference on Research and Development in Information Retrieval* (pp. 1778–1788). Association for Computing Machinery. https://doi.org/10.1145/3805712.3809721

Wang, W., Wei, F., Dong, L., Bao, H., Yang, N., & Zhou, M. (2020). MiniLM: Deep self-attention distillation for task-agnostic compression of pre-trained transformers. In *Advances in Neural Information Processing Systems* (Vol. 33, pp. 5776–5788). https://proceedings.neurips.cc/paper/2020/hash/3f5ee243547dee91fbd053c1c4a845aa-Abstract.html

Wang, Y., Takanobu, R., Liang, Z., Mao, Y., Hu, Y., McAuley, J., & Wu, X. (2025). *Mem-α: Learning memory construction via reinforcement learning* (arXiv:2509.25911). arXiv. https://doi.org/10.48550/arXiv.2509.25911

Wu, D., Wang, H., Yu, W., Zhang, Y., Chang, K.-W., & Yu, D. (2025). LongMemEval: Benchmarking chat assistants on long-term interactive memory. In *International Conference on Learning Representations (ICLR 2025)*. OpenReview. https://openreview.net/forum?id=pZiyCaVuti

Wu, Y., Lin, T., Zhou, Y., Zhang, F., Guo, Q., Zhou, X., Wang, S., Liu, X., Ma, Y., & Fang, Y. (2026). *Memory in the LLM era: Modular architectures and strategies in a unified framework* (arXiv:2604.01707). arXiv. https://doi.org/10.48550/arXiv.2604.01707

Wu, Y., & Wang, K. (2026). Multi-model pseudo-document generation and reconstruction for hybrid query expansion. *Information Processing & Management, 63*(3), Article 104543. https://doi.org/10.1016/j.ipm.2025.104543

Xiong, Y., Tu, X., & Zhao, W. (2025). AFR-Rank: An effective and highly efficient LLM-based listwise reranking framework via filtering noise documents. *Information Processing & Management, 62*(6), Article 104232. https://doi.org/10.1016/j.ipm.2025.104232

Xiong, Z., Lin, Y., Xie, W., He, P., Liu, Z., Tang, J., Lakkaraju, H., & Xiang, Z. (2026). How memory management impacts LLM agents: An empirical study of experience-following behavior. In *Proceedings of the 64th Annual Meeting of the Association for Computational Linguistics (Volume 1: Long Papers)* (pp. 623–645). Association for Computational Linguistics. https://doi.org/10.18653/v1/2026.acl-long.27

Xu, J., Szlam, A., & Weston, J. (2022). Beyond goldfish memory: Long-term open-domain conversation. In *Proceedings of the 60th Annual Meeting of the Association for Computational Linguistics (Volume 1: Long Papers)* (pp. 5180–5197). Association for Computational Linguistics. https://doi.org/10.18653/v1/2022.acl-long.356

Xu, X., Xu, B., Tian, X., Huang, Z., Chen, R., Li, Y., & Shen, H. (2026). Chain-of-Memory: Lightweight memory construction with dynamic evolution for LLM agents. In *Proceedings of the 64th Annual Meeting of the Association for Computational Linguistics (Volume 1: Long Papers)* (pp. 11618–11631). Association for Computational Linguistics. https://doi.org/10.18653/v1/2026.acl-long.534

Yan, S., Yang, X., Huang, Z., Nie, E., Ding, Z., Li, Z., Ma, X., Bi, J., Kersting, K., Pan, J. Z., Schütze, H., Tresp, V., & Ma, Y. (2026). Memory-R1: Enhancing large language model agents to manage and utilize memories via reinforcement learning. In *Proceedings of the 64th Annual Meeting of the Association for Computational Linguistics (Volume 1: Long Papers)* (pp. 12805–12825). Association for Computational Linguistics. https://doi.org/10.18653/v1/2026.acl-long.583

Yang, Z., Qi, P., Zhang, S., Bengio, Y., Cohen, W. W., Salakhutdinov, R., & Manning, C. D. (2018). HotpotQA: A dataset for diverse, explainable multi-hop question answering. In *Proceedings of the 2018 Conference on Empirical Methods in Natural Language Processing* (pp. 2369–2380). Association for Computational Linguistics. https://doi.org/10.18653/v1/D18-1259

Yao, S., Zhao, J., Yu, D., Du, N., Shafran, I., Narasimhan, K., & Cao, Y. (2023). ReAct: Synergizing reasoning and acting in language models. In *International Conference on Learning Representations (ICLR 2023)*. arXiv. https://doi.org/10.48550/arXiv.2210.03629

Yu, H., Chen, T., Feng, J., Chen, J., Dai, W., Yu, Q., Zhang, Y.-Q., Ma, W.-Y., Liu, J., Wang, M., & Zhou, H. (2026). MemAgent: Reshaping long-context LLM with multi-conv RL-based memory agent. In *International Conference on Learning Representations (ICLR 2026)*. OpenReview. https://openreview.net/forum?id=k5nIOvYGCL

Yuan, B., Su, Y., & Yao, K. (2026). *Diagnosing retrieval vs. utilization bottlenecks in LLM agent memory* (arXiv:2603.02473). arXiv. https://doi.org/10.48550/arXiv.2603.02473

Zerhoudi, S., Granitzer, M., & Mitrović, J. (2026). NuggetIndex: Governed atomic retrieval for maintainable RAG. In *Proceedings of the 49th International ACM SIGIR Conference on Research and Development in Information Retrieval* (pp. 2286–2296). Association for Computing Machinery. https://doi.org/10.1145/3805712.3809687

Zhang, J., Zhang, H., Zhang, D., Liu, Y., & Huang, S. (2024). End-to-end beam retrieval for multi-hop question answering. In *Proceedings of the 2024 Conference of the North American Chapter of the Association for Computational Linguistics: Human Language Technologies (Volume 1: Long Papers)* (pp. 1718–1731). Association for Computational Linguistics. https://doi.org/10.18653/v1/2024.naacl-long.96

Zhang, Y., Li, M., Long, D., Zhang, X., Lin, H., Yang, B., Xie, P., Yang, A., Liu, D., Lin, J., Huang, F., & Zhou, J. (2025). *Qwen3 Embedding: Advancing text embedding and reranking through foundation models* (arXiv:2506.05176). arXiv. https://doi.org/10.48550/arXiv.2506.05176

Zhang, Y., Shu, J., Ma, Y., Lin, X., Wu, S., & Sang, J. (2026). Memory as action: Autonomous context curation for long-horizon agentic tasks. In *Findings of the Association for Computational Linguistics: ACL 2026* (pp. 19149–19164). Association for Computational Linguistics. https://doi.org/10.18653/v1/2026.findings-acl.956

Zhang, Z., Dai, Q., Bo, X., Ma, C., Li, R., Chen, X., Zhu, J., Dong, Z., & Wen, J.-R. (2025). A survey on the memory mechanism of large language model-based agents. *ACM Transactions on Information Systems, 43*(6), 1–47. https://doi.org/10.1145/3748302

Zhang, Z., Zhang, Y., Tan, H., Li, R., & Chen, X. (2026). Explicit vs. implicit memory: Exploring multi-hop complex reasoning over personalized information. In *Proceedings of the 32nd ACM SIGKDD Conference on Knowledge Discovery and Data Mining, Volume 1* (pp. 1964–1974). Association for Computing Machinery. https://doi.org/10.1145/3770854.3780184

Zhao, Y., Yuan, B., Huang, J., Yuan, H., Yu, Z., Xu, H., Hu, L., Shankarampeta, A., Huang, Z., Ni, W., Tian, Y., & Zhao, J. (2026). *AMA-Bench: Evaluating long-horizon memory for agentic applications* (arXiv:2602.22769). arXiv. https://arxiv.org/abs/2602.22769

Zhong, W., Guo, L., Gao, Q., Ye, H., & Wang, Y. (2024). MemoryBank: Enhancing large language models with long-term memory. *Proceedings of the AAAI Conference on Artificial Intelligence, 38*(17), 19724–19731. https://doi.org/10.1609/aaai.v38i17.29946

Zhou, Y., Wang, S., Koopman, B., & Zuccon, G. (2026a). *Do conversational agents need explicit memory? A controlled comparison with raw-history retrieval* (arXiv:2610.24671). arXiv. https://doi.org/10.48550/arXiv.2610.24671

Zhou, Y., Wang, S., Koopman, B., & Zuccon, G. (2026b). *Reproducing LightMem: When does memory construction help over raw-turn retrieval?* (arXiv:2607.29104). arXiv. https://doi.org/10.48550/arXiv.2607.29104

Zhou, Z., Qu, A., Wu, Z., Kim, S., Prakash, A., Rus, D., Low, B. K. H., & Liang, P. P. (2026). MEM1: Learning to synergize memory and reasoning for efficient long-horizon agents. In *International Conference on Learning Representations (ICLR 2026)*. OpenReview. https://openreview.net/forum?id=XY8AaxDSLb
