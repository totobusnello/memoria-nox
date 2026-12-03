# Response to the Editor

Manuscript IPM-D-26-10125, "nox-mem: a single-file hybrid memory for LLM agents, and a pre-specified
comparison against five memory systems".

Dear Editor,

Thank you for the desk assessment. We address each comment below, quoting it and stating what changed
and naming the sections and tables where each change is. Section and table references are to the
revised manuscript.

Before the comments, we report a change to the paper's main result.

## A change of result, found while revising

Preparing the revision, we checked the manuscript's factual claims against their primary sources
(code, run scripts, logs and outputs). The check found that the embedding-matched run on which the
submitted version based its lead over Mem0 had not run Mem0 as described: Mem0 had stored raw passages
without its LLM fact extraction, had searched without its BM25 leg, and had used a vector store other
than its default; and the nox-mem scored there was the evaluation harness, not the released package
(Sections 4.5.1, items (a) to (e), and 4.5.2). The submitted text named the vector store but declared
none of the rest.

We therefore ran the nox-mem and Mem0 comparison again under a second protocol, approved and frozen in
the public repository before its first scored call (Section 4.5.2, Tables 5 and 6): Mem0 2.0.10 on its
default store with BM25, storing raw passages (M0), with BM25 switched off (M0-off), with LLM extraction
(M1), and at its documented default with the two repairs it needs to run (M-default), against the
harness core (N-core) and the nox-mem package as installed from npm (N-prod), on the same 6,830
documents and 2,482 queries. The new result replaces the old one:

- Against Mem0 with extraction, the released package shows no overall difference in nDCG@10
  (M1 − N-prod +0.021, 95% CI [−0.009, 0.052]; M-default − N-prod −0.019 [−0.049, 0.015]), with
  opposite dataset results: both Mem0 configurations higher on LongMemEval; on LoCoMo, M-default lower
  and no difference shown for M1.
- Extraction raised indexing provider spend from US$0.53 to US$31.48–32.43 (59.4 and 61.2 times),
  and, in a post-hoc measurement on one host, the extracting configurations took 1.78 and 4.23 times as
  long per query.
- Without extraction, Mem0 outperforms the released package by 0.0516 [0.0326, 0.0685] at the same
  indexing spend; nox-mem's retrieval core shows no overall difference from it (both contrasts
  exploratory).
- Switching Mem0's BM25 leg off on the same store costs it 0.056, against the 0.068 gap the submitted
  version reported.

The abstract, highlights, introduction, discussion and conclusion now report this result. The lead
reported in the submitted version is described in Sections 4.5.1, 4.5.2 and 6.1 as a finding about how
such comparisons fail, not as a result. A provenance file on the revision branch of the repository, checked in
continuous integration, ties the manuscript's sourced claims to the artifacts they come from; Sections
4.3, 4.4, 5.1, 5.2 and 6.3 state which results can no longer be recomputed. As stated in the generative-AI
declaration, LLM-based reviewers from other model families (Codex and Kimi, among those named
there) challenged the revised thesis before resubmission; their objections were checked against the artifacts and led to changes
(for example, an overall interval that includes zero is reported as no difference shown, not as
equivalence, and the results they found missing were added to Tables 5 and 6).

## Comment 1: highlights

> Highlights are not highlights (i.e., what is unique about your research) or are too long. Keep each
> to about a sentence or two, which would be about 15 to 30 words. Highlight the great stuff!

The five highlights were rewritten as findings, each with its number, at 24 to 28 words each. They now
state: no overall retrieval difference against Mem0 with extraction under a pre-published protocol;
extraction raised the indexing spend about 60-fold, and the extracting configurations took 1.78 and 4.23
times as long per query; Mem0 without extraction outperforms the released package by 0.0516 at the same
spend (exploratory); Mem0's BM25 leg adds 0.056 nDCG@10, and, in three of four extraction
contrasts, the system order differs between the turn-labelled and the session-labelled dataset; and extraction
misattributes sources (16 of 40 audited LoCoMo facts). Highlights section and
`highlights.txt`.

## Comment 2: abstract

> Your abstract does not highlight the specifics of your research or findings but contains too much
> background information. Some details of your research would be nice […] (e.g., sample size, dataset
> size, numbers from results, etc.)

The abstract (249 words) now has one sentence of background. The rest reports the corpus and sample
(6,830 documents from LoCoMo and LongMemEval, 2,482 queries, nDCG@10), the protocol, the effect sizes
with 95% confidence intervals, the indexing spend in US dollars, the per-query latency ratios, the BM25
effect, the audit counts (16 of 40 and 0 of 20) and the score of the highest system (0.6455).

## Comment 3: explicit research objectives

> There needs to be an explicit research objective(s) stated, preferably as a separate section.

Section 1.1, "Research objectives", states three objectives (RO1 to RO3), each pointing to the section
that answers it: RO1, how memory systems compare under the same corpus, queries and metric, and whether
the order holds when the configuration changes (Section 4); RO2, what a single-file design without a
language model on its indexing path achieves against systems that extract facts with an LLM, and what
the measurements show about indexing spend, latency and operating requirements (Sections 3, 4.5.2, 4.8
and 5.4); RO3, which ranking components produce the gains (Section 5).

## Comment 4: theoretical and practical implications, and difference from existing work

> You must more clearly highlight your research's theoretical and practical implications; it is unclear
> how this research differs from existing work. There should be an explicit section addressing the
> discussion of results and implications.

Section 6 is now "Discussion and implications", with two subsections on implications:

- **6.1 Practical implications: choosing and comparing memory systems.** For a deployer: the extraction
  step accounts for nearly all of the indexing spend and did not improve overall retrieval on these
  benchmarks; the better configuration depends on whether queries resemble the turn-level or the
  session-level dataset. For an evaluator: four rules drawn from the results (state which retrieval legs
  ran; report per dataset with the gold granularity stated; audit provenance when a system rewrites
  what it stores; report cost beside quality with each arm named).
- **6.2 Theoretical implications: what an extraction step buys.** A single-file store with conventional
  hybrid retrieval showed no overall retrieval difference from a memory that extracts facts with an LLM
  (an interval that includes zero, not a claim of equivalence), at a small fraction of the indexing
  spend, with every result traceable to the stored text. The evidence therefore does not support an
  overall retrieval benefit from LLM extraction here (it gained on LongMemEval and lost on LoCoMo); separately, the released package scores below both Mem0
  without extraction and its own retrieval core.

How the work differs from existing work is stated in Section 1 (contributions 1 to 4) and Section 2.4.
Studies that put several memory systems under one protocol are recent and score answer accuracy, and
some vendor-reported accuracies come from benchmarks the vendor authored (Sections 1, 4.6 and 6.1). We
found no study that runs Mem0, Zep, EverOS and Letta on one corpus under one retrieval metric. This
paper attempts that (Letta produced no scores, which we report as a deployment result), with a
matched-embedder variant, under plans fixed before the runs, separates the cost of LLM extraction from its effect on retrieval, and
audits extracted facts against their sources.

## Comment 5: copy editing

> The manuscript requires thorough copy editing. […] many of the IP&M audience members are not native
> English speakers.

The manuscript was copy edited with non-native readers in mind: long sentences were split, each
system configuration has one short name used throughout (M0, M0-off, M1, M-default, N-core, N-prod),
and the reading rule for intervals is stated in Section 4.5.2, before Tables 5 and 6, and again in Section 6.2. A separate pass removed
vague and promotional wording, and the claims of difference were checked against their intervals.

## Comment 6: more detail on literature, methods, data and implications

> The manuscript is short, so you have space to go into more detail concerning this research's prior
> literature, methods, data, and implications.

The body grew from about 8,100 to about 16,200 words, the reference list from 52 to 70 entries, and
the tables from 7 to 11:

- **Literature.** Section 2 has four subsections (memory systems for LLM agents; scoring and
  forgetting; raw history against constructed memory; comparing memory systems). Recent work in IP&M
  and other IR venues on query expansion, re-ranking and the cost of LLM-based retrieval is cited where
  the results touch it (Sections 4.5.2, 4.6 and 6.2).
- **Methods.** Section 4.1 describes the first stage's design; Section 4.5.2 gives the second
  protocol's arms, the cluster bootstrap (10,000 resamples, seed 42) and the decision rule; Sections
  4.1, 4.5.1 and 6.3 list the departures from the plans and the threats to validity.
- **Data.** Section 4.3, "Data, samples and metric", describes the corpus (sources, sizes, identifier
  collisions), the query sets, the gold labels and their granularity, the canonical sample of 100
  queries per dataset and a resampling check of it.
- **Implications.** Section 6, as described under Comment 4.

## Other changes

- A fact-to-source audit of 60 extracted facts, read by two LLM readers, the second blinded and added
  post hoc (Cohen's kappa 1.00), with a mechanism consistent with it found in Mem0's source code (Section 4.5.2).
- Six configurations timed on one host, with the arm order rotated (Table 11, Section 5.4).
- A diagnosis of the released package's loss against its own core: on these queries, OR matching with
  query expansion off recovered the core's score. It is reported as exploratory because it was chosen
  on these queries (Section 4.5.2).
- A new supplementary file, S5: the itemized erratum to the technical report in S1, from the same audit;
  S2 also carries an erratum to two statements of its Section S5.1.9.
- Corrections found by the source check, among them a permuted LoCoMo category map in the per-category
  table and a re-ranker statement that held for one EverOS search surface only.

Thank you for the guidance.

Sincerely,
The author
