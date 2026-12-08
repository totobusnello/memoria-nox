---
title: Competitive Positioning
description: Six Gaps analysis versus memanto, agentmemory, and gbrain.
sidebar:
  order: 1
---

Full source: [`docs/COMPETITIVE-POSITIONING.md`](https://github.com/totobusnello/memoria-nox/blob/main/docs/COMPETITIVE-POSITIONING.md)

## The trade you should not have to make

Most agent memory systems force a binary choice:

- **Vendor SaaS** (memanto, mem0): convenient, managed, fast to set up — but your data lives in their cloud, vendor lock-in is total, and pricing scales with volume.
- **Self-hosted primitives** (agentmemory, basic vector DBs): free, but retrieval quality is poor — no hybrid search, no knowledge graph, no shadow discipline.

**memoria-nox refuses the trade.** Self-hosted, with hybrid retrieval. How its retrieval compares with managed services is not claimed here: erratum v1.0.7 withdrew the head-to-head claims against Mem0.

## Six Gaps matrix

| Gap | memanto | agentmemory | gbrain | memoria-nox |
|---|---|---|---|---|
| 1. Data portability | Closed (vendor) | SQLite ✓ | Proprietary | SQLite single-file ✓✓ |
| 2. Provider lock-in | Managed only | OpenAI only | Managed only | Gemini/OpenAI/local swap ✓✓ |
| 3. Retrieval quality | Unknown (private) | BM25 only | Unknown | FTS5 + vec + RRF; see README for current numbers |
| 4. Shadow discipline | None | None | None | Intended practice; bypassed once in May 2026 (erratum E20) |
| 5. Knowledge graph | Planned | None | Partial | Typed KG in the same SQLite file |
| 6. Transparency | Closed | Open | Closed | Open source; preprint with public erratum (not peer reviewed) |

## Autonomy moat

The autonomy moat is not just portability. It is the combination of:
1. **Single-file store** — copy the file, copy the memory
2. **Provider swap** — switch embedding providers without migrating data
3. **Open retrieval** — every score is auditable from SQL up
4. **Shadow discipline** — ranking changes are meant to run in shadow first (bypassed once in May 2026, erratum E20)

Competitors can copy individual features. The moat is the combination.

## GTM Phase 2 gate

The hero positioning change (GTM Phase 2) was planned to follow a favourable Q4 COMPARISON on standardized benchmarks. That condition has not been met: erratum v1.0.7 withdrew the head-to-head claims against Mem0, and no comparison against memanto, agentmemory or gbrain is published. The positioning remains conservative. See [ROADMAP.md](https://github.com/totobusnello/memoria-nox/blob/main/docs/ROADMAP.md) for gate criteria.
