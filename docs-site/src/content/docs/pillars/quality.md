---
title: Quality Pillar (Q)
description: Retrieval benchmarks, eval harnesses, and the shadow discipline that keeps ranking honest.
sidebar:
  order: 1
---

> Q is the priority pillar. Claims about retrieval quality follow the technical report's erratum (v1.0.7, [10.5281/zenodo.24753587](https://doi.org/10.5281/zenodo.24753587)); see the [README](https://github.com/totobusnello/memoria-nox#where-the-numbers-stand-december-2026) for the current numbers.

## Philosophy

Ranking changes are meant to ship in **shadow mode** (exposed via `/api/health.salience`) for ≥7 days before they affect real queries; in May 2026 that practice was bypassed for the salience and boost changes (erratum v1.0.7, E20). In the npm package the salience score is computed and reported but does not change the ranking unless `NOX_SALIENCE_MODE=active`.

This is the shadow discipline. It applies to salience formula changes, RRF parameter tuning, section boost adjustments — everything that touches scoring.

## Current numbers

| Metric | Value |
|---|---|
| Vector coverage | ~99.99% |
| Monthly OPEX | < $11 (reference deployment, March–May 2026) |

Retrieval nDCG figures are not repeated on this page. The erratum withdrew the head-to-head claims against Mem0 and flagged the E14 and ablation figures from report v1.0.6; the README section *Where the numbers stand* carries the current, caveated results (nox-mem 3.11.4 is the latest release on npm).

## Q1 — LoCoMo benchmark

Source: [`eval/locomo/README.md`](https://github.com/totobusnello/memoria-nox/tree/main/eval/locomo)

LoCoMo is a conversational memory benchmark measuring retrieval precision on long-term dialogue. The harness is in the repository; results from the cross-system comparison are in the README, not on this page.

```bash
cd eval/locomo
npm run eval -- --limit 100   # run 100 queries
npm run report                # generate comparison report
```

## Q2 — LongMemEval benchmark

Source: [`eval/longmemeval/README.md`](https://github.com/totobusnello/memoria-nox/tree/main/eval/longmemeval)

LongMemEval tests single-session and multi-session memory over long horizons. A pre-registered study on LongMemEval_S ([protocol](https://github.com/totobusnello/memoria-nox/blob/main/eval/q4-comparison/lme-s/PROTOCOL.md)) compares the npm package with Mem0 storing raw passages. It was pre-registered and run; results in [`eval/q4-comparison/lme-s/RESULTS.md`](https://github.com/totobusnello/memoria-nox/blob/main/eval/q4-comparison/lme-s/RESULTS.md).

```bash
cd eval/longmemeval
npm run eval -- --sessions 50
```

## Q3 — Latency benchmark

Source: [`eval/latency/README.md`](https://github.com/totobusnello/memoria-nox/tree/main/eval/latency)

p50/p95/p99 latency for hybrid search at corpus sizes 10K / 70K / 200K chunks.

Target: p50 < 200ms at 70K chunks on VPS hardware.

## Q4 — Public COMPARISON matrix

Source: [`benchmark/README.md`](https://github.com/totobusnello/memoria-nox/tree/main/benchmark)

Public reproducible comparison framework.

[`docs/COMPARISON.md`](https://github.com/totobusnello/memoria-nox/blob/main/docs/COMPARISON.md) is a historical document: its cross-system claims are superseded by erratum v1.0.7. Positioning stays conservative and follows the README.

## Eval harness design

The harness (`eval/`) uses a golden set of ~10 curated queries with known-good chunk IDs. nDCG@10 is the primary metric. All queries are stored in `eval/golden/` and versioned with the harness.

:::tip[Baseline first]
Always establish a baseline before any search tuning. Commit `eval/results/baseline-<date>.json` before the change, then compare against it. No baseline = no valid comparison.
:::
