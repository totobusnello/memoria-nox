# Protocol v3: retrieval of supporting turns, nox-mem package vs Mem0, on MemBench

Status: **v1 (2026-12-29), revised after two adversarial reviews of v0 (Codex, Kimi) and one of the deposit package
(Codex, 2026-12-30); text for deposit of 2026-12-30.**
When this text was written, only the pilot on development histories had run (`PILOT.md`); no retained history had been
ingested or scored. Amended on 2026-12-30, before any scored call: descriptive arm B, plain BM25; the pilot spend
counted against the cap; three retained histories excluded (§2, §10). It
becomes binding when it is deposited with an external timestamp (Zenodo DOI) before the first scored call. Gates:
`docs/LICOES-IPM-2026-12-27.md` (G1 below).

## 0. Who is testing what

The author develops nox-mem, one of the two systems. The unit of ingestion, one document per turn, is also the one in
which nox-mem did best in an earlier study by the author (§2). The work answers a rejection (IPM-D-26-10125, 2026-12-27) and is
designed against its Major issues 1, 2, 4 and 6.

## 1. Question

**Confirmatory.** On the retained factual histories of one MemBench file, ingested as one document per turn, is the
released nox-mem package equivalent to Mem0 without LLM extraction, with the same embedding model and dimension (task
settings differ, §3), in mean nDCG@10 of the marked turns, failures counted as zero?

**Exploratory.** What does Mem0 OSS with extraction (the model of §3 and its default embedder), run once, retrieve on a
sample of the same histories?

**Descriptive.** What does plain BM25 retrieve on the same retained histories? No test is attached to it.

Nothing here is about answer quality, other datasets, other ingestion units, Portuguese, production corpora, long
histories, the effect of extraction, or either product in general.

## 2. Data

- **Source:** MemBench (Tan et al., Findings of ACL 2025, doi:10.18653/v1/2025.findings-acl.989; arXiv 2506.21605), Hugging Face `PrestonTan/Membench`, revision
  `dac5304b3d470ffec847e4a6e90b2a7efee93314`, file `data2test/0-10k/FirstAgentDataLowLevel_multiple_0.json`,
  sha256 `230db3d72db4dd75f8dd9d0ff81fdb31171ede0721db6ee4b18a171560beee34`. No noise is added.
- **Licence, as found on 2026-12-28.** The authors' repository shows an MIT badge in its README; no commit ever held a
  LICENSE file; the Hugging Face copy linked from the README has no card. We use the data for evaluation and publish
  ids, scores and code only. No dataset text goes into any public or restricted record.
- **Categories.** The seven factual ones: simple, conditional, comparative, aggregative, post_processing,
  knowledge_update, noisy. `lowlevel_rec` and `RecMultiSession` are excluded: their content derives from third-party
  recommendation datasets with their own terms. The high-level file is not used.
- **Processing by providers.** The text of every retained history is sent to the Google Gemini API: the turns and the
  question for embedding (N and M0), and the turns of each history to `countTokens`, which gives the
  characters-per-token ratio of the meter (§7). For the MN sample, turns and questions are also sent to OpenAI
  (extraction model and embedder). B sends nothing. The pilot did the same with the development histories.
- **Derived fields.** `manifest.json` and `pilot.json` carry facts taken from MemBench (user ids, categories, groups,
  turn counts, gold turn indices, SHA-256 of question texts) and no dataset text. No licence over MemBench is granted
  by this record.
- **Population:** the factual histories of this file that are retained after exclusion (649; `manifest.json`, built by
  `build_manifest.py`). `dev-inspected.json` lists the items opened during dataset selection as positions in the `100k` files. A
  history of this file is excluded when its `(tid, question text)` equals that of an opened item (48 histories), or,
  failing that, when its question text alone equals that of an opened item under any `tid` (3 more: ids 44, 305 and
  517; owner, 2026-12-30). A script applies the rules without anyone reading the items and writes a manifest: per history a stable id (source index), `tid`, category,
  question hash and gold indices; per exclusion the reason and the matching opened item; counts of unique, ambiguous and
  unmatched opened items. The flow 700 to retained is published. The file holds 900 histories, 700 of them in the seven
  categories; 51 of those are excluded by the two rules. Of the 74 opened items, 59 match one history each by
  `(tid, question text)` and 15, the high-level ones, match nothing in this file, as expected.
  What the rules do not guarantee: 216 of the 649 retained histories share their `tid` with an opened item and are
  kept; question texts are compared for exact equality only, so paraphrases are not detected; message lists are
  compared only as whole lists, and only against the histories of this file that match an opened item by `(tid,
  question text)` (no retained history has the list of one of those). The lists of the opened items in the `100k` files
  are not compared, and single messages in common are not checked. No claim extends beyond the 649.
- **Exploratory sample.** 200 retained histories, allocated to the seven categories by largest remainder over their
  retained counts. The size is the largest multiple of 10, up to 200, whose projected total spend (§7) stays within
  US$ 120; the pilot gives 200 (28,271 turns). Inside a category they are ordered by `sha256("v3|" + category + "|" + tid + "|" + question)` and the
  first ones taken. The list is in the manifest.
- **Exploration already done (not evidence).** Plain BM25 on opened histories: recall@10 0.60 on this file. The choice
  of dataset, file and categories was made after seeing these numbers on development items only. They were seen
  before arm B was added and do not come from its implementation.
- **Unit:** one document per turn (the user message and the agent reply together), identical for both systems. Gold =
  the turns in `target_step_id`. A gate checks that every gold index exists before any search.
- **Clusters.** `tid` identifies the user: histories with the same `tid` share people and places (proper-name overlap
  0.33 against 0.02, measured during dataset selection). There are 50 clusters.

One document per turn is also the setting in which nox-mem did best in an earlier study on another dataset (BEAM,
2026-12). It is used here because it is the unit Mem0 receives. That choice may favour nox-mem; every conclusion is
therefore limited to this unit, and its origin is stated with the result.

The dataset is public, so the models used may have seen it. Ingestion never receives the question, choices, answer or
gold indices.

## 3. Arms

| Arm | Name used in every report | Configuration | Histories |
|---|---|---|---|
| N | nox-mem 3.11.6 | npm package defaults; one file per turn; one store per history | all retained |
| M0 | Mem0, no extraction, same embedding model | `infer=False`; `gemini-embedding-001`, 3072 dimensions, no `task_type`; one record per turn; one local Qdrant per history; BM25 leg proven active by smoke | all retained |
| MN | Mem0 OSS with extraction | `infer=True`; `gpt-5.4-mini-2026-03-17`, `is_reasoning_model=True`; default embedder `text-embedding-3-small`, 1536; one local Qdrant per history; one `add` with two messages per turn, from which Mem0 extracts zero or more memories | 200 sample |
| B | BM25 (descriptive) | `rank-bm25` 0.2.2, `BM25Okapi` at its defaults (k1 1.5, b 0.75, epsilon 0.25); no model, no API call | all retained |

The Mem0 version, embedders, extraction model, vector store, `top_k`, threshold, message roles and dependencies are
pinned before the pilot and written into every output; a later change requires a new pilot. The pilot proves, for each
Mem0 arm, that ingestion stores memories and that the legs that arm can have are active: dense and lexical for M0,
because Mem0 2.2.1 with `infer=False` links no entity, so its entity leg is empty by construction; dense, lexical and
entity for MN. N and M0 use the same embedding model and dimension with different task settings: nox-mem sends a
`task_type` (document at ingestion, query at search) and Mem0 sends none. One document per turn describes N, M0 and B;
in MN a memory may count for several turns. The harness core is not an arm: every statement is about the released package.

**Arm B:** the same document per turn, one index per history, 10 results. The library has no tokenizer, so the text is
lower-cased and split into runs of word characters (`\w+`): no stemming, no stopword list. A result is a turn that
shares at least one token with the question (the list is not filled up to 10 with turns that share none); ties go to
the earlier turn. Nothing is tuned, before or after results. B runs in the same rotation as the other arms. It was not
in the pilot; it was checked on synthetic turns only.

**Extraction model of MN.** The default of Mem0 2.2.1, `gpt-5-mini`, was shut down by OpenAI on 2026-12-11
(deprecations page, notice of 2026-06-11; on 2026-12-29 the API answered 404). The listed replacement is
`gpt-6.1-terra`; the owner chose `gpt-5.4-mini` instead. Reason: it is in the same small-model class as the retired default. MN therefore departs from the documented defaults in the extraction model, in the local Qdrant store that
the harness configures and in `is_reasoning_model=True`, and every report of MN names its snapshot and configuration.
The only LLM option set is `is_reasoning_model=True`, which makes Mem0 send
messages and response format only (reasoning effort stays at the model default, `none`).

MN is run once. Extraction is stochastic and three realisations do not fit the budget, so MN is exploratory and the
single realisation is stated in the abstract. MN differs from M0 in both extraction and embedder, so no difference
between them is attributed to either.

**Resume (limitation).** A resume after a crash uses up one attempt (§4). Recovery differs by arm, and a resumed
ingestion may end in a store that differs from an uninterrupted one.

- **N:** a journaled turn that ended with an error, or whose chunks are still in the store, is not repeated; one whose
  chunks are gone is ingested again. The turn in flight is ingested again over whatever it left: nothing is deleted
  first by the harness, and the package replaces chunks by source file.
- **M0 and MN:** a journaled turn is redone if a memory it added is no longer in the store. Before that, every record
  whose payload carries the number of a turn still to be done is deleted. Memories that the interrupted `add` changed
  or deleted are not restored. In MN, Mem0's recent-message context may by then hold that turn's own messages, so its
  extraction can differ.
- **B:** ingestion starts over; no call is made.

**MN attribution.** A memory counts for the turns whose `add` call created or updated it. This is by construction and
does not show that the fact is stated in that turn. The `ADD` and `UPDATE` events are the only source: there is no
fallback to what the search result says about itself. A returned memory with neither event counts for no turn, keeps its
position in the ranking and is counted per question (`results_without_provenance`) and reported. Attribution by events
applies to MN only: a result of N, M0 or B counts for the turn the store itself gives it.

## 4. Outcomes

- **Primary:** nDCG@10 against the turns marked in `target_step_id` ("retrieval of marked turns"), per question.
  Binary gain; ideal DCG over `min(|gold|, 10)`. Each system is asked for 10 results. A result carrying several turn ids
  is expanded in ascending turn order at its rank; repeated turns count at their first position; the list is then cut at
  10 and not refilled. An MN memory without provenance (§3) occupies one position of that list with no turn: it gains
  nothing and the results below it do not move up.
- **Secondary (descriptive):** recall@10; nDCG@10 by category; MN; B.
- A search that fails or returns nothing after two retries scores 0 and is counted; so does a history whose ingestion is
  incomplete. A sensitivity table repeats the analysis without technical failures; it never replaces the primary one. A
  question with no gold index is removed by the gate of §8 and counted. Write failures are counted from the store.
- **Technical failure**, for the sensitivity table: ingestion incomplete, empty store, adapter that fails after its two
  retries, search that fails, and search that returns nothing after its retries. The last one includes a question that
  shares no token with any turn in arm B.
- **Arm B** searches locally, once: it has no provider call to retry. A question that shares no token with any turn
  returns nothing and scores 0 by the rule of the arm (§3).
- **Attempts.** Ingestion and search of a unit have three attempts each, counted when the adapter is started. A crash, a
  reboot or a stop by signal during a step therefore uses one up. After three, the step is not run again: the unit has
  an adapter failure and scores 0. An output counts only if its adapter ended with exit code 0 and it decodes into the
  expected fields; otherwise the attempt failed and the output is set aside and never scored.
- A unit whose ingestion is incomplete or left an empty store already scores 0 and is not searched.
- **recall@10** is the number of marked turns in the top 10 divided by all distinct marked turns (not capped at 10).
- **Stop rule.** The job stops for the owner after 3 units (one history, one arm) in a row fail in a way other than
  "returns nothing", so that a provider outage does not zero the rest of the run. It does not change scoring: units
  already recorded stay scored 0, and the run can be resumed, which restarts the count.

## 5. Analysis, fixed here

- **One confirmatory test:** equivalence of M0 and N on all retained histories, by two one-sided tests at 5% each, margin
  **0.05** nDCG@10 (equivalent if the 90% interval of the paired mean difference M0 − N lies inside ±0.05). The
  conclusion is about that mean difference in nDCG@10 of the marked turns, failures counted as zero. No multiplicity
  correction: there is one test.
- **Margin.** A mean difference of 0.05 is, for example, what one question in twenty losing a turn ranked first would
  produce, with no compensating gains. It is an illustration, not a bound on lost evidence: a marked turn lost from a
  lower rank costs less than 1.0, and gains on other questions offset losses. (Margin approved by the owner on
  2026-12-29, before any scored call; kept, with this corrected justification, on 2026-12-30.)
- **Estimand and intervals:** mean per question; paired cluster bootstrap over `tid`, percentile interval, 10,000
  resamples, seed 1. The 95% interval of the difference is also reported. If equivalence is not shown the reading is
  "equivalence not shown", plus the direction only when the 95% interval excludes zero.
- **MN** is reported as MN − N on the 200 sample with its 95% interval, labelled exploratory. No equivalence, difference
  or cost claim is made from it.
- **Power.** A normal approximation with parameters from other datasets, not from MemBench: paired-difference SD 0.35 and
  intra-cluster correlation 0.02, taken from the RC5 outputs (10.5281/zenodo.25685603). With 649 histories in 50
  clusters: 90% if the true difference is zero and 62% if it is 0.02 (at a correlation of 0.05: 78% and 52%). The
  result may be inconclusive and is then reported as such.
- **Sensitivity and B.** For B, "returns nothing" is the rule of the arm, so dropping those pairs from a comparison with
  B conditions it on lexical coverage; those rows of the sensitivity table are labelled so.
- **B** is descriptive. N − B and M0 − B are reported on all retained histories, each with its 95% interval (same
  bootstrap). There is no test and no claim of equivalence or superiority from either.
- **Only a complete run is tested.** The analyser reports nothing unless the last job that started ended with exit code
  0. A run that was killed, stopped or reached the cap, at the last unit included, is aborted: it is scored and listed
  (§9) with its exit code, and no test is computed from it.
- The analyser and scorer, with synthetic fixtures for the cases in §4, are on `main` before deposit, and their hashes
  are recorded with it.
- Everything not listed in this section is exploratory and labelled so.

## 6. Removed

v0 had a conditional LLM panel on attribution. It was removed: it would run only after seeing a result and measures a
different thing (sufficiency of text) from the primary outcome.

## 7. Cost and latency

Measured by meter, not by rule of thumb; every LLM and embedding call of each system counted. Same host, arms run
sequentially in rotating order, network time recorded apart. Descriptive only. Cap: US$ 130, retries included. The run
does not start when the pilot's projected total (`pilot/pilot.json`) plus `--prior-usd` is above the cap, and stops for
the owner when the spend reaches it.

**Rotating order.** The arm list (N, M0, MN, B, without MN outside the sample) is rotated cyclically by the rank of the
history among those with the same set of arms, so each arm of a set goes first about equally often.

**What the cap counts.** The metered spend of the full run's work directory, plus a request left unanswered by a crash
at a bound: one input token per byte of the request and, for the LLM, the model's maximum output (128,000 tokens; the
request sets no limit), at list price. A request identifier that appears twice keeps both requests. Spend outside it, the pilot included (about US$ 1.6), counts only if passed with
`--prior-usd`.

**Pilot spend (owner, 2026-12-30).** The pilot spend counts against the US$ 130 cap: the run is started with
`--cap 130 --prior-usd 1.63`. The value is the sum of the three amounts in `PILOT.md` (US$ 1.593 for the pilot run,
about US$ 0.010 for the MN smoke run and US$ 0.0215 for the earlier N and M0 run; 1.6245), rounded up. The driver does
not set it by default.

**Fixed at the first start.** The cap (above 0, at most US$ 130) and `--prior-usd` (0 or more) cannot be changed by a
resume. Ingestion and search both receive what is left of the cap, and the spend is checked before every step and after
every unit, the last one included, so it passes the cap by at most the operation in flight. A run that reached the cap
never ends as complete (exit code 3) and is not resumed.

Projection from the pilot (741 turns, list prices of 2026-12-29: US$ 0.75 input, US$ 0.075 cached input, US$ 4.50
output per million tokens):

| Arm | Turns | US$ | Ingestion, sequential |
|---|---|---|---|
| N | 91,772 | 1.32 | 10.1 h |
| M0 | 91,772 | 1.32 | 10.2 h |
| MN (N = 200) | 28,271 | 59.97 | 17.0 h |
| B | 91,772 | 0 | not measured in the pilot; local computation |
| **Total** | | **62.61** | **37.3 h** |

The table applies the per-turn costs of the pilot to the 649 retained histories. `pilot.json` keeps the projection made
over the 652 of that day (US$ 62.72); it is the one the driver compares with the cap, and it is the higher of the two.

No turn was retried and no provider call failed in the pilot, so the projection carries no retry surcharge; the
US$ 57 between it and US$ 120 absorbs retries. It assumes prompt caching as measured (79% of MN input tokens). Without
any caching MN would be about US$ 190; the total passes US$ 120 below roughly 44% cached. The cap rule above applies.

## 8. Pilot and gates before the first scored call

1. Manifest built (§2) and reproducible from the pinned files.
2. Pilot on 5 development histories (never test), short and long: cost per turn over the planned turns, duration, legs
   active, effective configuration read back. Pilot scores are exploratory and recorded as such.
3. Step-index gate over all retained histories (structure only, no search).
4. All run, scoring and analysis code committed and on `main`.
5. This file deposited and published. Before the first processing of a retained history (`countTokens` included), the
   owner resolves the DOI of the version, checks the sha256 of the downloaded files and records in UTC that they were
   public (`RUNBOOK.md`). `DEPOSIT.json`, a separate file, holds the DOI, the date, the sha256 of this file and the sha256
   of the manifest, the requirements, the pilot record and every file of run, scoring, analysis and scoring fixtures.
   The driver refuses to start without it or with different files; the owner checks that the DOI resolves and that its
   timestamp precedes the run. Any later change is a new external version: a `DEPOSIT.json` with its own DOI and date,
   `supersedes` (the DOI it replaces), `label` (`before results` or `after results`) and the hashes of every file. No
   option skips this. A resume accepts a changed driver only with such a version (protocol, manifest, cap, adapters and
   scoring code cannot change in a work directory); a scorer or analyser changed after the run started is accepted only
   with one. Every version used is recorded in the output.
6. The effective configuration of each Mem0 arm is read back on an empty store before the first ingestion, and that of
   every step after it (N included), and compared with the pilot's; a difference stops the run, and so does a missing or
   an extra field. Three values depend on the data: `entity_records` (any value), `embedding_dims` (empty only when
   nothing was embedded) and N's `switches` (absent only when the search failed). B has no pilot record.

## 9. What is deposited after the run

Per question and arm: the ranked turn ids, gold ids and score; MN memory-to-turn provenance; failure flags; effective
configuration; the time of each search; the characters-per-token ratio of each history; every metered provider call,
those of units left unfinished included; sanitised logs; hash manifests; the sources of the run, scorer and analyser. An error is deposited as its
type name only, never its message. Scorer and analyser refuse a manifest other than the one the run started with. This is enough to recompute every table of outcomes, cost and time from the recorded values. Costs are list price
times metered tokens (estimated from characters for Gemini), not a billing reading. No dataset text is deposited,
so stores are not deposited: they are kept in two copies with a sha256 manifest. This is a stated departure from the lab
rule of depositing stores. Aborted runs are listed with their exit code. The confirmatory work directory is fixed before the
run (`runs/full`); any other directory in which a retained history was processed is listed with the results, and every
attempt is in `runs.json`.

The author develops nox-mem, builds the adapters and runs the analysis; no independent party re-runs it. This is stated
as a limitation. The package is installed in a clean environment with the tarball integrity and lockfile recorded, and
adapters are not changed after the first scored call.

## 10. Decisions

- Owner, 2026-12-28: about US$ 100; MemBench only; no second dataset.
- Owner, 2026-12-30, before any scored call: add plain BM25 as descriptive arm B. Motivation: QMemBench (Shen et al.,
  arXiv:2612.33267), where a plain RAG baseline is competitive with dedicated memory systems (highest slot F1; Mem0
  higher on parameter F1 and weighted slot score). That is another task (e-commerce preference memory) and its
  baseline is not this BM25. The fourth arm ruled out on 2026-12-28 was a different one, Mem0 with its own embedder.
- Owner, 2026-12-29, after the Codex and Kimi reviews: one confirmatory test (M0 against N); the extraction arm becomes
  Mem0 with its own extraction, exploratory.
- Owner, 2026-12-29: margin of 0.05 nDCG@10 approved with the criterion of §5.
- Owner, 2026-12-29: measure `gpt-5.4-mini` for MN on the five development histories (under US$ 2) and set the MN
  sample from the measured cost. Result: N = 200, the sample already in `manifest.json` (§2, §7).
- Owner, 2026-12-30, before any scored call: the pilot spend counts against the US$ 130 cap (`--prior-usd 1.63`, §7).
- Owner, 2026-12-30, before any scored call, after the review of the deposit package: exclude the three retained
  histories whose question text equals that of an opened item (§2); keep the 0.05 margin with the corrected
  justification (§5); deposit the text under CC BY 4.0 and the code under MIT with its notice.

## G1 checklist

| Gate | State |
|---|---|
| Protocol deposited with external timestamp and hash | pending (§8.5) |
| Dev and test separated; test queries unseen by whoever diagnoses | done within the limits of §2: `manifest.json` (51 excluded); no retained question text equals that of an opened item; 216 retained histories share a `tid` with one; paraphrases not checked |
| System-under-test manifest resolved at run time | done in the pilot (§3, `pilot/pilot.json`); MN model `gpt-5.4-mini-2026-03-17` |
| Smoke per baseline with every leg active | done: pilot, 3 arms x 5 development histories |
| All code that runs already on `main` | done: #839 and the pull request that carries this text (§8.4) |
| Primary outcome per dataset, margin, power, multiplicity | §4, §5 (one test) |
| Blind panel for label-based measures | not used: the outcome is defined as retrieval of marked turns |
| Ablation arms prove their switch changes output | not applicable: no ablation |
| Cost meter, one host, rotating order, network apart | done in the pilot; projection US$ 62.61, MN sample 200 (§7) |
| Credit and quota checked; failures counted from the store | pilot: 0 failed calls, stores counted; account credit and quota for the full run not checked |
| Evidence destination: deposit and two copies | §9 |
| Comparators on the same questions; exclusions by reason | §2, §4 |
