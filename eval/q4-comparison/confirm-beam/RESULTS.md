# BEAM confirmation: results

Protocol `PROTOCOL.md` v2.1 with §12 Amendment 1 (`results-full/results.json`, field `protocol`). Scope of every
sentence below: nox-mem 3.11.6, BEAM conversations (100K, 500K and 1M splits; LLM-generated English conversations about
coding, math and writing), one store per conversation, `limit = 10`, EC@4k as the outcome. Nothing here is a claim
about PT-BR, production corpora, answer quality, Mem0, or the diagnostic effect sizes.

## Run

| | |
|---|---|
| Protocol | v2.1, frozen 2026-12-10 12:06 BRT, with Amendment 1 (approved 2026-12-10 14:28 BRT) |
| Smoke | 2026-12-10/11, all gates pass (`SMOKE.md`) |
| Full run approved | 2026-12-11 09:55 BRT by the owner |
| Full run | 2026-12-11 13:54:17Z to 2026-12-12 02:07:27Z (10:54 to 23:07 BRT), result `pass`, no resume |
| Code | merge commit `0fe5ac4e` (PR #813) |
| Scored | 2026-12-12, by the main session, from the run's own traces |
| Cost | US$ 22.14 of the US$ 35 cap (ledger: 22,141,490,580 nano-USD committed; reservations, not a bill) |
| Population | 83 conversations, 1,443 questions, 166 stores (one store of each unit per conversation) |

## Gates (`results-full/full-report.json`)

All pass: preflight (package pin integrity and sha1, disk floor, manifest 83 conversations / 1,443 questions);
redaction gate (140 messages redacted by the package); G0b (83 conversations); ingest (166 of 166 stores, no failures);
origin map (166 stores); query embeddings (1,443 questions, one 3,072-dimension vector per question); switch fixtures
(k10, fusion key, `wfts0`, parity); search (14,430 searches, G8 legs `ran/ran` 14,430, no integrity failure,
1,443 of 1,443 primary pairs executed, 0 not executed); ledger under the cap. Completeness of the scored table
(`results.json`, `completeness`): 1,443 `valid` per arm for all five arms, integrity 0, primary not executed 0,
vector mismatch 0.

## Primary result

| contrast | estimate | 95% interval | decision |
|---|---|---|---|
| EC@4k, C-k10 − B (stratified cluster bootstrap, 83 clusters, 1,443 questions) | 0.2601 | [0.2407; 0.2797] | `C-k10 better`, practically important: true (threshold 0.03) |

Means: B 0.1431, C-k10 0.4032.

Decision exactly as in `results.json`: `{"call": "C-k10 better", "practically_important": true}`. The interval's lower
bound is above the practical-importance threshold of 0.03.

Sensitivities (same contrast):

| analysis | estimate | 95% interval |
|---|---|---|
| complete pairs (no exclusions) | 0.2601 [0.2407; 0.2797] |
| wild cluster bootstrap | 0.2601 [0.2394; 0.2809] |
| question bootstrap (descriptive only) | 0.2601 [0.2405; 0.2795] |

## Secondary outcomes (descriptive, no decision rule)

Means per arm over 1,443 questions; the last column is the C-k10 − B difference with its cluster-bootstrap interval.

| metric | B | B-k10id | C-default | C-dense | C-k10 | C-k10 − B (descriptive) |
|---|---|---|---|---|---|---|
| EC@2k | 0.0930 | 0.1278 | 0.3412 | 0.3090 | 0.3472 | 0.2542 [0.2333; 0.2752] |
| EC@8k | 0.1792 | 0.2092 | 0.4245 | 0.3952 | 0.4249 | 0.2457 [0.2261; 0.2660] |
| ER@4k | 0.1371 | 0.1664 | 0.3924 | 0.3654 | 0.3953 | 0.2582 [0.2385; 0.2782] |
| Hit@4k | 0.3500 | 0.3922 | 0.6348 | 0.5994 | 0.6341 | 0.2841 [0.2569; 0.3107] |
| nDCG@10 | 0.1163 | 0.1414 | 0.3751 | 0.3339 | 0.3781 | 0.2618 [0.2466; 0.2769] |

Mean ER@4k ceiling (how many of each question's shortest gold messages would fit in 4,000 characters if only they
were selected; §4): 0.8983.

## Exploratory arms

Labelled exploratory in §3 and §5: unadjusted, no decision rule, no claim of causation.

| contrast (exploratory, unadjusted, no decision) | estimate | 95% interval | mean EC@4k of the first arm |
|---|---|---|---|
| C-default − B | 0.2563 [0.2370; 0.2756] | 0.3995 |
| C-default − C-k10 | -0.0037 [-0.0087; 0.0014] | |
| B-k10id − B | 0.0305 [0.0230; 0.0382] | 0.1737 |
| B-k10id − C-k10 | -0.2296 [-0.2492; -0.2102] | |
| C-dense − B | 0.2304 [0.2106; 0.2498] | 0.3735 |
| C-dense − C-k10 | -0.0297 [-0.0419; -0.0174] | |

## Strata (descriptive)

By split:

| split | n questions | EC@4k B | B-k10id | C-default | C-dense | C-k10 | C-k10 − B |
|---|---|---|---|---|---|---|---|
| 100K | 319 | 0.1933 | 0.2175 | 0.4478 | 0.4149 | 0.4495 | 0.2563 |
| 500K | 593 | 0.1496 | 0.1884 | 0.4455 | 0.3995 | 0.4493 | 0.2997 |
| 1M | 531 | 0.1058 | 0.1309 | 0.3191 | 0.3196 | 0.3239 | 0.2181 |

By gold-message length. A gold message belongs to the stratum of its eligible-content length (≤ 2,000; 2,001–4,000;
> 4,000 characters); a question contributes to each stratum the mean coverage of its gold messages in that stratum, so
the question counts overlap across strata and do not sum to 1,443.

| gold-length stratum | n questions | EC@4k B | B-k10id | C-default | C-dense | C-k10 | C-k10 − B |
|---|---|---|---|---|---|---|---|
| le2k | 1389 | 0.1497 | 0.1798 | 0.4200 | 0.3896 | 0.4228 | 0.2731 |
| 2k-4k | 234 | 0.0395 | 0.0484 | 0.0527 | 0.0600 | 0.0521 | 0.0126 |
| gt4k | 157 | 0.0309 | 0.0378 | 0.0302 | 0.0402 | 0.0386 | 0.0077 |

Gold-length distribution and ER@4k ceiling by split:

| split | gold messages | quantiles 0/25/50/75/100 (characters) | share over 4,000 | mean ER@4k ceiling |
|---|---|---|---|---|
| 100K | 984 | 52 / 187.75 / 247 / 1387.5 / 9567 | 0.0813 | 0.8993 |
| 500K | 2530 | 60 / 157 / 212 / 938 / 8524 | 0.0668 | 0.9121 |
| 1M | 4382 | 49 / 123 / 171 / 2466.5 / 16112 | 0.1164 | 0.8822 |

## What this supports and what it does not

**Supported (§1).** On this BEAM population, at `limit = 10`, the bundle C-k10 (one file per message,
`NOX_RRF_K=10`, `NOX_FUSION_KEY=id`) delivered more of the annotated evidence inside a 4,000-character context than
nox-mem 3.11.6 defaults with one file per block (B): EC@4k C-k10 − B = 0.2601 [0.2407; 0.2797], above the 0.03
threshold, and the wild-cluster and complete-pair sensitivities agree. It is a transfer test of the bundle against B.

**Descriptive, from the exploratory arms (no decision rule, not adjusted).** On the same stores, C-default − C-k10 is
−0.0037 [−0.0087; 0.0014], an interval that includes zero, while B-k10id − B is +0.0305 [0.0230; 0.0382], small and
positive. C-default − B is 0.2563 [0.2370; 0.2756]. The numbers are consistent with the gap being carried by the
ingestion unit (one file per message versus one file per block) rather than by the search switches. This is a reading
of exploratory contrasts, not an identification of the component: the study has no arm that isolates a component under
a pre-specified rule.

**Descriptive, strata.** The C-k10 − B difference is 0.2731 in the ≤ 2,000-character gold stratum (1,389 questions),
0.0126 in the 2,001–4,000 stratum and 0.0077 in the > 4,000 stratum. The gain is concentrated in gold messages of
2,000 characters or fewer. Strata are descriptive and were not tested.

**Not shown (§9).** That C-k10 beats B on real conversations, PT-BR or production corpora; the diagnostic effect sizes;
which component causes a difference; that C-k10 was the best choice (C-dense is exploratory only); anything about
Mem0; the maximum-depth behaviour studied in the diagnostic; answer quality.

## Artifacts

`results-full/`: `results.json` (scored output), `full-report.json` (gates and measurements of the run),
`per-question.jsonl` (opaque question key, conversation id, split, type, per-arm metrics and states; no BEAM text, CC
BY-SA 4.0), `ledger-total.json`. `check_results.py` verifies that every four-decimal number in this file appears in
`results.json` or `full-report.json`. Preservation (§8): stores, traces, logs, manifests and the scorer table are kept
outside git in two copies with a sha256 manifest (`preserve.py`, `copy_verify.sh`; host taken from the environment).
`results-full/MANIFESTO-LASTRO.json` is the manifest of the host copy.
