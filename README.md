<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="assets/readme/banner-dark.svg">
    <img alt="nox-mem — Pain-weighted hybrid memory for LLM agents" src="assets/readme/banner-light.svg" width="720">
  </picture>
</p>

<h1 align="center">Pain-weighted hybrid memory for LLM agents &mdash; self-hosted, yours by design.</h1>

<p align="center"><em>Agent memory that stays yours: one SQLite file on your disk, your choice of embedding provider.</em></p>

<p align="center">
  <img src="https://img.shields.io/badge/Q-Quality-00C896?style=for-the-badge&labelColor=1A1A2E" alt="Q — Quality">
  <img src="https://img.shields.io/badge/A-Autonomy-00C896?style=for-the-badge&labelColor=1A1A2E" alt="A — Autonomy: data yours, provider yours">
  <img src="https://img.shields.io/badge/P-Product-00C896?style=for-the-badge&labelColor=1A1A2E" alt="P — Product: UX that ships">
</p>

<p align="center">
  <a href="LICENSE"><img src="https://img.shields.io/github/license/totobusnello/memoria-nox?style=for-the-badge&color=00C896" alt="License: MIT"></a>
  <a href="https://github.com/totobusnello/memoria-nox/stargazers"><img src="https://img.shields.io/github/stars/totobusnello/memoria-nox?style=for-the-badge&color=00C896" alt="Stars"></a>
  <a href="https://github.com/totobusnello/memoria-nox/actions/workflows/lint-and-typecheck.yml"><img src="https://img.shields.io/github/actions/workflow/status/totobusnello/memoria-nox/lint-and-typecheck.yml?style=for-the-badge&color=00C896&label=ci" alt="CI"></a>
  <a href="https://www.bestpractices.dev/projects/12896"><img src="https://img.shields.io/cii/level/12896?style=for-the-badge&color=00C896&label=OpenSSF" alt="OpenSSF Best Practices: passing"></a>
  <a href="https://doi.org/10.5281/zenodo.24753587"><img src="https://img.shields.io/badge/report-v1.0.7%20(erratum)-00C896?style=for-the-badge" alt="Report v1.0.7, with erratum"></a>
  <a href="https://www.npmjs.com/package/nox-mem"><img src="https://img.shields.io/npm/v/nox-mem?style=for-the-badge&color=00C896&label=npm" alt="npm version"></a>
</p>

<p align="center">
  <img alt="nox-mem CLI demo" src="assets/readme/demo.gif" width="720">
</p>

<p align="center">
  <strong>Report v1.0.6 has an erratum.</strong> Version 1.0.7 on Zenodo (<a href="https://doi.org/10.5281/zenodo.24753587">10.5281/zenodo.24753587</a>, 2026-12-02) lists 29 errors in it. Two of the report's headlines should not be relied on: the lead over Mem0 and the +78.8% ablation figure. The tables below follow the erratum.
</p>

### Where the numbers stand (December 2026)

A second protocol, frozen in this repository before its first scored call, re-ran the cross-system comparison on the same 6,830 documents and 2,482 queries (1,982 LoCoMo, which leaves out four questions whose evidence list is empty, + 500 LongMemEval; retrieval nDCG@10 at k=10). Each system ingested the documents its own way: nox-mem 3.11.2 split long sessions into 10,536 chunks. Brackets are 95% cluster-bootstrap intervals (10,000 resamples, seed 42). Source: [`rc5-results-2026-12-01.md`](paper/publication/ipm/rc5-results-2026-12-01.md).

| Arm | Overall | LoCoMo | LongMemEval |
|---|---:|---:|---:|
| **nox-mem 3.11.2** as installed from npm (N-prod) | 0.4546 | 0.4499 | 0.4734 |
| nox-mem harness retrieval core (N-core, the 0.5013 of report v1.0.6) | 0.5013 | 0.4952 | 0.5255 |
| Mem0 2.0.10 with LLM extraction, same Gemini embedder (M1) | 0.4758 | 0.4185 | 0.7030 |
| Mem0 at its documented default, two repairs (M-default) | 0.4360 | 0.3796 | 0.6599 |
| Mem0 storing raw passages, Qdrant with BM25 (M0) | 0.5062 | 0.4924 | 0.5610 |

- **Overall, no difference is shown between the released package and Mem0 with extraction (M1) or at its default (M-default):** M1 − N-prod = +0.021 [−0.009; 0.052] and M-default − N-prod = −0.019 [−0.049; 0.015]. An interval that includes zero shows no difference; it does not show equivalence. A third Mem0 configuration, raw passages with BM25 (M0), scores above the package: +0.0516 [0.0326; 0.0685] (post-hoc).
- **By dataset the results run in opposite directions.** Both Mem0 configurations score above the package on LongMemEval (+0.230 [0.199; 0.259]; +0.187 [0.157; 0.216]). On LoCoMo the M1 interval includes zero and Mem0 at its default scores lower (−0.070 [−0.107; −0.031]).
- **What the protocol found about method.** In the raw-passage configuration, turning BM25 off costs Mem0 0.056 [0.041; 0.070]. The npm package scored 0.047 [0.030; 0.060] below the harness core. An exploratory ablation on the same evaluation queries ([protocol §11](paper/publication/ipm/protocol-mem0-default-2026-11-29.md)) traced the gap to two defaults acting together: the keyword leg required every word of the question, and query expansion added more lists of that kind. Changing only the first did not recover the score; changing both did (0.5020 against the core's 0.5013). nox-mem **3.11.3** changes both defaults. On a different corpus, 45 synthetic Portuguese queries that took no part in choosing the change, 3.11.3 moved nDCG@10 from 0.5968 to 0.7025 against 3.11.2, +0.106 [0.027; 0.181] (paired bootstrap, one run; [result](eval/q4-comparison/rc5/validation/RESULT-2026-12-02.md)). How 3.11.3 compares with Mem0 storing raw passages is the subject of a pre-registered study on LongMemEval_S ([protocol](eval/q4-comparison/lme-s/PROTOCOL.md)); its 500 questions are the LongMemEval questions above, now with distractor sessions. It ran from 2026-12-05 to 2026-12-08 ([results](eval/q4-comparison/lme-s/RESULTS.md)): nDCG@10 0.9119 for 3.11.3 against 0.9269 for Mem0 on raw turns, a difference of −0.0150 [−0.0288; −0.0013], lower and below the protocol's practical-importance threshold of 0.03. Hit@10 (0.992 against 0.990) and Recall@10 show no difference; the gap is in the order inside the first 10 sessions. 3.11.3 was chosen after scoring these same questions on the oracle split, so the interval does not support a claim about new questions.
- **Where the LongMemEval_S gap came from, and a confirmation on new conversations.** An exploratory diagnosis on the same 500 questions ([leg ablation](eval/q4-comparison/leg-ablation/STAGE-D.md)) placed the gap in the unit of ingestion and in the fusion, not in the retrieval legs. A second pre-registered study then tested one configuration on conversations that took no part in choosing it: 83 BEAM conversations, 1,443 questions ([protocol](eval/q4-comparison/confirm-beam/PROTOCOL.md), [results](eval/q4-comparison/confirm-beam/RESULTS.md)). One file per message with `NOX_RRF_K=10` and `NOX_FUSION_KEY=id` delivered more of the annotated evidence inside a 4,000-character context than 3.11.6 defaults with one file per block: 0.4032 against 0.1431, a difference of +0.2601 [0.2407; 0.2797]. Exploratory arms on the same stores, without a decision rule, are consistent with the gap being carried by the unit of ingestion: with one file per message the search switches changed little (−0.0037 [−0.0087; 0.0014]), and with one file per block they added +0.0305 [0.0230; 0.0382]. The search defaults of the package are unchanged.
- **Cost and speed on one host** (post-hoc, 300 queries, median search latency with 95% interval): nox-mem 3.11.2 1,271 [1,262; 1,287] ms with expansion on and 996 [924; 1,014] ms with it off; Mem0 raw passages 1,404 [1,390; 1,423] ms, with extraction 2,268 [2,241; 2,283] ms, at its default 5,578 [5,397; 5,760] ms. The package builds memory with no LLM call at ingest. Building this corpus cost Mem0 US$ 31.48 with extraction (M1) and US$ 32.43 at its default (M-default); for nox-mem 3.11.2 the embedding cost, estimated after the run from the characters embedded at the same rate, is about US$ 0.53.

<sub>Other results of report v1.0.6, with the erratum's corrections: EverMemBench Overall 51.68% (GPT-4.1-mini, 5-batch) against MemOS's published 42.55% on the same backbone, but 62% of its questions are multiple choice scored by letter match, the two Overall figures are aggregated differently, and comparability with the MemOS row is unverified (E28). MuSiQue-Ans answer F1 58.62% and HotPotQA 73.37% (single dev-set runs) sit above the original readers of those benchmarks and 10–12 pp below Beam Retrieval, which reports on the test splits. Section references: [Comparison](#comparison).</sub>

<p align="center">
  <a href="#quick-start">Quick start</a> &middot;
  <a href="#architecture">Architecture</a> &middot;
  <a href="#pillars">Pillars</a> &middot;
  <a href="#numbers">Numbers</a> &middot;
  <a href="#comparison">Comparison</a> &middot;
  <a href="#paper-and-citation">Paper</a> &middot;
  <a href="#documentation">Docs</a>
</p>

---

## Quick start

> **Where the code lives.** This repository is the research lab (paper, eval harnesses, specs). The engine itself is developed in [`totobusnello/nox-mem`](https://github.com/totobusnello/nox-mem) and published to npm as [`nox-mem`](https://www.npmjs.com/package/nox-mem). You do **not** need to clone this repo to use it.

```bash
# 1. Install (Node 20+; the SQLite driver compiles on first install if no prebuilt binary matches)
npm install -g nox-mem

# 2. Optional: embedding key for semantic search. Without it, search is keyword (FTS5)
#    and still answers natural-language questions.
export GEMINI_API_KEY=AIza...        # https://aistudio.google.com/apikey

# 3. Ingest markdown files (not directories). The store lives in ~/.nox-mem/nox.db
#    (override with NOX_DB_PATH).
nox-mem ingest ~/notes/decisions.md
nox-mem ingest ~/notes/*.md

# 4. Embed (needs the key), then search — hybrid, or keyword-only without a key
nox-mem vectorize
nox-mem search "what did we decide about deploys?" --limit 5

# 5. Time-travel and recency window (hard SQL pre-filters, not ranking boosts)
nox-mem search "deploy" --as-of 2026-04-01
nox-mem search "deploy" --changed-since 7d

# 6. Grounded answer with citations (needs the key)
nox-mem answer "what did we decide about deploys?"

# 7. Health check
nox-mem doctor
```

`nox-mem --help` lists all subcommands (knowledge graph, decisions, cross-agent search, reflect, crystallize, ...). In `doctor`, anything under *Optional integrations* marked ⚪ (Ollama, Notion, file watcher) is simply not set up — fine to skip.

**MCP server** (Claude Code, Cursor, Cline, ...) — 22 tools (`nox_mem_search` and `nox_mem_answer` with `as_of` / `changed_since`, `nox_mem_ingest`, `nox_mem_kg_query`, `nox_mem_reflect`, ...):

```bash
claude mcp add nox-mem -e GEMINI_API_KEY="$GEMINI_API_KEY" -- nox-mem-mcp
```

**HTTP API** — `NOX_API_PORT=18802 nox-mem-api`, then `curl localhost:18802/api/health` and `curl 'localhost:18802/api/search?q=deploy&limit=3'`.

Full walkthrough: [`docs/QUICKSTART.md`](docs/QUICKSTART.md).

## 3 primitives, 1 file

The entire user-facing contract surface fits on a card. Three primitives, surfaced identically across CLI, HTTP API, and MCP, all backed by one SQLite file on your disk. The embedding provider is set by configuration (`NOX_EMBEDDING_PROVIDER`; switching it means re-embedding the store); `answer` uses Gemini.

> **Status in the published package (`nox-mem@3.11.6`):** all three primitives ship on all three surfaces (CLI, HTTP, MCP), and the temporal filter applies to both `search` and `answer` (since 3.5.0).

| Primitive | Status | What it does | Surfaces | Spec |
|---|---|---|---|---|
| **`search`** | ✅ shipped | Hybrid retrieval &mdash; FTS5 BM25 on any content word of the query &#8741; Gemini 3072d semantic &rarr; RRF fusion (k=60), Hard Mutex section gating, SOURCE_TYPE_BOOST overlays. Query expansion is off by default since 3.11.3. Returns ranked chunks with scores + provenance. | `nox-mem search` &middot; `POST /api/search` &middot; `nox_mem_search` | [Paper &sect;4](paper/paper-tecnico-nox-mem.md), [`archive/specs/2026-03-14-nox-memory-system-design.md`](archive/specs/2026-03-14-nox-memory-system-design.md) |
| **`answer`** | ✅ shipped | Grounded RAG with citations &mdash; wraps `search` (top-K=8, `NOX_ANSWER_TOPK`) &rarr; LLM (Gemini Flash Lite by default, D41-locked) &rarr; parses inline `[chunk_<id>]` citations &rarr; anti-hallucination retry. Empty-retrieval short-circuit avoids LLM spend. The LLM is Gemini; `reflect` is the command that takes an OpenAI-compatible endpoint. | `nox-mem answer` &middot; `POST /api/answer` &middot; `nox_mem_answer` | [`staged/P1/README.md`](staged/P1/edits/README.md), PRs #3 #18 #31 #34 #40 #114 #283 |
| **Temporal filter** | ✅ shipped | `--as-of <date>` (chunks that existed at that date, with their current text) and `--changed-since <date>` (recency window) as **hard SQL filters** on what can be returned, not ranking boosts. On the semantic leg the filter applies to an over-fetched nearest-neighbour pool. Closes Gap #2 (temporal decay) of the Six Gaps reframe &mdash; time is a first-class selector, not an opaque multiplier. ISO 8601 or relative (`7d`, `1w`, `30d`, `2h`, `15m`). | `--as-of` / `--changed-since` on `search` &middot; `?as_of=`, `?changed_since=` on HTTP &middot; `as_of` / `changed_since` on MCP | [`staged/P3/DEPLOY.md`](staged/P3/DEPLOY.md), PRs #2 #167 |

```bash
# search and answer both take the temporal filter (since nox-mem@3.5.0)
nox-mem search "schema migration" --as-of 2026-05-01 --changed-since 30d
```

Full reference: [`docs/PRIMITIVES.md`](docs/PRIMITIVES.md).

## Why memoria-nox

Most agent memory systems force a trade you should not have to make: send your data to a vendor cloud, or self-host a half-baked store that does not retrieve well. memoria-nox refuses the trade. The whole system lives in a single SQLite file on your disk: FTS5 keyword search and sqlite-vec 3072-dimensional Gemini embeddings, fused by Reciprocal Rank Fusion, with a typed knowledge graph in the same file. Back the file up and you have the memory (`sqlite3 nox.db ".backup copy.db"`; the store runs in WAL mode, so a plain `cp` is safe only when nothing is writing).

The pain field on each chunk (`severity 0.1 trivial → 1.0 prod-outage`) is there so that incidents stay retrievable when their lessons matter, not when their dates are fresh. In the npm package the salience score that carries it is computed and reported but does not change the ranking unless you set `NOX_SALIENCE_MODE=active`. Ranking changes were meant to run in shadow before activation; in May 2026 that practice was bypassed for the salience and boost changes (erratum E20), and the audit that found it is part of why the report now carries an erratum. The retrieval logic is small enough to read in one sitting. Where a study's inputs or per-query outputs were lost, the erratum and the study's own provenance file say so.

memoria-nox is a research lab and a working product. The report *nox-mem: Pain-Weighted Hybrid Memory for LLM Agents* (v1.0.7 with erratum, [10.5281/zenodo.24753587](https://doi.org/10.5281/zenodo.24753587); preprint, not peer reviewed; per-query evidence for Section 6: [10.5281/zenodo.23146656](https://doi.org/10.5281/zenodo.23146656)) documents the formulae and the experiments, including the ones that killed our own bad ideas. The repo ships the harnesses that produced those numbers; the engine itself runs in a reference deployment against a live corpus of **~43k chunks** and **~15.6k entities / ~17.8k relations** (end of September 2026) with a monthly OPEX under **$11** (March–May 2026).

## Architecture

<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="assets/readme/architecture-dark.svg">
    <img alt="nox-mem architecture: ingest router → SQLite store (chunks + FTS5 + sqlite-vec + KG) → hybrid retrieve (BM25 ∥ semantic) → boosts and salience on each list → RRF fusion → answer with citations" src="assets/readme/architecture-light.svg" width="900">
  </picture>
</p>

Five layers, one SQLite file:

1. **Ingest** &mdash; router auto-detects entity files (`compiled` / `frontmatter` / `timeline` sections with `section_boost`), markdown, or graphify input. Privacy filter applies thirteen redaction patterns pre-storage (A1, `<private>` tag, 1.7% false-positive rate, 68 tests).
2. **Store** &mdash; chunks land in SQLite with FTS5 index plus 3072-d Gemini vector via sqlite-vec. Each chunk carries a typed retention window (`feedback` and `person` none, `lesson` 180d, `decision` and `project` 365d, default 90d). It is used only as the recency half-life of the salience score; nothing is deleted or archived by age. Distilled memory is meant never to decay (DECISIONS 2026-10-27 #3), but in nox-mem 3.11.3 the salience recency of a `distilled` chunk fell back to the 90-day default; 3.11.4 fixed it. Schema v20 is additive and idempotent.
3. **Retrieve** &mdash; query runs in parallel through FTS5 BM25 (any content word, since 3.11.3) and Gemini semantic. RRF fusion (k=60) merges.
4. **Rank** &mdash; boosts act on each leg's candidates before fusion: section_boost (`compiled 2.0 / frontmatter 1.5 / timeline 0.8`) for entity files, source-type and entity mutex. Salience (`0.55·importance + 0.15·recency + 0.10·pain + 0.20·access`, additive; access is a log-scaled count) is computed in shadow by default; `NOX_SALIENCE_MODE=active` adds it as a bounded delta.
5. **Answer** &mdash; CLI, MCP, and HTTP surfaces with citation footers, anti-hallucination guard, telemetry persistence, and a phase-broken-down latency budget.

Mermaid source: [`assets/readme/mermaid/architecture-source.mmd`](assets/readme/mermaid/architecture-source.mmd). Deeper architecture write-up (written before the erratum): [`docs/ARCHITECTURE.md`](docs/ARCHITECTURE.md). Paper: [`paper/paper-tecnico-nox-mem.md`](paper/paper-tecnico-nox-mem.md).

## Pillars

memoria-nox is organized into three product pillars plus a research lab and a now-unlocked GTM phase. Full breakdown with sprint-level DoDs lives in [`docs/ROADMAP.md`](docs/ROADMAP.md).

<table align="center">
<tr>
<td align="center" width="33%">
<h3>Q &mdash; Quality</h3>
<sub>Every number with its comparator</sub><br><br>
<strong>No difference shown against Mem0 overall</strong><br>
<sub>opposite directions by dataset; frozen protocol, intervals reported, erratum published</sub><br><br>
protocol v2 · 95% CI
</td>
<td align="center" width="33%">
<h3>A &mdash; Autonomy</h3>
<sub>Data yours, provider your choice</sub><br><br>
<strong>Zero vendor lock-in</strong><br>
<sub>SQLite file you can <code>cp</code>, A1 privacy filter, BYO key, swappable embedding provider</sub><br><br>
A1 · A3 · A4
</td>
<td align="center" width="33%">
<h3>P &mdash; Product</h3>
<sub>Self-hosted operational profile</sub><br><br>
<strong>One SQLite file</strong><br>
<sub>keyword search works with no key · hybrid with your own embedding key</sub><br><br>
P1 · P3 · P5 · P5a
</td>
</tr>
</table>

### Q &mdash; Quality (Q1&ndash;Q4)

Each number carries its comparator and its caveat. The section at the top of this page is the short version; [Comparison](#comparison) has the tables.

**Cross-system retrieval (protocol v2, December 2026).** Overall, no difference is shown between nox-mem 3.11.2 and Mem0 with LLM extraction or at its default; Mem0 scores higher on LongMemEval, and lower or not differently on LoCoMo. The comparison also measured the package against its own harness core (−0.047), which led to the 3.11.3 search fix. A pre-registered comparison of 3.11.3 with Mem0 on raw turns on LongMemEval_S found 3.11.3 lower by 0.0150 nDCG@10 [−0.0288; −0.0013], below the protocol's practical-importance threshold, with no difference in Hit@10 or Recall@10 ([results](eval/q4-comparison/lme-s/RESULTS.md)). A pre-registered confirmation on 83 BEAM conversations found one file per message with `NOX_RRF_K=10` and `NOX_FUSION_KEY=id` above 3.11.6 defaults with one file per block by +0.2601 [0.2407; 0.2797] in evidence coverage at 4,000 characters; exploratory arms point to the unit of ingestion, not the search switches ([results](eval/q4-comparison/confirm-beam/RESULTS.md)).

**EverMemBench (5-batch, 95% CI, n≈3,120 per backbone), as in report v1.0.6 with erratum E28:**
- Same backbone, GPT-4.1-mini: 51.68% against MemOS's published 42.55%. Same backbone, Gemini-3-flash: 63.28% against 59.27% (+4.01 pp; 63.77% with MemOS's own aggregation), where the published full-context baseline, with no memory system, is 72.61%. On Gemini-2.5-flash nox-mem scores 62.22%, with no published MemOS row to compare.
- 1,937 of the 3,121 questions (62.1%) are multiple choice scored by letter match. Our Overall weights sub-dimensions by query count and includes F_HL; Table 4's is an unweighted mean of nine. The Overall figures rest on retained totals without per-question files, and comparability with the published MemOS rows is unverified.

**Classical multi-hop QA, no task-specific training (single full-dev-set runs):**
- **MuSiQue-Ans answer F1 58.62%** (n=2,417 dev, PR #407, with the 20 candidate paragraphs of each question): above EX(SA) 49.80% (dev) and IRCoT 36.50% (500-question dev subset, open retrieval), and **10.58 pp below Beam Retrieval (69.20, test split)**.
- **HotPotQA answer F1 73.37%** (n=7,405 dev distractor, PR #408): above the dataset's original baseline (58.28%, dev) and **11.67 pp below Beam Retrieval (85.04, blind test)**.
- The backbones of these comparators differ from ours; the deltas are positioning, not SOTA claims (§5.2).

**LoCoMo (PR #396, #404):** retrieval@10 strict 74.52%. Mem0's published 66.88% is an end-to-end LLM-judge score (J), a different metric, not a head-to-head (§5.3.1).

**LongMemEval (PR #378):** task accuracy 68.16% (Wilson 95% CI 0.614–0.742) on one batch of the oracle split: of 300 questions, 201 were judged, 96 hit judge errors and 3 had no generation, so the rate is conditional on the 201.

**Research-harness knobs (Wave A; results in the report, not shipped in the npm package):** KG path retrieval, MQ canonical multi-hop, MAP rerank protection, adaptive classifier. MAP, KG+MAP and KG+MQ+MAP ran with the cross-encoder on (erratum E23). The Wave A ablation is a mechanism test on a synthetic set whose gold favors the boost stack by construction, and its +78.8% headline compared measurements on two different databases; it should not be relied on (E22).

### A &mdash; Autonomy (A1&ndash;A4)

The "yours by design" claim, made tangible and auditable. A1 (privacy filter pre-storage, 13 patterns, integrated in the ingest router) is implemented. A2 (schema export/import portable, AES-256-GCM with scrypt, AAD-stable manifest, `--passphrase` argv rejected for `ps aux` leak guard) measured round-trip preservation of `nDCG@10 ± 0.001`; it runs in the reference deployment as `POST /api/export` and `POST /api/import` (checked 2026-11-08), with no CLI command, and it is not in the npm package. A3 (provider abstraction layer with fallback chain, cost cap, telemetry, 15 refactor sites) measured **0.0025ms overhead** per LLM call; the npm package uses it for embeddings (`NOX_EMBEDDING_PROVIDER`), while the reference deployment still calls Gemini directly. A4 is a zero-vendor validation suite of 8 CI checks.

### P &mdash; Product (P1&ndash;P5 + P5a)

UX that ships without compromising Q or A. P1 (`answer` primitive with CLI + HTTP + MCP surfaces, anti-hallucination guard, citation parsing, telemetry on schema v11) measured **p95 = 101.74ms** on the latency benchmark with a mock LLM answering in 100 ms, so it times the pipeline around the model, not the model. P3 (`--as-of` / `--changed-since` temporal queries as hard pre-filters, not boosts). Both ship in `nox-mem@3.4.0`: P1 on the CLI and HTTP, and since then also as the MCP tool `nox_mem_answer`; P3 on CLI, HTTP and MCP (see the status note under [3 primitives](#3-primitives-1-file)). P5 (real-time SSE viewer with four panels, default-deny redaction, multi-client fan-out, Last-Event-ID resume) runs in the reference deployment, not in the npm package, with a **11.7KB** vanilla-JS frontend &mdash; HTML+JS+CSS combined, no bundler, no React. P5a is the event-bus refactor that P5 depends on. P2 (Claude Code hooks for zero-manual-ingest auto-capture, five privacy layers): the hook endpoints run in the reference deployment; full auto-capture stays gated (DECISIONS, 2026-06-04).

### Lab &mdash; Retrieval research (40% capacity)

Paper-grade work, no ship pressure. L2 (KG conflict and contradiction detection over opposing relations) is in the reference deployment (HTTP, CLI and MCP), not in the npm package. L3's ranking use was dropped (NÃO FAZEMOS #34: every row held the default value); the confidence column stays. L4 (regex-first typed-link extraction, gbrain-inspired) was never called from ingest or KG extraction (audit 2026-11-08) and was removed from the npm package in 3.10.0; the synthetic-corpus numbers it was quoted with were never measured in use and are no longer cited. L1 (E15 CodeGraph-inspired A+B+C) is paused until Q1 closes.

**D49 phase 1 (temporal retrieval spike)** ran 2026-05-20 in shadow mode (PR #167, `src/temporal-retrieval.ts`): ISO date detector + proximity rerank, logging `temporal_path` events with `applied: false`. D49/D50 was closed on 2026-10-14 without activation (NÃO FAZEMOS #33); the shadow code only logs. **Q105&ndash;Q110** (six temporal eval queries at gold rank 5&ndash;13) curated 2026-05-20 (PR #168) to measure proximity rerank lift without ceiling effects.

### GTM Phase 2

The 2026-05-18 unlock (Q4 gate, internal golden set +78.8% over an earlier version of this system, a figure the erratum withdraws, E22) was superseded. GTM was postponed on 2026-11-03 until the Paper 3 result, and reopened on 2026-11-04 on the operational case (one file, no external service, provider of your choice) together with where this memory loses, as measured in the construction studies (Paper 3: LLM-built memory units against BM25 over the raw corpus in production, and against the raw evidence turns on LongMemEval). The construction work is a research line with DOIs, not a product promise. Decisions: [`docs/DECISIONS.md`](docs/DECISIONS.md) (D-2026-11-03, D-2026-11-04).

## Numbers

Each row names the artifact or report section it comes from; dated rows are snapshots. Cross-system comparisons live in [Comparison](#comparison), not here.

| Metric | Value | Source |
|---|---|---|
| Chunks in the main production store | **~43k** (after duplicate and stale-import cleanup) | production snapshot 2026-09-30 |
| KG | **~15.6k entities / ~17.8k relations** | production snapshot 2026-09-29 |
| Internal golden nDCG@10 (n=78, honest set) | **0.6813** (an earlier baseline of 0.5831 was measured on a different set of 60 queries, so the two are not compared) | [`benchmark/baseline-2026-05-18.json`](benchmark/baseline-2026-05-18.json) (`metrics.L4`) |
| Search fix of 3.11.3 against 3.11.2, held-out synthetic PT-BR queries (n=45, one run) | nDCG@10 **0.5968 → 0.7025**, +0.106 [0.027; 0.181] (paired bootstrap) | [`RESULT-2026-12-02.md`](eval/q4-comparison/rc5/validation/RESULT-2026-12-02.md) |
| Hybrid search latency, one host (n=300 queries, median) | **1,271 ms** (3.11.2, expansion on) &middot; **996 ms** (expansion off) | [`rc5-results`](paper/publication/ipm/rc5-results-2026-12-01.md) §12.2, post-hoc |
| Answer primitive p95 latency | **101.74ms** with a mock LLM answering in 100 ms (offline bench) | P1 benchmark, PR&nbsp;#40 |
| Provider abstraction overhead | p95 **0.001 ms** per embedding or LLM call, simulated network | A3 benchmark, PR&nbsp;#39, [`baseline-2026-05-18.json`](benchmark/baseline-2026-05-18.json) |
| Serving process memory | **399 MB RSS** (the file watcher and scheduled jobs run beside it) | report §5.7.3, erratum E18 |
| P5 viewer frontend bundle | **11.7KB** total (HTML+JS+CSS, vanilla, no bundler) | PR&nbsp;#42 |
| Schema | **v20** in nox-mem 3.11.6 &mdash; additive, idempotent migrations | `SCHEMA_VERSION` in the package |
| Monthly OPEX (Gemini embed + KG + VPS) | **&lt;$11/mo** all-in, Mar&ndash;May 2026 | operator's invoices (not published) |
| LongMemEval oracle, Python retrieval harness (n=100) | nDCG@10 **1.0, saturated** (the oracle split has almost no distractors). Not the npm package; the `s_cleaned` comparison is the pre-registered study above. | [paper/publication/results/longmemeval-hybrid-summary.md](paper/publication/results/longmemeval-hybrid-summary.md) |

Wave B post-mortem with PR-by-PR breakdown: [`docs/post-mortems/WAVE-B-2026-05-18.md`](docs/post-mortems/WAVE-B-2026-05-18.md).

## Comparison

### Protocol v2 (rc5, 2026-12-01): frozen before the first scored call

*Same 6,830 documents and 2,482 queries as the earlier runs; nDCG@10 at k=10; brackets are 95% cluster-bootstrap intervals (10,000 resamples, seed 42). Full tables, diagnostics and the fact-to-source audit: [`rc5-results-2026-12-01.md`](paper/publication/ipm/rc5-results-2026-12-01.md).*

| Arm | Overall | LoCoMo (n=1,982) | LongMemEval (n=500) |
|---|---:|---:|---:|
| N-prod: nox-mem 3.11.2 from npm, KG path off | 0.4546 | 0.4499 | 0.4734 |
| N-core: nox-mem harness retrieval core | 0.5013 | 0.4952 | 0.5255 |
| M1: Mem0 2.0.10, LLM extraction (gpt-5-mini), Gemini 3072-d | 0.4758 | 0.4185 | 0.7030 |
| M-default: Mem0 as documented (OpenAI embeddings) + fastembed and `is_reasoning_model` repairs | 0.4360 | 0.3796 | 0.6599 |
| M0: Mem0 raw passages, Qdrant + BM25, Gemini 3072-d | 0.5062 | 0.4924 | 0.5610 |
| M0-off: M0's store with BM25 off at search | 0.4502 | 0.4460 | 0.4670 |

| Contrast | Overall | LoCoMo | LongMemEval |
|---|---|---|---|
| M1 − N-prod | +0.021 [−0.009; 0.052] | −0.031 [−0.067; 0.003] | +0.230 [0.199; 0.259] |
| M-default − N-prod | −0.019 [−0.049; 0.015] | −0.070 [−0.107; −0.031] | +0.187 [0.157; 0.216] |
| M1 − N-core | −0.026 [−0.051; −0.002] | −0.077 [−0.106; −0.052] | +0.178 [0.149; 0.206] |
| N-prod − N-core | −0.047 [−0.060; −0.030] | −0.045 [−0.060; −0.025] | −0.052 [−0.077; −0.028] |
| M0 − M0-off (what BM25 is worth to Mem0) | +0.056 [0.041; 0.070] | +0.047 [0.028; 0.064] | +0.094 [0.078; 0.111] |
| M0 − N-prod (post-hoc) | +0.0516 [0.0326; 0.0685] | +0.0426 [0.0193; 0.0626] | +0.0875 [0.0660; 0.1095] |

> **Reading.** An interval that includes zero shows no difference; it does not show equivalence. Per category, the package is below the harness core on temporal, multi-hop and adversarial questions ([category table](paper/publication/ipm/rc5-results-2026-12-01.md)). Building the store cost Mem0's extraction arms about 60 times the embedding spend of the raw-passage arm (59.4× and 61.2×); nox-mem's estimated spend is about that of the raw-passage arm, US$ 0.53. The gap between N-prod and N-core was traced, in an exploratory ablation on the same queries ([protocol §11](paper/publication/ipm/protocol-mem0-default-2026-11-29.md)), to two defaults acting together; nox-mem 3.11.3 changes both. 3.11.3 itself was not in this protocol.

### Earlier runs, as corrected by the erratum

*Report v1.0.6 (§6) presented these as a comparison of the systems. The erratum (v1.0.7) says what they measured.*

| System | Overall nDCG@10 | LoCoMo (n=1,982) | LongMemEval (n=500) | What ran |
|---|---:|---:|---:|---|
| EverOS 1.3.1 (2026-09-10) | 0.6455 | 0.6585 | 0.5942 | LLM extraction at ingest; scored through its knowledge surface, which requires the cross-encoder re-ranker; Gemini by override (E10, E11, E17) |
| nox-mem (rc4, 2026-06-29) | 0.5013 | 0.4952 | 0.5255 | the harness retrieval core, not the released package; no KG path (E8, E9) |
| Zep 0.27.2 (2026-09-10) | 0.4546 | 0.4793 | 0.3567 | OpenAI 1536-d embeddings, extractors off; ran concurrently with EverOS, so their latencies are not comparable (E13, E17) |
| Mem0 (rc4, 2026-06-29) | 0.4331 | 0.4407 | 0.4030 | Chroma store, so BM25 was off; spaCy absent, so the entity boost was off; raw passages without LLM extraction; one union store (E1–E7) |

The rc4 lead over Mem0 (+0.123 on LongMemEval, +0.054 on LoCoMo) and the statement that nox-mem led every category should not be relied on (E1). The canonical run of 2026-06-15 (n=100 per dataset, each system on its native embedder) split the datasets between nox-mem and Mem0; its sample departs from the plan for LoCoMo and cannot be rebuilt, because the query files were lost (E14). With the corrected category map, EverOS is above the nox-mem core in all five query categories and Zep below it in all five (E27).

### EverMemBench against MemOS (report v1.0.6, with erratum E28)

| System | GPT-4.1-mini (5-batch, n=3,121) | Gemini-3-flash (5-batch, n=3,121) | Gemini-2.5-flash (5-batch, n=3,121) |
|---|---:|---:|---:|
| nox-mem (hybrid), our Overall | 51.68% | 63.28% | 62.22% |
| nox-mem, Table 4's aggregation | &mdash; | 63.77% | &mdash; |
| MemOS (published, arXiv:2602.01313 Table 4) | 42.55% | 59.27% | not published |
| Full context, no memory system (Table 4) | &mdash; | 72.61% | &mdash; |

> 62.1% of the questions are multiple choice scored by letter match. Our Overall weights sub-dimensions by query count and includes F_HL; Table 4 averages nine sub-dimensions unweighted. The per-question files were not retained, so no question can be rescored, and the judge behind the published MemOS rows is unknown: the comparison is unverified. Methodology: [`docs/discussions-seed/06-methodology-disclosure.md`](docs/discussions-seed/06-methodology-disclosure.md).

### Capabilities

| Capability | mem0 | MemGPT/Letta | A-MEM | LangChain Memory | **nox-mem** |
|---|---|---|---|---|---|
| Local-first single-file SQLite | &times; | &times; | &times; | partial | &check; |
| BYO embedding provider | partial | &times; | &check; | &check; | &check; |
| Typed knowledge graph with edge reasons | partial | &times; | &check; | &times; | &check; |
| Pain-weighted salience (shadow by default) | &times; | &times; | &times; | &times; | &check; |
| Memory built without an LLM call at ingest | optional (`infer=False`) | &times; | &times; | partial | &check; |
| Published report + harness, with erratum | &times; | &check; | &check; | &times; | &check; (v1.0.7) |
| MIT, no usage caps, no telemetry phone-home | partial | &check; | &check; | &check; | &check; |

**Pain weighting** (an operator-assigned severity persisted on each chunk) is the report's own contribution; the scoring shape follows Generative Agents (recency, importance, relevance), and report §1.5 states what is and is not new. Head-to-head notes on other systems: [`docs/COMPARISON.md`](docs/COMPARISON.md) (written before the erratum; where it disagrees with this page, this page and the erratum hold).

## Agent integrations

**Setup guides in [`integrations/`](integrations/):** Claude Code and Claude Desktop (MCP), and IDE guides for Cursor, Cline, Codex, Continue, Aider, Goose, Gemini CLI, JetBrains AI, OpenCode, Roo Code, Windsurf and Zed.

Other clients that speak MCP or HTTP connect the same way.

Per-agent setup: [`integrations/`](integrations/) · MCP/HTTP wiring: [`docs/QUICKSTART.md` §3](docs/QUICKSTART.md#3-connect-an-agent). The MCP server exposes 22 tools. The HTTP API exposes `/api/{health,search,kg,kg/path,agents,cross-kg,reflect,procedures,crystallize,brief}` plus `POST /api/answer`.

## Paper and citation

**Title:** *nox-mem: Pain-Weighted Hybrid Memory for LLM Agents*

**DOI (v1.0.7, erratum):** [`10.5281/zenodo.24753587`](https://doi.org/10.5281/zenodo.24753587) &middot; v1.0.6: [`10.5281/zenodo.23147633`](https://doi.org/10.5281/zenodo.23147633) &middot; v1.0.5: [`10.5281/zenodo.23146389`](https://doi.org/10.5281/zenodo.23146389) &middot; v1.0.4: [`10.5281/zenodo.23146205`](https://doi.org/10.5281/zenodo.23146205) &middot; v1.0.3: [`10.5281/zenodo.23130276`](https://doi.org/10.5281/zenodo.23130276) &middot; v1.0.2: [`10.5281/zenodo.23041503`](https://doi.org/10.5281/zenodo.23041503) &middot; v1.0: [`10.5281/zenodo.22649269`](https://doi.org/10.5281/zenodo.22649269) &middot; concept DOI (always latest): [`10.5281/zenodo.22649268`](https://doi.org/10.5281/zenodo.22649268)

**Status:** preprint on Zenodo, CC BY 4.0. **Not peer reviewed.** Version 1.0.7 (2026-12-02) keeps the v1.0.6 PDF unchanged and adds an itemized erratum of 29 items (`erratum-v1.0.7.pdf`). Read the two together: the erratum withdraws the lead over Mem0 (§6.3.2), the +78.8% Wave A headline (§5.1) and the mandatory shadow phase, and corrects the descriptions of search, the watcher and the competitors' configurations. Earlier versions: v1.0.6, 2026-10-04 (scoring correction in Section 6); v1.0.5 and v1.0.4, 2026-10-04; v1.0.3, 2026-10-04; v1.0.2, 2026-09-29; v1.0, 2026-09-07.

⚠️ **It is not on arXiv, and that is settled, not pending.** arXiv did **not accept** the
manuscript on 2026-09-03, stating it *"would benefit from additional review and revision
that is outside of the services we provide"*. A repository DOI does **not** satisfy that
condition. Earlier versions of this README said "submission pending"; that had been false
since 2026-09-03.

**PDF (v1.0.6, read with the erratum):** [`paper/build/paper-tecnico-nox-mem.pdf`](paper/build/paper-tecnico-nox-mem.pdf) &middot; changelog: [`paper/CHANGELOG.md`](paper/CHANGELOG.md) &middot; Zenodo record of the erratum: [`PUBLISHED.md`](paper/publication/zenodo-paper1/PUBLISHED.md)

```bibtex
@article{busnello2026noxmempaper,
  title     = {nox-mem: Pain-Weighted Hybrid Memory for LLM Agents},
  author    = {Busnello, Luiz Antonio},
  year      = {2026},
  month     = {12},
  publisher = {Zenodo},
  version   = {1.0.7},
  doi       = {10.5281/zenodo.24753587},
  url       = {https://doi.org/10.5281/zenodo.24753587},
  note      = {Preprint, not peer reviewed; v1.0.6 report with an itemized erratum}
}
```

## Other publications from this repository

After the nox-mem paper, the lab kept measuring the system in production and published each study
on Zenodo, with its code, data and (where it had one) its pre-registration in this repository. None
is peer reviewed. The DOIs below are concept DOIs: they always resolve to the latest version.

| Work | Kind | DOI | In this repository |
|---|---|---|---|
| *Five ways the ruler misleads: evaluating retrieval on a living Portuguese agent memory* | paper | [`10.5281/zenodo.24400443`](https://doi.org/10.5281/zenodo.24400443) | [`paper-a-eval-ptbr/`](paper-a-eval-ptbr/) |
| *Running a memory ruler's failure mechanisms in public: a synthetic Portuguese corpus and two versions of nox-mem* | dataset with note | [`10.5281/zenodo.24535847`](https://doi.org/10.5281/zenodo.24535847) | [`synthetic-ptbr/`](synthetic-ptbr/) |
| *Construction before search: a pre-registered factorial test of two repairs to LLM-extracted agent memory* | paper | [`10.5281/zenodo.23716612`](https://doi.org/10.5281/zenodo.23716612) | [`paper3-construction/`](paper3-construction/) |
| *Construction before search: a pre-registered test of what an LLM memory builder keeps* | paper | [`10.5281/zenodo.23964959`](https://doi.org/10.5281/zenodo.23964959) | [`paper3-construction/`](paper3-construction/) |
| *Writing rules for agent memory with two extractor models: a paired extension* | paper | [`10.5281/zenodo.24057927`](https://doi.org/10.5281/zenodo.24057927) | [`paper-e-extractor/`](paper-e-extractor/) |
| *What an LLM-built knowledge graph keeps, and what a repair pass against its sources changes* | paper | [`10.5281/zenodo.24046281`](https://doi.org/10.5281/zenodo.24046281) | [`paper-b-kg/`](paper-b-kg/), [`paper-b2-kg-repair/`](paper-b2-kg-repair/) |
| *Replaying a production memory distiller: a fidelity control that failed, and what it found* | paper | [`10.5281/zenodo.24017486`](https://doi.org/10.5281/zenodo.24017486) | [`paper-d-c2-production/`](paper-d-c2-production/) |
| *No textual match to a pushed memory brief in agent replies* | paper | [`10.5281/zenodo.24017458`](https://doi.org/10.5281/zenodo.24017458) | [`paper-c-pushed-memory/`](paper-c-pushed-memory/) |
| *Ingestion unit and search settings in three retrieval studies of one memory system* | note | [`10.5281/zenodo.25206369`](https://doi.org/10.5281/zenodo.25206369) | [`note-ingestion-unit/`](note-ingestion-unit/) |
| *The memory the agent does not consult: a server instruction that works in evaluation and is rarely acted on in use* | paper | [`10.5281/zenodo.24408078`](https://doi.org/10.5281/zenodo.24408078) | [`note-unconsulted-memory/`](note-unconsulted-memory/) |
| *A registered horizon that outlived the intervention the trial ran: a pre-registered randomized trial of memory dosing in a production agent fleet* | paper | [`10.5281/zenodo.21964093`](https://doi.org/10.5281/zenodo.21964093) | [`paper2-interventional/`](paper2-interventional/) |
| *Spare capacity, narrow surface: the exposure record of a production agent-memory system* | paper | [`10.5281/zenodo.22181414`](https://doi.org/10.5281/zenodo.22181414) | [`paper2-interventional/`](paper2-interventional/) |
| *Expensive writes, noisy reads: provider-call telemetry from a production agent-memory system* | paper | [`10.5281/zenodo.23354362`](https://doi.org/10.5281/zenodo.23354362) | [`datanote-telemetry/`](datanote-telemetry/) |
| *Phase-attributed provider-call telemetry from a production agent-memory system (32-day window, 2026-08-07 to 2026-09-08)* | dataset | [`10.5281/zenodo.23130190`](https://doi.org/10.5281/zenodo.23130190) | [`datanote-telemetry/`](datanote-telemetry/) |

The same list, with a short summary of each, is on [labf.bio/research](https://labf.bio/research/).

## Citation

If you use nox-mem in your research or production:

```bibtex
@software{busnello2026noxmem,
  title   = {nox-mem: Pain-Weighted Hybrid Memory for LLM Agents},
  author  = {Busnello, Luiz Antonio},
  year    = {2026},
  month   = {6},
  url     = {https://github.com/totobusnello/memoria-nox},
  version = {1.0.0},
  doi     = {10.5281/zenodo.24753587},
  note    = {Paper DOI (report v1.0.7, with erratum); the software itself is MIT on GitHub}
}
```

See [`CITATION.cff`](CITATION.cff) for the canonical citation file format.

## Repository layout

The repo is a research lab and a working product; the tree reflects both.

| Path | What's in it |
|---|---|
| [`paper/`](paper/) | The paper (`paper-tecnico-nox-mem.md`), built PDF (`build/`), `refs.bib`, `CHANGELOG.md` |
| `paper-*/` · `paper2-interventional/` · `paper3-construction/` · `note-unconsulted-memory/` · `datanote-telemetry/` · `synthetic-ptbr/` | One directory per later publication (see [Other publications](#other-publications-from-this-repository)): manuscript, pre-registration, analysis code, the numbers' provenance (`PROVENANCE.json`) and the deposit script |
| [`PLANO.md`](PLANO.md) | The research plan these studies follow: current stage, gates, pending decisions, voice reviews, lessons |
| [`eval/`](eval/) | Evaluation harnesses — EverMemBench, LongMemEval, LoCoMo, the Q4 cross-system comparison (`q4-comparison/`) |
| [`benchmark/`](benchmark/) | Cross-system comparison harness + `latency-cost/` operational measurements |
| [`staged/`](staged/) | Implementation patch sets cited by the paper as *"Implementation:"* pointers — see [`staged/README.md`](staged/README.md) |
| [`clients/`](clients/) · [`sdk/`](sdk/) · [`integrations/`](integrations/) · [`examples/`](examples/) | Language clients, SDK, IDE/agent integrations, runnable examples (default `localhost:18802`) |
| [`docs/`](docs/) · [`docs-site/`](docs-site/) | Architecture, decisions, handoff, incidents (the "pain diary"), runbooks; published docs site |
| [`specs/`](specs/) · [`audits/`](audits/) · [`plans/`](plans/) | Pre-registered specs, post-change audits, planning history (open-research transparency) |
| [`tests/`](tests/) · [`validation/`](validation/) | Test suites and deploy/validation reports |
| `archive/` · `handoffs/` · `experiments/` · `lessons/` · `runbooks/` | Working/research artifacts kept for traceability |

## Documentation

| Topic | File |
|---|---|
| Long-term strategic vision | [`docs/VISION.md`](docs/VISION.md) (v16) |
| Roadmap: what comes next and in what order | [`docs/ROADMAP.md`](docs/ROADMAP.md) |
| Append-only decisions log (why we do not do reranker, focus_boost, A1/A2/G) | [`docs/DECISIONS.md`](docs/DECISIONS.md) |
| Current state and next action | [`docs/HANDOFF.md`](docs/HANDOFF.md) |
| Deeper architecture and module map | [`docs/ARCHITECTURE.md`](docs/ARCHITECTURE.md) |
| Incident log (the pain diary that feeds salience) | [`docs/INCIDENTS.md`](docs/INCIDENTS.md) |
| Operational rules and critical constraints (short; detail in Portuguese) | [`CLAUDE.md`](CLAUDE.md) &middot; [`docs/REGRAS-CRITICAS.md`](docs/REGRAS-CRITICAS.md) |
| Map of every document in `docs/`, current and historical | [`docs/DOCS.md`](docs/DOCS.md) |
| Paper &mdash; *nox-mem: Pain-Weighted Hybrid Memory for LLM Agents* | [`paper/`](paper/) &middot; [`paper/CHANGELOG.md`](paper/CHANGELOG.md) |
| Wave B post-mortem (2026-05-18) | [`docs/post-mortems/WAVE-B-2026-05-18.md`](docs/post-mortems/WAVE-B-2026-05-18.md) |
| VPS health monitoring (IP swap + API outage detector) | [`scripts/vps-healthcheck.sh`](scripts/vps-healthcheck.sh) |
| Observability dashboard (F10 Phase A + B, deployed 2026-05-21) | [`specs/2026-05-01-F10-observability-dashboard.md`](specs/2026-05-01-F10-observability-dashboard.md) &mdash; live `/observability/{health,evals}.html` on the API server |

The retrieval logic is intentionally small. Start at [`nox-mem/src/search.ts`](https://github.com/totobusnello/nox-mem/blob/main/nox-mem/src/search.ts) in the engine repo and read until you are bored &mdash; it should not take long.

### Configuration

Top environment variables. Full reference: [`docs/CONFIGURATION.md`](docs/CONFIGURATION.md).

| Variable | Default | Purpose |
|---|---|---|
| `NOX_API_PORT` | `18802` | HTTP API port. Never hardcode &mdash; Chrome squats on 18800. |
| `NOX_SALIENCE_MODE` | `shadow` | Salience: `shadow` computes and reports it without changing the ranking; `active` adds it to the score as a bounded delta; `off` skips it. |
| `NOX_EMBEDDING_PROVIDER` | `gemini` | Embedding provider: `gemini` or `openai` (`NOX_EMBED_PROVIDER` is accepted as an alias). |
| `GEMINI_API_KEY` | _optional_ | Default embedding provider key. BYO &mdash; never proxied. Without any embedding key, search is keyword-only (FTS5) and `answer` / `vectorize` are unavailable. |
| `NOX_HYBRID_FTS_QUERY` | `or` | Keyword leg of hybrid search: `or` matches any content word (since 3.11.3); `and` restores the 3.11.2 behaviour, every word required. |
| `NOX_QUERY_EXPANSION` | `off` | LLM query expansion in search (off by default since 3.11.3). |
| `NOX_FTS_OR_FALLBACK` | `auto` | Keyword-only search: when an all-words query finds nothing, retry with OR of the content terms. `auto` = only when no embedding key is set; `on` / `off` force it. |
| `NOX_DB_PATH` | `~/.nox-mem/nox.db` | SQLite store location (an existing `<package>/nox-mem.db` from ≤3.3 keeps being used). Back it up with `sqlite3 "$NOX_DB_PATH" ".backup copy.db"` (WAL mode: plain `cp` only when nothing writes). |
| `NOX_MUTEX_QUERY_ENTITY_THRESHOLD` | `1` | G10d Conditional Hard Mutex threshold (D51; the reference deployment sets `2`). Mutex applied when `query_entities ≤ N`; bypass on multi-entity queries to preserve chain signal. |
| `NOX_DISABLE_CONDITIONAL_MUTEX` | `0` | Rollback to G10 always-on Hard Mutex (skip the conditional layer). |
| `NOX_ALLOW_NO_SNAPSHOT` | `0` | Emergency override for destructive ops without pre-op snapshot. |

## Contributing

memoria-nox is research-grade infrastructure with production discipline. Contributions are welcome on three axes:

1. **Reproductions.** Run the eval harnesses in [`benchmark/`](benchmark/) on your hardware and open an issue with the JSON output. Disagreements with our numbers are worth more than agreements.
2. **Ranking changes.** Any PR that touches search, salience or RRF weights should include a shadow-mode plan (&ge;7d baseline on `/api/health.salience`) and an eval delta measured on queries that took no part in choosing the change. We skipped the shadow phase in May 2026; the erratum (E20) records it.
3. **New providers, new IDE integrations, new retrieval features.** Spec first, code second. See [`docs/CONTRIBUTING.md`](docs/CONTRIBUTING.md) and any open issue tagged `good-first-feature`.

Operational guardrails (destructive ops require `--dry-run` or `withOpAudit()` snapshot; `sed` is banned on `.db` files; `NOX_ALLOW_NO_SNAPSHOT=1` only for legitimate disk-full emergencies) live in [`CLAUDE.md`](CLAUDE.md). Read them before sending a fix that touches ingest, reindex, or compact.

## License

MIT. See [`LICENSE`](LICENSE). Your data, your disk, your provider, your rules.

## Acknowledgments

memoria-nox stands on shoulders. The **Six Gaps** framing for agent memory was sharpened by reading the memanto research notes &mdash; their backend stays closed, but the gap taxonomy was a gift. The **regex-first typed-link extraction** tried in Lab sprint L4 (never wired in, removed in 3.10.0) was a lift of the pattern shipped by gbrain. The **shadow-mode practice** is our own scar tissue from incident v3.4 (multiplicative boost stacking), documented in [`docs/INCIDENTS.md`](docs/INCIDENTS.md); that we later bypassed it is in the erratum (E20), so the next person does not have to learn it the way we did. And to **Garry Tan and the YC orbit** &mdash; the halo of "ship reproducible work or don't ship" is the only reason this repo has a paper and a harness instead of a screenshot.

If you copy an idea from here, attribute it. If you find a number that does not hold up, open an issue.

---

<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="assets/readme/logo-dark.svg">
    <img alt="nox-mem" src="assets/readme/logo-light.svg" width="64">
  </picture>
</p>

<p align="center">
  <strong>Pain-weighted hybrid memory &mdash; yours by design.</strong>
  <br>
  <sub>MIT License &middot; Maintained by <a href="https://github.com/totobusnello">@totobusnello</a> &middot; <a href="https://github.com/totobusnello/memoria-nox/graphs/contributors">Contributors</a></sub>
</p>
