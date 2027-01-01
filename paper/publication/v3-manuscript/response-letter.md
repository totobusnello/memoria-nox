# Response to the review of IPM-D-26-10125

**Status: draft.** The points and the design answers were written before any result of the new study was read; what the
run showed was added afterwards. The decision letter is peer-review
correspondence and is not in the repository. Every point below is a short paraphrase in the author's words, not the
reviewers' text. The letter allows a substantially revised version to be sent as a new submission that cites the
reference number and explains what was and was not changed. If the work goes to another venue, this file is an internal
checklist and is not sent (see `OPEN.md`). Section numbers refer to `manuscript.md`.

States used: **Answered** (by the design or the text), **Partly**, **Removed** (the
material is no longer in the article, which does not answer the criticism of it), **Not answered**.

---

Dear Editor,

This is a new study rather than a revision of manuscript IPM-D-26-10125. It asks one question of one released package,
on a dataset the earlier manuscript did not use. Below we say, for each point of the review, what changed, what did not,
and what is still to be done. A large part of the criticism concerns material the new article drops.

## Part 1. Major issues

### Major 1. Pooled contrasts could not support "no overall difference"

- **Point:** opposite effects on two datasets were averaged with weights set by benchmark size; there was no
  equivalence margin, power analysis or multiplicity control.
- **What the study does:** one dataset file, no pooling. One confirmatory test: equivalence by two one-sided tests with a
  margin of 0.05 fixed before the run, cluster bootstrap over users, a power statement, and fixed wording for each
  outcome (Sections 4 and 4.1). All other contrasts are labelled exploratory or descriptive.
- **State:** Answered for the new claim. The two-dataset result itself is removed.
- **Still to do:** nothing further for the test. Result (Section 5.1): M0 − N was −0.0293 (90% interval [−0.0418,
  −0.0167]; 95% interval [−0.0440, −0.0141]), equivalent within 0.05. The 95% interval excludes zero and no direction is
  claimed. The margin is the author's judgement, not validated against an effect on users; it is smaller than the observed
  N − B and larger than M0 − B (Section 4). The power figures used variance and cluster correlation from other data.

### Major 2. The scored package was not the released, corrected system

- **Point:** the package scored had a defect diagnosed on the evaluation queries; the corrected release was not scored;
  core and package ran on different machines; a reader could not tell which system a claim was about.
- **What the study does:** the only nox-mem system is package 3.11.6 from npm, a release later than the corrected one
  the review asked for, with integrity and lockfile recorded and configuration read back (Sections 3.2 and 3.7). The
  harness core is not used. The data are not the queries of the diagnosis (Sections 1 and 3.1). Arms run on one host
  (Section 3.5).
- **State:** Answered, within limits: 216 retained histories share a user id with an item opened during dataset
  selection, and paraphrases are not checked (Section 3.1).
- **Still to do:** nothing further for this point. All arms ran on one host; the differences from the protocol's text are listed in Section 3.8; one nox-mem search was answered by its lexical leg alone after an embedding request got no response (3.8).

### Major 3. First-stage tables that did not describe the released systems

- **Point:** earlier rows of Mem0 and nox-mem were not run as the systems ship; EverOS ranked first although it depends
  on a re-ranker.
- **What the study does:** none of those tables or rankings is in the article. In the new arms, M0 runs Mem0 with its
  lexical and dense legs shown active, and MN keeps Mem0's extraction pipeline and default embedder, except for the extraction model, the local store and one option
  (Section 3.2).
- **State:** Removed. EverOS was not run with and without its re-ranker, and the comparison covers two memory products, with plain BM25 as a descriptive baseline. M0 uses `infer=False`, which is not Mem0's default; MN changes the extraction model, the store and one option.
- **Still to do:** nothing planned for the removed comparisons.

### Major 4. Pre-specification could not be verified

- **Point:** no external timestamp, withheld links, outputs outside any archive, and post-hoc analyses supporting main
  results.
- **What the study does:** protocol, code and test manifest were deposited with a DOI before any retained history was
  processed (Section 3). Analyses are labelled by when they were defined, PRE (in the deposited protocol) or POST (after the run) (Section 4). The title says "deposited protocol" and
  does not say "pre-specified". Links are in the Data and code availability statement.
- **State:** Answered for the protocol; Partly for the outputs, which are not yet deposited. The dataset was chosen after
  BM25 runs on development items (Section 3.1).
- **Still to do:** deposit the per-question outputs and add the DOI. For the earlier study, an evidence package was
  published after the decision (doi:10.5281/zenodo.25685603); a later deposit does not show when that protocol was
  frozen.

### Major 5. Fact-to-source audit too small and dependent on LLM readers

- **Point:** selected sample, non-blind LLM readers, no human labels, an untested mechanism, and an abstract stronger
  than the text.
- **What the study does:** there is no audit and no claim about misattribution. The outcome uses the turns the benchmark
  marks. In MN, a memory counts for the turn that created or updated it, by construction (Section 3.2).
- **State:** Removed. Nothing here shows whether an extracted memory is faithful to its source (Section 7). No human
  labels were added and the mechanism was not tested.
- **Still to do:** nothing for this article; a claim about faithfulness would need a new study with blind human labels.

### Major 6. Cost and latency mixed factors that differ between arms

- **Point:** an estimated rather than measured cost, unstated price, uncounted model calls of nox-mem, different
  embedders and hosts, network time not separated, and Mem0 on a local store beyond its advised size.
- **What the study does:** every LLM and embedding call of the tested configuration is metered on one host, arms run
  sequentially in rotating order, the time spent in provider HTTP requests is recorded apart, and N and M0 use the same embedding model (Section
  3.5). Cost and time are descriptive.
- **State:** Partly. Costs are list price times metered tokens, with Gemini tokens estimated from characters. Mem0 runs
  on local Qdrant, one store per history, and was not repeated on a Qdrant server. MN differs from the others in embedder
  and provider. Production jobs of nox-mem (scheduled extraction, compaction) are not part of the tested path and are not
  counted.
- **Still to do:** nothing further for reporting. Section 5.7 gives the measured values and the price per million tokens,
  and states that the nox-mem figure excludes production jobs. Gemini tokens remain an estimate.

### Major 7. The ablation could not answer which components produce gains

- **Point:** a synthetic set that favoured the boosts, unversioned results, an inert component and an underpowered
  severity test.
- **What the study does:** there is no ablation and no component claim. The research objectives were rewritten (Section
  1.1); plain BM25 is a descriptive arm and does not isolate any component.
- **State:** Removed. The question was not answered; no ablation on a public set with several seeds was run.
- **Still to do:** nothing for this article.

### Major 8. EverMemBench and LongMemEval were not matched comparisons

- **Point:** a comparator taken from a published table, lost per-question files, many excluded questions, and unfavourable
  results left out of the abstract.
- **What the study does:** both evaluations are dropped. Within each contrast the arms answer the same retrieval
  questions (MN on its pre-specified sample of 200); the evaluation generates no answers and uses no judge (MN uses a model
  at ingestion). Failures score zero and are counted, and a sensitivity analysis drops them (Sections 3.4 and 5.6).
- **State:** Removed for the two evaluations; Answered for the matched-comparison requirement within the new study. No
  statement about answer quality is made, and the earlier multi-hop weakness was not re-examined.
- **Still to do:** deposit the per-question files. In this run no unit was scored zero for a technical failure in any arm
  (Sections 5 and 5.2).

## Part 2. Minor issues

| # | Point (paraphrased) | What the study does (section) | State | Still to do |
|---|---|---|---|---|
| 1 | Figure and text disagreed on the file-watcher timing | No figure; the watcher is not part of the tested path (3.2) | Removed | A figure added later must match version 3.11.6 |
| 2 | Wrong volume and pages for BM25; one malformed DOI; copied references not verified | BM25 entry corrected to FnTIR 3(4):333-389 from the article's own PDF; LoCoMo now cites the ACL 2024 version; the work with the malformed DOI is not cited (`references.md`) | Answered for the current list | Re-check any reference added later at its primary source; some entries were checked only against publisher-deposited metadata |
| 3 | Abstract left out unfavourable results | Abstract states the unit's origin, the author's interest, and that BM25 scored above nox-mem in three of seven categories and Mem0 without extraction in one (Abstract) | Answered | Keep at any shortening of the abstract |
| 4 | One system called by two names; vendor figures for another surface | System not discussed | Removed | — |
| 5 | A "no study compares" claim without a described search | No such claim; related work is short (2) | Removed | No systematic literature search has been done |
| 6 | "No LLM on the indexing path" and traceability claimed too broadly | Neither claim is made; statements refer to the tested package and configuration (3.2) | Removed | — |
| 7 | No sensitivity analysis of hand-set salience weights | No salience claim; the package runs with its defaults (3.2) | Not answered | A sensitivity analysis would be a separate study |
| 8 | Adapter code committed after runs; silent ingestion failures; one ingestion per arm | Code deposited before the run; write failures counted from per-turn records and turns without a record from the store (3.8), three attempts, stop rule (3.4, 3.7) | Partly: MN is still ingested once | The number of documents affected in the earlier run is not reported here. In this run no unit failed and no write failure was counted; 1,014 of 28,271 turns have no MN memory record tagged with their turn id |
| 9 | Duplicate identifiers meant the systems did not index the same corpus | One store per history and the same input turns for every arm; N, M0 and B store one document per turn, MN stores extracted memories. Gold indices checked before search, missing turns counted from the store (3.1, 3.4) | Partly: no separate check for identical texts within a history | No turn lacked a record in N, M0 or B (5.2); the duplicates of the earlier corpus are not re-scored |
| 10 | Conclusions on extraction wider than one configuration | No conclusion about the effect of extraction; MN is exploratory and its configuration is listed (1.1, 3.2, 4.1) | Answered | Keep the Discussion within this |
| 11 | "Single file" presented without the external embedding dependency | The dependency is stated in the Abstract, Introduction and arm table | Answered | — |
| 12 | No version for nox-mem in a table | Versions of both systems given (Abstract, 3.2) | Answered | — |
| 13 | Interval method and resampling unit not stated | Paired cluster bootstrap over users, resamples and seed stated (4) | Answered | — |
| 14 | Signed differences without paired intervals | Every contrast table carries a 95% interval (5) | Answered by design | Give no signed cost or time difference as a finding |
| 15 | Tail percentiles from few distinct queries | Any percentile is reported with its number of distinct queries (3.5) | Answered | Done: Section 5.7 gives searches and distinct queries beside each percentile |
| 16 | Competing-interest statement should name the author as developer of the package; audit not independent of the authoring tool; links withheld | Statement says so; AI use declared; DOI and repository links given; no LLM labels are used (declarations, Data availability) | Answered | No independent party re-runs the study (3.7); update the AI declaration at submission |

## Part 3. What the new study does not try to answer

- Whether either system produces better answers.
- Comparisons with Zep, EverOS, Letta, MemOS or agentmemory.
- The effect of LLM extraction on retrieval.
- The contribution of nox-mem's ranking components, salience weights or shadow gate.
- Long histories, other languages, production corpora.

Sincerely,
The author
