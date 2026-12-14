---
title: "Ingestion unit and search settings in three retrieval studies of one memory system"
author: "Luiz Antonio Busnello"
---

Status: working draft, not deposited, not peer reviewed. A data note, dated: the three studies ran between
2026-12-05 and 2026-12-12 on the nox-mem package (versions 3.11.3, 3.11.5 and 3.11.6). Every decimal number and
percentage below has an entry in `PROVENANCE.json`, with the versioned file, a string to find in it, and a commit
on `main`; a gate checks each one.

## Abstract

nox-mem is a memory package for software agents that stores text in SQLite and retrieves it with a hybrid search
(a lexical leg, a dense leg, reciprocal rank fusion and a deduplication step). We report three retrieval studies
of it, run in one week, that changed two kinds of thing: the unit of text written at ingestion (a whole session, a
turn, a message, a block of messages) and the search settings. None of the studies identifies which kind of change
causes a difference. (1) A pre-registered comparison on the 500 questions of LongMemEval_S found nox-mem 3.11.3
slightly below Mem0 2.0.10 storing raw turns (`infer=False`, hybrid) in session-view nDCG@10: −0.0150 [−0.0288;
−0.0013], inside the practical-importance threshold of 0.03 fixed in advance; without the abstention questions the
interval, −0.0182 [−0.0323; −0.0042], crosses −0.03. These questions had been used to choose 3.11.3. (2) An
exploratory diagnosis on the same 500 questions found that the dense list entering nox-mem's fusion, scored alone,
ranked the evidence above Mem0 raw turns (+0.0215 [+0.0057; +0.0376]); that lowering the fusion constant to 10
raised the score by +0.0318 [+0.0235; +0.0410]; and that writing one file per turn raised an exact scan of the
vectors by +0.0151 [+0.0061; +0.0247] over the same scan on session chunks. (3) A pre-registered test on 83 BEAM
conversations not used to choose 3.11.3 compared a bundle chosen from study 2, one file per message with two
fusion switches (C-k10), against the defaults with one file per block (B). C-k10 delivered more annotated
evidence inside a 4,000-character context: EC@4k +0.2601 [0.2407; 0.2797]. That is the confirmed result, and it
does not say which part of the bundle carries the difference. Exploratory arms on the same stores, without a
decision rule, are consistent with the unit carrying most of it: one file per message with default search was
+0.2563 [0.2370; 0.2756] above B and not distinguishable from the bundle, while the switches added +0.0305
[0.0230; 0.0382] on block files. These contrasts are not a split of +0.2601. None of the three studies measures
answer quality, agent behaviour or the production corpus; a separate diagnostic of the production notes found the
BEAM mechanism there only in part.

## 1. The system and the question

nox-mem ingests text files. Its chunker splits each file at Markdown headings and paragraph boundaries and packs
chunks up to 4,000 characters; each chunk is indexed by SQLite FTS5 and embedded with `gemini-embedding-001`
(3,072 dimensions) into a `sqlite-vec` table. A search runs a lexical leg and a dense leg, fuses their lists by
reciprocal rank fusion (RRF [4], k = 60, equal weights) keyed by `source_file` and the first 50 characters of the
chunk, cuts the fused list and removes near-duplicates in four layers.

By *ingestion unit* we mean what the caller writes as one file before the chunker runs: one conversation session,
one turn, one message, or one block of messages. Changing it changes chunk length and composition, what counts as
one file for fusion and deduplication, and which texts are embedded together. A unit effect in this note is
therefore an effect of representation, not of chunk boundaries alone. By *search settings* we mean the legs, the
RRF constant and weights, the fusion key, the lexical candidate cap and the deduplication layers.

The question is descriptive: in each study, which changes of either kind were tested, and by how much the scores
moved. None of the studies was designed to identify which kind of change causes a difference, within a study or
across them, and their outcomes differ (section 5).

## 2. Study 1: LongMemEval_S, nox-mem 3.11.3 against Mem0 raw turns (pre-registered)

Source: `eval/q4-comparison/lme-s/PROTOCOL.md` (v2.2, frozen on `main` on 2026-12-05 before the first scored call,
no amendments) and `RESULTS.md` in the same directory.

*Design.* The study used the 500 questions of LongMemEval_S [1], with one isolated store per question holding that
question's sessions (median 48) and one search per question and arm at maximum depth, scored by binary nDCG@10 in
the session view (each returned unit mapped to its session, first occurrence kept). The primary contrast is nox-mem 3.11.3
(released package, its own ingest of one file per session, default search) minus Mem0 2.0.10 [2] storing one
memory per turn without fact extraction, with BM25 and dense legs (M0). Intervals are paired bootstrap over
questions (10,000 resamples, 95%). A difference is "practically important" only if the whole interval lies beyond
±0.03 (PROTOCOL §5). The departures from each package's defaults are listed in PROTOCOL §3: Mem0 with the Gemini
embedder, `threshold=0.0`, `infer=False`, `top_k` equal to the store size and no spaCy; nox-mem with the knowledge
graph off, `trackAccess=false` and a limit equal to the store size.

The nox-mem arm is the released package. It is not N-core, the harness adapter behind the numbers of the
project's first paper, which cuts every unit at 2,000 characters by design (PROTOCOL §3).

*Blind input (PROTOCOL §2).* The data file carries two perfect gold labels: all 948 evidence sessions have an id
beginning with `answer_` and at least one turn with the key `has_answer`, and none of the 22,906 distractor
sessions has either. The repository's earlier loader wrote the session id into the indexed text. Earlier scores on
these questions (the rc5 runs) used the oracle split, which holds only evidence sessions; on the S split, with
distractors, an arm could have ranked by the label. The study therefore built each arm's input by allow-list (date,
role and content only), under opaque seeded keys in permuted order, and kept the gold and the reverse map in a
scorer table that no arm reads.

*Result.* nox-mem 3.11.3 scored 0.9119 and M0 0.9269, a difference of −0.0150 [−0.0288; −0.0013]: lower, and
inside the practical-importance threshold. Without the abstention questions (470 remain) the difference was
−0.0182 [−0.0323; −0.0042], an interval that crosses −0.03: lower, of uncertain practical importance. Hit@10 was
0.992 against 0.990; for Hit@10 and Recall@10 no difference was shown, which does not establish equivalence. The
gap lies in the order inside the first ten sessions, and in the native view (the first ten units, without
collapsing to sessions) the sign reverses without excluding zero: +0.0115 [−0.0034; +0.0267]. An exploratory arm
with Mem0's lexical leg switched off (M0-off) had the highest mean, 0.9612; M0 − M0-off was −0.0344 [−0.0490;
−0.0205].

*Other exploratory contrasts (unadjusted).* Against the previous release, 3.11.3 − 3.11.2 was +0.0324 [+0.0153;
+0.0496]. Against N-core it was −0.0017 [−0.0166; +0.0137] in the session view, no difference shown, and −0.0237
[−0.0390; −0.0079] in the native view. Against plain lexical search over whole sessions (B-sess), 3.11.3 was
+0.0122 [−0.0019; +0.0268], no difference shown, and M0 was +0.0272 [+0.0155; +0.0389].

*Bound.* Confirmatory for this population, with a post-selection caveat the protocol states in §1: version 3.11.3
was chosen after scoring the same 500 questions on the oracle split, so the interval is conditional on that choice
and says nothing about new questions. It compares two complete retrieval configurations and, by its own §8, cannot
say which component causes the difference, nor compare nox-mem with Mem0 as a product.

## 3. Study 2: where nox-mem lost rank on the same 500 questions (exploratory)

Source: `eval/q4-comparison/leg-ablation/PROTOCOL.md` (v2.1, frozen on 2026-12-08, Amendment 1 of 2026-12-09 in
§12), `STAGE0.md` and `STAGE-D.md`.

*Design.* On disposable copies of the closed nox-mem stores of study 1, with the recorded query vectors replayed
offline, one factor at a time was changed and the same score recomputed. The package was 3.11.5; its defaults
reproduced the 3.11.3 lists of study 1 for 500 of 500 questions (arm A0). A unit arm (U1) re-ingested every question with one
file per turn (246,595 turn files, 247,697 chunks). Every result here is exploratory and post-selection: the
protocol declares that no result is a claim about new questions and that marginal changes are not shares of any gap.

| arm (session-view nDCG@10) | mean | minus A0 [95% CI] |
|---|---|---|
| A0: defaults, one file per session | 0.9119 | |
| dense list as it enters fusion, scored alone | 0.9483 | +0.0365 [+0.0222; +0.0510] |
| lexical list as it enters fusion, scored alone | 0.8853 | −0.0266 [−0.0415; −0.0121] |
| dense list alone, passed through A0's fusion, cut and dedupe | 0.8761 | −0.0358 [−0.0529; −0.0186] |
| RRF with k = 10, recomputed from A0's leg lists | 0.9437 | +0.0318 [+0.0235; +0.0410] |
| every deduplication layer skipped | 0.9119 | 0 on every question |

*What the legs do.* The dense list that enters fusion ranked the evidence above M0 (+0.0215 [+0.0057; +0.0376])
and below M0-off (−0.0129 [−0.0225; −0.0036]). Separately, the traces show where A0 excluded evidence sessions:
of the 948, A0 left 51 outside the first ten, and all 51 were already outside in the fused order, before any cut
or deduplication; for 46 of them at least one leg had the session in its own top ten, and for 5 neither leg did.
This describes exclusion, not the gap against M0, which lies in the order inside the first ten (section 2).
Skipping the deduplication layers changed no session-view score.

*What the fusion does.* Passing the dense list alone through A0's fusion lowered it by 0.0722 in means. The
fusion key merges two chunks of one file that share their first 50 characters and gives the merged key two RRF
terms; such collisions occurred in 389 questions, and in 118 of the 130 questions where the fused dense list's
first session differed from the dense list's, its top unit was a merged key. This is a reading of the code on
these stores, not a measured causal effect. Lowering the RRF constant to 10 raised the score by 0.0318.

*What the unit does.* With one file per turn, an exact scan of the stored vectors (U1-raw) scored 0.9634, which
is +0.0151 [+0.0061; +0.0247] over the same scan on the session-file chunks. Against M0-off it was +0.0022
[−0.0034; +0.0080]: no difference shown, which does not establish equivalence. The package's own hybrid search on
the turn stores failed for 128 of the 500 questions: at maximum depth it asks the `sqlite-vec` index for 8n
neighbours, the index refuses k above 4,096, and in the 128 stores with more than 512 chunks the dense leg fell
back to lexical search with only a warning on stderr. Amendment 1, written before any turn-store score was
computed or read, kept those 128 as technical failures, scored zero, and computed U1-raw by exact scan for all 500.
With the failures scored zero, the turn stores' hybrid search was −0.2198 [−0.2590; −0.1810] against A0 over all
500 questions; that figure reflects the failures, not the unit (STAGE-D). On the 372 questions where the hybrid
search ran normally, it was +0.0220 [+0.0062; +0.0374] above A0. The package limit was fixed in 3.11.6.

*Bound.* Exploratory, one run, unadjusted intervals, on the questions used to choose and to measure 3.11.3. The
contrasts against M0-off do not identify the session unit as the cause of a gap with Mem0's dense leg: text
preparation, task type, candidate limits and filters differ between the two packages and were not varied
(STAGE-D). The study does not show that any change improves retrieval on other questions, and it does not explain
the difference between nox-mem and Mem0.

## 4. Study 3: a pre-registered transfer test on BEAM conversations

Source: `eval/q4-comparison/confirm-beam/PROTOCOL.md` (v2.1, frozen on 2026-12-10, with Amendment 1 of the same
day) and `RESULTS.md`; per-question scores in `results-full/`.

*Design.* BEAM [3] is a set of LLM-generated English conversations about coding, mathematics and writing, with
probing questions annotated with the ids of their evidence messages. An independence audit against the rc5 data
and LongMemEval_S (PROTOCOL §2), done before the smoke run, and the removal of the smoke conversations left 83
conversations (splits 100K, 500K and 1M) and 1,443 questions;
one store per conversation and unit, nox-mem 3.11.6, `limit = 10`. The primary contrast, fixed in advance, is a
bundle: one file per message, `NOX_RRF_K=10` and `NOX_FUSION_KEY=id` (C-k10), against the defaults with one file
per block of messages (B). The bundle was chosen from the diagnosis of study 2 (PROTOCOL §0), so the population is
independent of the LongMemEval_S choices and the configuration is not. The outcome, EC@4k (PROTOCOL §4), is the
mean share of each evidence message's characters that falls inside the first 4,000 characters of returned text,
credited only through a character-level origin map. The interval is a cluster bootstrap by conversation,
stratified by split (PROTOCOL §5); the threshold of practical importance is 0.03. Three further arms were declared
exploratory in the protocol, without a decision rule: one file per message with default search (C-default), one
file per block with the two switches (B-k10id) and a dense-only variant (C-dense).

*Primary result.* B scored 0.1431 and C-k10 0.4032: EC@4k C-k10 − B = +0.2601 [0.2407; 0.2797], decision "C-k10
better", practically important. The wild cluster bootstrap gave [0.2394; 0.2809]. All 1,443 primary pairs were
executed and valid.

*Exploratory arms.*

| contrast (EC@4k, exploratory, unadjusted) | estimate [95% CI] |
|---|---|
| C-default − B (unit changed, default search) | +0.2563 [0.2370; 0.2756] |
| C-default − C-k10 (search switches removed, per-message unit) | −0.0037 [−0.0087; 0.0014] |
| B-k10id − B (search switches added, per-block unit) | +0.0305 [0.0230; 0.0382] |
| C-dense − C-k10 | −0.0297 [−0.0419; −0.0174] |

With one file per message, removing the two switches gave an interval that includes zero: no difference shown.
With one file per block, adding them gave +0.0305. The dense-only variant, with the lexical leg at zero weight,
scored below the bundle. The four
contrasts share arms, are not adjusted and are not a partition of +0.2601: C-default − B and B-k10id − B together
exceed it, and the second is not the bundle's residual, which is C-default − C-k10. The study has no arm that
isolates a component under a pre-specified rule (RESULTS).

*By evidence length.* The C-k10 − B difference was 0.2731 for evidence messages of 2,000 characters or less
(1,389 questions), 0.0126 for 2,001 to 4,000 (234 questions) and 0.0077 above 4,000 (157 questions). A question
with several evidence messages can fall in more than one stratum, so the counts overlap and do not sum to 1,443.
The strata are descriptive and were not tested.

*Bound.* The confirmed statement is the bundle's: on this population and at this operating point, C-k10 delivered
more of the annotated evidence than B. The protocol states in §1 and §9 that the study does not show which
component causes the difference; the exploratory arms are consistent with the unit carrying most of it, and that
reading is a description, not an identification. EC@4k caps returned text at 4,000 characters, so a unit that
yields shorter chunks can fit more of them in the budget, and the study does not separate that fit from ranking.
Message-view nDCG@10, a secondary outcome, moved the same way (B 0.1163, C-k10 0.3781), but it expands each unit to
the messages it covers and so also depends on the unit. Post-selection enters here through the configuration:
C-k10 was chosen from the diagnosis of study 2, and the protocol does not claim it was the best candidate.

## 5. Reading the three together

The studies differ in package version (3.11.3, 3.11.5, 3.11.6), in operating point (a maximum-depth search scored
by session-view nDCG@10 against a ten-result search scored by EC@4k) and in data. Their effect sizes are not on one
scale and are not compared as numbers.

| claim | status | source |
|---|---|---|
| nox-mem 3.11.3 ranks LongMemEval_S evidence slightly below Mem0 2.0.10 raw turns, by less than 0.03 | confirmatory, post-selection, one benchmark; without abstention questions the interval crosses −0.03 | study 1 |
| on those questions, every evidence session A0 left outside the first ten was already outside in the fused order (46 of 51 had a leg top ten); the dense list alone ranks above Mem0 raw turns (session view) | exploratory, same 500 questions | study 2 |
| on those questions, one file per turn raises an exact dense scan by +0.0151 | exploratory, same 500 questions | study 2 |
| on BEAM, the pre-registered bundle C-k10 delivers more evidence in 4,000 characters than the defaults with block files | confirmatory for the bundle; population not used in the LongMemEval_S choices; configuration chosen from study 2 | study 3 |
| on BEAM, one file per message with default search is +0.2563 over B and not distinguishable from the bundle; the switches add +0.0305 on block files; these are not a partition of the bundle's difference | exploratory, same stores, no decision rule | study 3 |
| which component of any configuration causes a difference | not shown | sections 2–4 |
| the gain transfers to other datasets, to PT-BR text or to the production corpus | not shown | section 6 |
| better retrieval here gives better answers or better agent behaviour | not shown | section 6 |

What the three studies support is narrow. The one confirmed difference far above its pre-registered threshold
belongs to a bundle, C-k10 against B on BEAM, and no study identifies which part of the bundle carries it. The
exploratory BEAM arms are consistent with most of that difference being carried by the change of ingestion unit.
Two of those arms touch the search switches, and they are different contrasts, not one contrast with two signs:
removing the switches on message files gave −0.0037 [−0.0087; 0.0014], an interval that includes zero, and adding
them on block files gave +0.0305 [0.0230; 0.0382]. Neither is a part of +0.2601. The dense-only variant scored
0.0297 below the bundle.

On LongMemEval_S, lowering the RRF constant to 10 raised the score by +0.0318.
Scoring the dense list alone, without fusion, gave +0.0365 over A0; that is a different arm, not a change to the
fusion, and passing the same list through A0's fusion lowered it by 0.0722 in means (section 3). The unit change
raised an exact dense scan by +0.0151, and the hybrid search by +0.0220 on the 372 questions where it ran. None of
this supports a general claim that the ingestion unit matters more than the search settings.

## 6. What this note does not show

*Other data.* The studies use two benchmarks of English conversations, and one of them was used to choose the
configuration. Nothing is measured on other datasets or on Portuguese text.

*The production corpus.* A read-only diagnostic of the production store of notes and entities
(`audits/2026-12-13-notes-chunking-diagnostic.md`) asked whether the BEAM mechanism, chunks that mix several items
and crowd the context budget, appears there. It appears in part. Multi-item chunks are the norm (64.1% of the 7,731
notes-and-entities chunks), but gold in multi-item chunks was delivered about as often as gold in single-item chunks
(59% against 58%, 85 gold entries over 57 queries), and the BEAM shape showed where multi-item chunks were also
long (event logs: 7 of 16 delivered). Only 2 of the 7 budget failures (the gold in the top ten but not inside the first
4,000 characters) had the direct BEAM shape; the other 5 were gold ranked 6 to 10 behind ordinary chunks. The audit describes small counts and estimates
nothing. Two of its limits bear on this reading: "multi-item" is a structural rule (at least three item-start
lines), an upper bound on chunks that mix unrelated items; and the ruler's gold was drawn from BM25-OR top-40 and
KNN top-40 pools, which biases the audit against finding failures from diluted embeddings. Changing the unit of
ingestion for notes is not supported by these studies.

*Answers and agents.* Every outcome here is a retrieval score: the rank of an evidence session, or the share of
an evidence message inside a context budget. None measures whether an answer is correct, and none measures whether
an agent uses the memory.

*Mem0 as a product.* Mem0 ran in study 1, and study 2 reuses its M0 and M0-off results as references; BEAM has no
Mem0 arm. M0 is a raw-turn retrieval configuration built with Mem0 2.0.10, with fact extraction off and the other
departures from defaults listed in section 2, not Mem0 as a product. These studies support no product-level
comparison.

## 7. Data and evidence availability

*Public, in this repository.* The three protocols, with their amendments and the record of changes; the result
reports; the code that built the inputs, ran the arms and scored them, with tests; small result files
(`results/`, `stage0-results/`, `stageD-results/`, `results-full/`), including per-question BEAM scores under opaque
keys and no conversation text; and the sha256 manifest of each run's preserved artifacts
(`MANIFESTO-LASTRO.json` in each results directory).

*Off the repository, one copy.* The run artifacts (stores, per-attempt traces, logs, scorer tables) are kept
outside git. Each study's report says two copies, verified by hash at each destination; on 2026-12-14 the owner
decided to keep a single copy, on the research host, after the hashes of every data file were checked equal on
both copies. A reader can check every figure against the reports and the small result files, and can recompute
the BEAM intervals from the public per-question scores. The LongMemEval_S and diagnostic intervals, and any rerun of
an arm, need the per-attempt files and stores kept in that copy.

## References

[1] Di Wu, Hongwei Wang, Wenhao Yu, Yuwei Zhang, Kai-Wei Chang, Dong Yu. LongMemEval: Benchmarking chat assistants
on long-term interactive memory. ICLR 2025. arXiv `2410.10813`.

[2] Prateek Chhikara, Dev Khant, Saket Aryan, Taranjeet Singh, Deshraj Yadav. Mem0: Building production-ready AI
agents with scalable long-term memory. arXiv `2504.19413`, 2025.

[3] Mohammad Tavakoli et al. BEAM benchmark, arXiv `2510.27246`; dataset `Mohammadta/BEAM`, CC BY-SA 4.0.

[4] Gordon V. Cormack, Charles L. A. Clarke, Stefan Büttcher. Reciprocal rank fusion outperforms Condorcet and
individual rank learning methods. SIGIR 2009.
