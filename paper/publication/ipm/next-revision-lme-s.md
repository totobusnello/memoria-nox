# Candidate text for the next revision: the LongMemEval_S study

Status: **not applied.** The manuscript in this directory is the version resubmitted to IP&M on
2026-12-02 (`cbb8fc32`) and stays as submitted while it is under review. This file holds the text to
apply at the next revision, or to quote in a response to reviewers, with the numbers it rests on.

Source: `eval/q4-comparison/lme-s/RESULTS.md` and `results/report.json` on `main` (protocol v2.2 frozen
2026-12-05, scorer `ecfae3fa`, run 2026-12-05 to 2026-12-08, 500/500 valid questions in every arm,
US$ 25.36 against a cap of US$ 30).

## Why it matters to this manuscript

1. Section 6.3 says the LongMemEval half of the corpus "comes from the oracle variant ... the benchmark's
   larger variants add distractor sessions, a harder setting this study does not measure." The study
   measures that setting for one pair of configurations.
2. Section 4.5.2 reads Mem0's BM25 leg as the main contributor to its lead (M0 − M0-off +0.094 on
   LongMemEval oracle). On LongMemEval_S, with one store of raw turns per question, the same switch goes
   the other way (M0 − M0-off −0.034 [−0.049; −0.021]). The leg's effect depends on the setting; the
   sentence "a report should state, for every system, which retrieval legs ran" is reinforced, and the
   reading of the leg as a general advantage is not.
3. Section 4.5.2 reports the released package (3.11.2) 0.052 below the harness core on LongMemEval and
   attributes it to the AND query and expansion. On LongMemEval_S, 3.11.3 (OR query, expansion off) is
   0.032 above 3.11.2 [+0.015; +0.050] and shows no difference from the core (−0.002 [−0.017; +0.014]).
   This is the check, on a haystack with distractors, of the "later release" sentence that closes the
   N-prod paragraph. It is conditional on the post-selection of §1 of the study protocol: the 500
   questions are the same as the oracle split's.

## Proposed replacement in 6.3, "Corpus"

> One corpus of English conversational data from two benchmarks. Its LongMemEval half comes from the
> oracle variant, which contains only evidence sessions. A separate pre-specified study on the
> distractor variant LongMemEval_S (500 questions, one store per question, maximum-depth search,
> session-level nDCG@10) found nox-mem 3.11.3 below Mem0 2.0.10 storing raw turns with its hybrid
> search, by 0.015 [0.001, 0.029], under its pre-specified threshold of practical importance (0.03);
> Hit@10 and Recall@10 showed no difference, and the released package showed no difference from the
> harness core. Its configuration was chosen after scoring these questions on the oracle variant, so
> it does not speak to new questions. [rest of the paragraph unchanged]

## Proposed paragraph for 4.5.2, after "Mem0's BM25 leg"

> The leg's effect is not fixed. In the LongMemEval_S study, where Mem0 stores raw turns, one store per
> question, and the haystack holds about 48 sessions per question, switching its keyword search off
> raised nDCG@10 by 0.034 [0.021, 0.049] (exploratory in that study). Whether a lexical leg helps
> depends on the unit stored and on the distractors around the evidence.

## Wording rules carried over from the study protocol (§6)

- Name the Mem0 arm "Mem0 2.0.10 raw turns (`infer=False`, hybrid)", never "Mem0".
- Every mention carries the post-selection caveat.
- The study does not compare the products (Mem0's extraction is off), does not attribute a difference
  to a component, and does not measure answer quality.
- On this split every arm retrieves the whole haystack and finds a gold session in the first 10 for
  ~99% of questions; the measured difference is the order inside the first 10.
