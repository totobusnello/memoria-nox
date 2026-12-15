---
title: Q/A/P Pillars
description: Strategic architecture organized around Quality, Autonomy, and Product.
sidebar:
  order: 2
---

> *"Pain-weighted hybrid memory with shadow discipline — yours by design."*

The Q/A/P pivot (D40, 2026-05-17) reorganizes all roadmap work into three strategic pillars plus a research Lab track.

## Quality (Q) — Numbers #1

The primary differentiator is retrieval quality. Ranking changes are meant to ship in shadow mode for ≥7 days before they affect real queries; in May 2026 that practice was bypassed for the salience and boost changes (erratum v1.0.7, E20).

| Sprint | Description | Status |
|---|---|---|
| Q1 | LoCoMo benchmark harness | Harness in repository |
| Q2 | LongMemEval harness | Harness in repository; LongMemEval_S study pre-registered and run; results in [`eval/q4-comparison/lme-s/RESULTS.md`](https://github.com/totobusnello/memoria-nox/blob/main/eval/q4-comparison/lme-s/RESULTS.md) |
| Q3 | Latency benchmark (p50/p95/p99) | Active |
| Q4 | Public COMPARISON matrix | Historical; cross-system claims superseded by erratum v1.0.7 |

Key facts (reference deployment):
- **Monthly OPEX < $11** (March–May 2026)
- Corpus and knowledge-graph counts change over time; the README gives dated figures.
- Retrieval numbers: see the README (*Where the numbers stand*), which follows erratum v1.0.7.

## Autonomy (A) — Your data, your provider

Zero vendor lock-in. The memory store is a single SQLite file. Copy it and you copy the memory. Switch the embedding provider and the store does not care.

| Sprint | Description | Status |
|---|---|---|
| A1 | Privacy filter (13 patterns, 68 tests, FP 1.7%) | Done |
| A1.1 | BR PII patterns extension | Done |
| A2 | Export / import (portable archive) | Done (staged) |
| A3 | Provider abstraction (Gemini / OpenAI / local swap) | In progress |
| A4 | Zero-vendor validation (8 invariants, CI <1s) | Done |

The encryption stack (A2): AES-256-GCM + scrypt + AAD.

## Product (P) — UX that wins

| Sprint | Description | Status |
|---|---|---|
| P1 | Answer primitive (grounded responses with citations) | Done |
| P2 | Hooks + autocapture | Done (T1–T15) |
| P3 | Temporal queries | Done |
| P4 | IDE connect (14 IDEs) | Stub ready |
| P5 | Viewer realtime | Done (T1–T15) |
| P5a | Event bus refactor | In progress |
| P6 | Mobile | Specced |
| P7 | Browser extension | Specced |

## Lab (Research — 40% capacity)

Research track exploring ideas before committing them to product.

| Sprint | Description | Status |
|---|---|---|
| L2 | Conflict detection (Type 1 done, T2–T4 pending) | T1 done |
| L3 | Confidence field | Done (T1–T13) |
| L4 | Regex-first extraction (parse failure 19.7% → 0%) | Done |

## GTM Phase 2

Not active. The earlier plan tied the public positioning change to a favourable Q4 COMPARISON result. Erratum v1.0.7 withdrew the head-to-head claims against Mem0, and no comparison against memanto, agentmemory or gbrain is published, so positioning stays conservative.

See [Competitive Positioning](/memoria-nox/strategy/competitive-positioning) for the Six Gaps analysis.
