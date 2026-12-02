# Re-check of D78's expansion clause under pooled judging (2026-11-30)

**Question.** D78 turned query expansion off partly because, given the OR query, expansion lost
0.05 nDCG@10 on ruler v3 (arm C 0.4173 vs arm B 0.468, production gate of 2026-11-30). The ruler's
pool was built from the original query only (BM25-OR top-40 ∪ KNN top-40), so a relevant chunk that
only the expansion variants reach is counted as a miss. Was the loss an artefact of that?

**Rule, fixed before any judgement** (verbatim in the backup, `RULE.md`): judge every (query, chunk)
in the top-10 of B or C that is not gold — 740 pairs (223 only in B, 228 only in C, 289 in both),
so neither arm gets a lift the other cannot. Judge = the bounded judge of 2026-10-26
(`audits/2026-10-26-bounded-judge.py`: OpenAI Decisions API, `gpt-6-luna`, same predicate and four
levels, `chunk_text[:6000]` from the same snapshot the gate measured). Relevant = gold ∪ judged
`prob > 0.5` (primary) or gold ∪ judged level `completo` (sensitivity). Same ideal for both arms.
95% paired bootstrap, 10,000 resamples, seed 20261130.

**Result** (57 queries, 0 judge errors, 532k input tokens):

| relevance | B (OR, no expansion) | C (OR + expansion) | C − B | 95% CI | better / worse / equal |
|---|---|---|---|---|---|
| gold only (the gate) | 0.4680 | 0.4173 | −0.0508 | [−0.097; −0.005] | 10 / 25 / 22 |
| gold ∪ prob > 0.5 (primary) | 0.5102 | 0.5097 | −0.0005 | [−0.039; +0.039] | 28 / 21 / 8 |
| gold ∪ `completo` | 0.4953 | 0.4852 | −0.0101 | [−0.053; +0.033] | 21 / 23 / 13 |

Judged relevant (prob > 0.5): 27 of 223 pairs only in B, 32 of 228 only in C, 52 of 289 in both.

**Reading, by the rule fixed beforehand:** the CI includes 0, so the expansion clause is **not
established**. The gate's −0.05 was the pool: the chunks the variants bring in are relevant about as
often as the ones the plain query brings in, and the gold could not count them. What D78 can still say
is that expansion shows **no gain** on this ruler while costing one Gemini call per query — a reason to
leave it off, not evidence that it hurts.

**Limits.** The judge over-marks relevance (2026-10-22: 6 of 10 YES confirmed; kappa +0.40 on 20
items); it does so for both arms alike, but the absolute levels are upper-bound-ish. Expansion was
tested only as implemented: each variant is one more FTS list at the semantic list's RRF weight.
Variants on the semantic leg, or down-weighted, are untested. The share of queries actually expanded
in arm C is unknown: the telemetry lived in the arm's database copy under `/var/tmp`, cleaned after
the gate. Nothing here says anything about a check-and-retry loop, which nox-mem does not have.

**Artefacts** (not versioned, they name private source files): `~/Backups/paper1-ipm-revision-2026-11-29/
prod-gate-2026-11-30/expansion-pooled-recheck/` — `RULE.md`, `pairs.json`, `judged.json`, scripts.
