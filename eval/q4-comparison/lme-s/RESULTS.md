# LongMemEval_S study: results

Protocol: [`PROTOCOL.md`](PROTOCOL.md) v2.2, frozen on `main` before the first scored call, no
amendments. Scorer: `scorer.py` at `ecfae3fa`, the only code that produced the numbers below.
Machine-readable report: [`results/report.json`](results/report.json).

## Post-selection (from §1 of the protocol)

nox-mem 3.11.3 was chosen after a sequence of configurations was scored on rc5, whose LongMemEval part
used these same 500 questions (oracle split: evidence sessions only, median 2 per question). The
distractor haystack is new; the questions, their vocabulary and their evidence sessions are not. The
interval of Q1 is conditional on that prior choice and does not support a claim about new questions.
The out-of-sample check of the fix is #790 (synthetic PT-BR corpus, its own population).

## Run

| | |
|---|---|
| Host | research host, tmux, keys from the owner's environment |
| Repository commit | `4cf456b8` (clean tree), recorded in `results/run-meta.json` |
| Data | `longmemeval_s_cleaned.json`, sha256 `d6f21ea9…a3c442`; blind arm input per §2 |
| Smoke | 13 questions × 6 arms, 2026-12-05; gates G2, G7, G8, G9 passed, no owner override (`results/smoke-gates/`) |
| Full run | 500 questions × 6 arms, 2026-12-05 21:14Z → 2026-12-08 08:07Z |
| Interruptions | two pauses on HTTP 503 from the Gemini API during the M0 ingest (`run` exit 5); resumed by re-running `full.sh` from the recorded state, the second time by a resume loop |
| Spend | US$ 25.36 committed in the single ledger, smoke included, against a cap of US$ 30 (`results/total.json`) |
| Validity | 500/500 valid questions in every arm; technical failure rate 0 in every arm |

## Arms (§3)

- **N-3.11.3**: nox-mem 3.11.3, the released npm package, its own ingest and default search.
- **N-3.11.2**: the same with 3.11.2 (AND lexical query, expansion on).
- **M0**: Mem0 2.0.10 raw turns (`infer=False`, hybrid: Qdrant BM25 + dense).
- **M0-off**: the same store, BM25 leg off (dense only).
- **N-core**: the harness adapter behind the Paper 1 numbers (`hybrid` mode).
- **B-sess**: plain lexical search (SQLite FTS5) over whole sessions.

## Q1, primary: N-3.11.3 − Mem0 2.0.10 raw turns (`infer=False`, hybrid)

nDCG@10, session view, paired over 500 questions, 95% bootstrap interval (§5).

| | N-3.11.3 | M0 | Difference [95% CI] | Reading under §5 |
|---|---|---|---|---|
| Primary | 0.9119 | 0.9269 | **−0.0150 [−0.0288; −0.0013]** | nox-mem 3.11.3 ranks the evidence **lower**; the difference is **below practical importance** (0.03) |

Sensitivities of Q1:

| Sensitivity | n | Difference [95% CI] | Reading |
|---|---|---|---|
| Complete pairs | 500 | −0.0150 [−0.0288; −0.0013] | lower |
| Family resampling | 500 | −0.0150 [−0.0287; −0.0011] | lower |
| Without abstention questions | 470 | −0.0182 [−0.0323; −0.0042] | lower, of uncertain practical importance |
| Native view (first 10 units) | 500 | +0.0115 [−0.0034; +0.0267] | no difference shown |
| Hit@10 | 500 | +0.0020 [−0.0080; +0.0120] | no difference shown |
| Recall@10 | 500 | +0.0006 [−0.0094; +0.0106] | no difference shown |

Both arms place a gold session in the first 10 sessions for almost every question (Hit@10 0.992 against
0.990) and retrieve the same share of gold sessions there. The difference in nDCG@10 comes from the
order inside the first 10 sessions, and it reverses sign, without an interval that excludes zero, in
the native view.

## Exploratory, unadjusted (Q2-Q5)

| Contrast | Difference [95% CI] | Reading |
|---|---|---|
| Q2: N-3.11.3 − N-3.11.2 | +0.0324 [+0.0153; +0.0496] | higher, of uncertain practical importance |
| Q3: M0 − M0-off | −0.0344 [−0.0490; −0.0205] | lower, of uncertain practical importance |
| Q4: N-3.11.3 − N-core | −0.0017 [−0.0166; +0.0137] | no difference shown |
| Q5: N-3.11.3 − B-sess | +0.0122 [−0.0019; +0.0268] | no difference shown |
| Q5: M0 − B-sess | +0.0272 [+0.0155; +0.0389] | higher, of uncertain practical importance |

Notes on the exploratory contrasts, all from `results/report.json`:

- Q2: the 3.11.3 search change carries over to a haystack with distractors in nDCG@10 and in the native
  view (+0.0341 [+0.0169; +0.0513]); Recall@10 moves the other way (−0.0320 [−0.0447; −0.0202]).
- Q3: on raw turns, Mem0's BM25 leg lowers the score in every sensitivity except Hit@10.
- Q4: the released package and the Paper 1 adapter do not differ in the session view; in the native
  view the package is lower (−0.0237 [−0.0390; −0.0079]).
- Q5: N-3.11.3 does not beat whole-session lexical search in nDCG@10; it is higher in Recall@10
  (+0.0086 [+0.0004; +0.0169]).

## Arm means and diagnostics (descriptive)

| Arm | nDCG@10 (session view) | Units returned (median) | Units per session (median) |
|---|---|---|---|
| M0-off | 0.9612 | 491 | 10.3 |
| M0 | 0.9269 | 491 | 10.3 |
| N-core | 0.9135 | 48 | 1.0 |
| N-3.11.3 | 0.9119 | 88.5 | 1.9 |
| B-sess | 0.8997 | 48 | 1.0 |
| N-3.11.2 | 0.8795 | 88.5 | 1.9 |

In every arm the maximum-depth list reaches 10 sessions for every question, the median list covers 48
distinct sessions, every gold session appears somewhere in the list, and the median rank of the first
gold session is 1. The haystack is retrieved whole; what the study measures is the order. M0-off has
the highest mean, but no contrast with it other than Q3 was pre-specified, and none is reported here.

By question type (descriptive, `arms.*.by_type` in the report), N-3.11.3 is below M0 in
`single-session-user` (0.917 against 0.980), `single-session-assistant` (0.947 against 1.000) and
`knowledge-update` (0.966 against 0.988), and above it in `single-session-preference` (0.918 against
0.780).

Limits per unit (G7, full run, `results/G7-units-full.json`): 45 of 86,499 N-3.11.3 units and 181 of
246,595 M0 turns are above the embedder's token limit and are cut silently by the system; N-core's
adapter cuts every unit at 2,000 characters by design (§3).

## What these results cannot show (§8)

That nox-mem retrieves better or worse than Mem0 as a product (Mem0's extraction is off); that either
difference holds on questions not seen while choosing 3.11.3; which component causes a difference;
answer quality.

## Preservation (§6)

Outside git, two copies, verified by sha256 at each destination: see
[`results/MANIFESTO-LASTRO.json`](results/MANIFESTO-LASTRO.json).
