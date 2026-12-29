# Protocol v3: retrieval of supporting turns, nox-mem package vs Mem0, on MemBench

Status: **DRAFT v0 (2026-12-28). Not frozen, not deposited, nothing run.** It becomes binding when it is deposited with an
external timestamp (Zenodo DOI) before the first scored call. Gates: `docs/LICOES-IPM-2026-12-27.md` (G1 below).

## 0. Who is testing what

The author develops nox-mem, one of the two systems. The work answers a rejection (IPM-D-26-10125, 2026-12-27) and is
designed against its Major issues 1, 2, 4 and 6.

## 1. Question

Does the released nox-mem package retrieve the turns that support an answer better than, worse than, or equivalently to
Mem0, with and without Mem0's LLM extraction?

Nothing here is about answer quality, other datasets, Portuguese, production corpora or long histories.

## 2. Data

- **Source.** MemBench (Tan et al., arXiv 2506.21605), Hugging Face `PrestonTan/Membench`, revision
  `dac5304b3d470ffec847e4a6e90b2a7efee93314`, file `data2test/0-10k/FirstAgentDataLowLevel_multiple_0.json`,
  sha256 `230db3d72db4dd75f8dd9d0ff81fdb31171ede0721db6ee4b18a171560beee34`. No noise is added.
- **Licence, as found on 2026-12-28.** The authors' repository shows an MIT badge in its README; no commit ever held a
  LICENSE file; the Hugging Face copy linked from the README has no card. We use the data for evaluation and publish
  ids, scores and code only. No dataset text goes into any public or restricted record.
- **Categories.** The seven factual ones: simple, conditional, comparative, aggregative, post_processing,
  knowledge_update, noisy. `lowlevel_rec` and `RecMultiSession` are excluded: their content derives from third-party
  recommendation datasets with their own terms. The high-level file is not used.
- **Population.** All factual histories not opened during dataset selection: 700 minus those whose question text is in
  `dev-inspected.json` (about 649). Arms N and M0 run on all of them. Arm M1 runs on 200 of them (below).
- **M1 sample.** 200 histories, allocated to the seven categories in proportion to their eligible counts. Inside a category,
  eligible histories are ordered by `sha256("v3|" + category + "|" + tid + "|" + question)` and the first ones taken.
- **Exploration already done (not evidence).** Plain BM25 on opened histories: recall@10 0.60 on this file. The choice
  of dataset, file and categories was made after seeing these numbers on development items only.
- **Unit.** One document per turn (the user message and the agent reply together), identical for both systems. Gold =
  the turns in `target_step_id`. A gate checks that every gold index exists before any search.
- **Clusters.** `tid` identifies the user: histories with the same `tid` share people and places (proper-name overlap
  0.33 against 0.02) but no message. There are 50 clusters.

One document per turn is also the setting in which nox-mem did best in an earlier study on another dataset (BEAM,
2026-12). It is used here because it is the unit Mem0 receives.

## 3. Arms

| Arm | System | Configuration |
|---|---|---|
| N | nox-mem, npm package 3.11.6 | package defaults; one file per turn; one store per history |
| M0 | Mem0, raw turns (`infer=False`) | same embedder as N; BM25 leg proven active by smoke |
| M1 | Mem0 with extraction | same embedder; default extraction model; one `add` per turn |

The Mem0 version, embedder, extraction model and vector store are pinned at freeze and written into every output. The
harness core is not an arm: every statement is about the released package.

**Not included:** Mem0 with its own default embedder. It would answer "Mem0 as documented" at the price of a second
extraction run; see §10.

**M1 attribution.** A memory counts for the turns whose `add` call created or updated it. This is by construction and
does not show that the fact is stated in that turn; see §6.

## 4. Outcomes

- **Primary:** nDCG@10 over turn ids, per question (a turn counted once, at its first position).
- **Secondary (descriptive):** recall@10; nDCG@10 by category.
- A failed or empty search scores 0 and is counted. Write failures are counted from the store, not from the adapter.

## 5. Analysis, fixed here

- **Two primary contrasts**, paired over questions, Holm correction over the two:
  - **M0 − N** on all eligible histories: difference and **equivalence** (two one-sided tests, margin **0.05** nDCG@10,
    90% interval inside ±0.05).
  - **M1 − N** on the 200-history sample: **difference only**. No equivalence, "no difference" or "no cost" claim is made
    for M1: the sample cannot support it.
- **Intervals:** 95%, cluster bootstrap over `tid`, 10,000 resamples, seed 1. An interval that includes zero reads "no
  difference shown", never "equivalent".
- **Power.** Paired-difference SD 0.35 and intra-cluster correlation 0.02, from the published RC5 outputs
  (10.5281/zenodo.25685603). M0 − N, 649 histories: a margin of about 0.045 can be shown with 80% power if the true
  difference is zero (0.051 at a correlation of 0.05). M1 − N, 200 histories: 95% half-width about 0.05, so a true
  difference smaller than that can go unnoticed.
- Everything not listed in this section is exploratory and labelled so.

## 6. Dependence on attribution (conditional)

Run only if the 95% interval of M1 − N lies entirely below zero, to check whether the attribution rule explains the gap.
A blind panel of three LLM families, outside the author's family and the extractor's family, judges whether the text each
of the two arms returned in its top 10 is sufficient to answer, on a random subset of the M1 sample. Rubric, cut-off and
subset size are fixed in an amendment before any judgement; validity is measured against a blind human subset. If the
condition does not hold, the panel is not run and the reason is this rule.

## 7. Cost and latency

Measured by meter, not by rule of thumb; every LLM and embedding call of each system counted. Same host, arms run
sequentially in rotating order, network time recorded apart. Descriptive only. Projection from RC5 (about US$ 0.0036 per
extracted turn): about US$ 90 for M1, about US$ 100 in all. Cap: US$ 130; the run stops for the owner if the pilot projects more.

## 8. Pilot and gates before the first scored call

1. Pilot on 5 development histories (never test): cost per turn, duration, each retrieval leg active (positive BM25
   score in Mem0), effective configuration read back.
2. Step-index gate over all test histories (structure only, no search).
3. All run and analysis code committed and on `main`.
4. This file deposited; DOI and sha256 written below.

## 9. What is deposited after the run

Per-question ids and scores, store hashes, configuration, code, spend and logs. **No dataset text**, so stores are not
deposited: they are kept in two copies with a sha256 manifest. This is a stated departure from the lab rule of
depositing stores.

## 10. Decisions

Owner, 2026-12-28: M0 and N on the whole population, M1 on 200 histories, about US$ 100; no fourth arm (Mem0 with its
own default embedder), which is stated as a limitation; the panel of §6 only under its condition.
Open: whether Codex and Kimi challenge this draft before freeze.

## G1 checklist

| Gate | State |
|---|---|
| Protocol deposited with external timestamp and hash | pending (§8.4) |
| Dev and test separated; test queries unseen by whoever diagnoses | done for dataset selection: `dev-inspected.json` |
| System-under-test manifest resolved at run time | planned (§3) |
| Smoke per baseline with every leg active | pilot (§8.1) |
| All code that runs already on `main` | pending (§8.3) |
| Primary outcome per dataset, margin, power, multiplicity | §4, §5 (one dataset; margin for M0 only) |
| Blind panel for label-based measures | §6, conditional; primary outcome is id-based |
| Ablation arms prove their switch changes output | not applicable: no ablation |
| Cost meter, one host, rotating order, network apart | §7 |
| Credit and quota checked; failures counted from the store | §4, pilot |
| Evidence destination: deposit and two copies | §9 |
| Comparators on the same questions; exclusions by reason | §2, §4 |
