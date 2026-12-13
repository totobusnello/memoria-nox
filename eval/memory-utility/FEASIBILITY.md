# Feasibility of the memory-utility protocol: harness, task sources, cost

Status: **draft v0, companion of [`PROTOCOL.md`](PROTOCOL.md); nothing run.** Inventory taken on 2026-12-13 by
reading files only; no provider call, agent run or host write. Owner decisions are marked **[OWNER]** with the ids
of `PROTOCOL.md` §12. nox-mem source references are to the package at 3.11.6 (commit `07e8f90`);
`skill-eval-PROTOCOL.md` is `../../note-unconsulted-memory/skill-eval-PROTOCOL.md`; the reviews (Codex, Kimi, Grok)
are outside the repository, `~/Backups/vozes-ganhos-noxmem-2026-12-13/`.

## 1. Harness: what exists and what must be built

### 1.1 Exists and is reusable

| piece | where | what it already does | reuse for |
|---|---|---|---|
| isolated runner | `../../note-unconsulted-memory/skill-eval/harness/run_eval.py` (frozen, sha256 in `skill-eval-PROTOCOL.md` §8d, §8f) | `claude -p` with stream-json, model pin read from the stream, `env -i`, project settings only, strict MCP config, fresh DB copy per run, `NOX_AGENT_NAME` per run, stream vs telemetry agreement, denied-tool count | every U arm |
| per-arm extension | `../../use-studies/run_use.py` | imports the runner unchanged and adds one change per arm; `--disallowedTools` for the built-in tools after the Claude Code 2.1.319 → 2.1.332 drift (`../../use-studies/PREREGISTRATION.md` §3) | arms C, D, C′ |
| block-once hook | `../../use-studies/stop_hook.py` | a Stop hook that blocks the first stop with a fixed message; second stop ends the run; made writing 30 of 30 (`../../use-studies/RESULTS.md` L35-41) | template for the C gate |
| grader | `../../note-unconsulted-memory/skill-eval/harness/grade.py`; `../../use-studies/grade_use.py` | blind to arm and tool calls, verbatim-quote check, `grader_invalid`, calibration set (`.../bank/grader-calibration-v1.jsonl`) | primary outcome |
| analysis | `../../use-studies/analyze_use.py`; `~/nox-skill-eval/analyze*.py` (outside git) | per-task means, bootstrap over tasks, cost limits on G | §5, extended |
| scope derivation | `../../use-studies/derive_scope.py` | a scope sentence from a store, no LLM | B on a store whose scope sentence is not hand-written |
| bank (public) | `../../note-unconsulted-memory/skill-eval/bank/tasks-v1.jsonl` | K40, G20, W+10, W−10 over the public docs, decisive fact and chunk ids per K task | smoke; gold for a D smoke |
| run data | `~/nox-skill-eval/` (outside git): `runs/`, `grading/`, `human/`, `real-use/measure.py` | 1,480 runs with stream summaries, gradings, the blind human sheet, the field script | planning numbers (`planning.py`); field telemetry template |
| deny hook and stub MCP | `../../eval/brief-action-probe/runtime/deny_hook.py`, `stub_mcp.py` | records every tool call and denies it; schemas-only MCP | stubbed action tools (task form O4) |
| VPS replay harness | `../../eval/brief-action-probe/scripts/` (manifest, freeze, run, judge, analysis), tests in `tests/` | scaffold hash check, arm-file diff, wrong-agent brief (BS), seeded manifests, judge, A/A freeze | V-replay |
| brief audits | `../../audits/2026-10-14-brief-usage.py`, `2026-10-21-r1-recency-relevance.py`, `2026-10-21-r1-positive-control.py` | trace detector over three transcript roots, positive control | V guardrail, descriptive trace |
| product surfaces | `nox-mem/src/mcp-instructions.ts` (T2 text with `NOX_MEM_SCOPE`, `NOX_MEM_INSTRUCTIONS`); `nox-mem/src/mcp-server.ts` L34-48 (`nox_mem_search` default 5, max 20; `nox_mem_get`); `nox-mem/src/search.ts` L1034-1037 (`formatResultsForAgent`, 24,000-character budget) | the exact text and renderer the product uses | B fidelity, D and C′ rendering |
| telemetry | `search_telemetry` columns written by `nox-mem/src/search.ts` L846-850: hash, word count, variants, results count, semantic flag, latency, chunk ids, scores, requesting agent, temporal flag | attribution per run | G3; field counts |

### 1.2 Must be built (each on `main`, with tests, before the smoke)

| piece | content | estimate |
|---|---|---|
| C checkpoint hook | PreToolUse on the first state-changing call and Stop for a reply with none; block once; skip-line detection; fires recorded in the stream | 0.5-1 day |
| D and C′ injector | UserPromptSubmit hook adding the gold chunks (D) or the product's own search results (C′) as context, rendered by `formatResultsForAgent`; sha256 of the injected text logged, text never logged | 0.5-1 day |
| first-relevant-action extractor | from stream-json: first state-changing call or the reply, excluding `ToolSearch` and read-only tools; fixtures from recorded streams | 0.5 day |
| synthetic bank builder | stratified sampler over the frozen store by kind (decision, lesson or incident, preference, entity, personal document, OCR, session), superseded families, G tasks near the scope; generator prompt; lexical-overlap audit against the source chunk; manifest of hashes; owner review sheet | 1.5-2.5 days |
| owner-anchored bank tooling | prospective pick sheet; the daily snapshot paired with each picked session kept for the study (§2, S2); exclusion of chunks distilled from the source session | 0.5-1 day |
| store preparation | decompress and check a daily snapshot; per-run disposable copy by copy-on-write clone (the uncompressed database is ~1.6 GB, `../../CLAUDE.md` rule 6, "Mapa das cópias"; a full copy per run for ~2,000 runs is avoidable) | 0.5 day |
| grading extension | criteria for G success; calibration replies for M and G | 0.5 day |
| analysis | fixed sequence, cluster bootstrap by source file, non-inferiority on G, power from the pilot SD | 0.5-1 day |
| telemetry record | §8 record from stream and per-run store, schema test that fails on any text field or query hash; field script extending `real-use/measure.py` | 0.5-1 day |
| V-live | production toggle in the brief hook or refresh cron (platform repository, owner approval), seeded agent × day assignment, token counter, guardrail extraction | 1-2 days |

Total: **6.5-11.5 engineering days** for U and V-live together. The reviewers' own estimates for these items were
2-4 days for the trigger experiment and 1-2 days for the brief test (Codex §3 items 1 and 5), and 2-4 days each for
the brief test and the trigger, plus 2-3 days of annotation (Kimi items 1 and 2); the range here is wider because it includes the bank, which neither costed.

## 2. Task sources [OWNER] O2

| | S1 skill-eval bank | S2 owner's own sessions | S3 VPS agent runs | S4 synthetic over the real store |
|---|---|---|---|---|
| **count available** | 40 K (36 kept after the leakage screen), 20 G (`skill-eval-PROTOCOL.md` §5, §8b) | 537 top-level transcript files on the Mac on 2026-12-13, 485 of them modified since 2026-11-01 (counted with `find ~/.claude/projects -name '*.jsonl' -not -path '*/subagents/*'`, by modification month); the real-use script counted 269 qualifying sessions in the 4 weeks before 2026-11-08 and 38 in the week after (`../../note-unconsulted-memory/NOTE.md` L156-157) | 156 non-heartbeat turns from 18 distinct prompts in 2026-09-21 → 2026-10-14, 13 of them human (`../../specs/2026-10-14-7b-brief-action-probe-design.md` §2); archive of 1,543 transcript files back to 2026-08-15 (`../../audits/2026-10-14-brief-usage.md` L86) | bounded by the store: decision 123 chunks, lesson 322, entity compiled 239, daily note 1,763, session 9,313, personal document 27,166, OCR 10,806 (`../../audits/2026-12-13-notes-chunking-diagnostic.md` L139-151) |
| **memory-dependent?** | yes by construction (K) | unknown; the need census (PROTOCOL §8) measures the share | mostly scheduled work; 7b authored 50 under-specified requests to get any (spec §2.1) | yes by construction |
| **gold and grading** | decisive fact, source file, chunk ids, pass criterion per task; calibrated grader; kappa 0.89 | the owner writes the criterion; gold = the chunk(s) that existed before the session | 7b rubrics (GPT-authored, Gemini-judged) | the source item is the gold; criterion generated and reviewed; blind human sample |
| **text stored, where** | public already (the bank is in the repository) | request bodies and criteria are private: outside git, study directory on the Mac plus a copy on the research host | stays on the host, as 7b's data does (`../../eval/brief-action-probe/README.md`) | generated tasks contain private facts: outside git, same as S2 |
| **providers that see private text** | none new | the agent (as in real use); the grader | the agents' own account; GPT if authoring as 7b | the generator and grader (Gemini recommended: it already embeds every chunk) |
| **contamination** | **post-selection**: this bank chose T2, so B is tuned to it; the corpus is public, so the leakage screen matters | **self-match**: the session's own distilled summary may be in the store (R1 found distilled auto-matches, `../../audits/2026-10-21-r1-recency-relevance.md`); **temporal**: memory written after the session; the owner is both user and labeller | few clusters; the 7b A/A noise on first actions was 0.64-0.66 against a 0.5 ceiling | **lexical leak**: a question written from a chunk shares its words and favours the lexical leg (Codex §4.1 risk 1, Grok §3); **demand mismatch**: corpus share is not demand share (Codex §4.1 risk 4) |
| **main limit** | 36 tasks, used | historical tasks need the store **as of** the session, and the daily snapshot is kept 6 days (`../../CLAUDE.md` rule 6): only prospective collection is clean | not a U population; fits V | answers "can the agent use memory when a task needs it", not "is this what real work needs" |
| **role recommended** | smoke and regression only | a 30-40 task anchor bank, collected prospectively over 2-3 weeks with the paired snapshot, reported apart | V-replay only | confirmation bank, 100-160 M + 50-80 G (PROTOCOL §5) |
| **owner time** | none | 3-6 h (pick, write criteria) | none for V-live | 1-2 h (review a sample of the bank before the freeze) |

Two further routes were considered and set aside: the public synthetic PT-BR corpus published in 2026-11 was not
assessed for this use; reconstructing past sessions against today's store (not the store as of the session) breaks
the temporal order that defines "memory that existed".

## 3. Cost and time

### 3.1 Per-run cost, measured and assumed

Measured in the skill eval and the use studies (`planning-2026-12-13.json`, `cost`; notional cost under the
subscription, as `skill-eval-PROTOCOL.md` §8 explains): mean **US$ 0.070-0.106 per run**, median wall time **6-15 s**,
over 1,480 runs of answer-only tasks on a 1,382-chunk store. Not measured: runs on the 66k-chunk store, with the
24,000-character search output and an action step. **Assumed** for planning: US$ 0.15 per run (central), US$ 0.40
(high), 15-60 s per run. The smoke replaces the assumption with a measurement before any budget is approved.

### 3.2 Study U

| stage | runs | notional cost (low 0.07 / central 0.15 / high 0.40 per run) | wall time, sequential |
|---|---|---|---|
| smoke | ~20 | < US$ 10 | < 1 h |
| A-screen (pilot bank) | 60 tasks × 2 = 120 | 8 / 18 / 48 | 0.5-2 h |
| pilot, 4 arms | 60 × 4 × 2 = 480 | 34 / 72 / 192 | 2-8 h |
| pilot with C′ | 600 | 42 / 90 / 240 | 2.5-10 h |
| A-screen (confirmation bank) | 180 × 2 = 360 | 25 / 54 / 144 | 1.5-6 h |
| confirmation, 120 M + 60 G, 4 arms | 180 × 4 × 2 = 1,440 | 101 / 216 / 576 | 6-24 h |
| confirmation with C′ | 1,800 | 126 / 270 / 720 | 7.5-30 h |

Grading and generation (Gemini): one grader call per M run plus calibration, a few hundred generator calls; their cost
was not recorded in the skill-eval data, **assumed under US$ 20** for the whole study. Embedding of D/C′ queries:
cents (the 57 query embeddings of the 2026-12-13 diagnostic cost an estimated US$ 0.0002,
`../../audits/2026-12-13-notes-chunking-diagnostic.md` L116).

**Range for U end to end, notional: about US$ 175 (4 arms at the measured cost), US$ 365 central (4 arms) or
US$ 440 (with C′), up to about US$ 1,180 (with C′ at US$ 0.40 per run), plus under US$ 20 of grading.** Under the
subscription these are allowance, not bills; whether its rate limits bind at this volume was not measured.

### 3.3 Study V

V-live costs no model calls (it removes tokens) and 1-2 engineering days plus 4 weeks of collection. V-replay, if
chosen: the 7b design planned about 744 main runs (`../../audits/2026-10-15-7b-positive-control.md` L28) on the
agents' own subscription, spaced 300 s per unit to protect the agents' quota (spec §4), so calendar time, not money,
dominates: 71 cron units plus 40 authored requests (spec §2) are 111 units, × 300 s ≈ 9 h of spacing alone;
per-run cost on the agents' scaffold was not measured.

### 3.4 People and calendar

| who | what | time |
|---|---|---|
| owner | decisions §12; bank review; anchor bank; blind human grading (pilot ~50 replies, confirmation ≤ 100); need census of 60 sessions | 10-16 h over 3-5 weeks |
| agent sessions | §1.2 builds, smoke, runs, analysis, reports | 6.5-11.5 days of work |
| calendar | stage 0 and smoke: week 1; pilot: week 2; confirmation: weeks 3-4 (sized after the pilot); anchor bank collected during weeks 1-3; V-live 4 weeks in parallel; stage F 2-4 weeks after a positive confirmation | 4-5 weeks to the U decision; 6-9 weeks to the field reading |

## 4. Preconditions to check in stage 0 (read-only)

1. **B fidelity.** Does the owner's Claude Code receive the T2 instructions with his scope today? The deployment
   put the scope in an unversioned environment file and the client reaches the server through a local shim that
   caches `initialize` (`skill-eval-PROTOCOL.md` §8j; Codex §3 item 1 asks the same). If it does not, the 0.053
   field rate measured a configuration, not the text.
2. **Brief state.** Is the per-agent brief still generated and injected on the VPS, and how many tokens does it add
   per run? Neither number is in the sources read for this draft.
3. **Snapshot retention.** The daily snapshot is kept 6 days (`../../CLAUDE.md` rule 6); S2 and the U store need a
   copy pinned for the study, outside the pruned directory.
4. **Client version.** Claude Code changed tool-denial behaviour between 2.1.319 and 2.1.332
   (`../../use-studies/PREREGISTRATION.md` §3); the version is recorded per run and pinned for the confirmation.
5. **Quota.** Whether the subscription allowance covers the confirmation at the measured cost per run.

## 5. Risks

The three largest:

1. **The tasks do not represent real need, and the lab over-predicts again.** The T2 text gained +0.46 in the lab and
   searched in 2 of 38 real sessions (PROTOCOL §0). Synthetic tasks written from chunks are memory-shaped and
   lexically close to their source; the skill-eval bank selected the current text; the owner-anchored bank is small.
   Mitigation: the need census, the anchor bank reported apart, stage F with a rule fixed before deployment, and the
   rule that U decides only the mechanism (C against B), never the field effect.
2. **The outcome is noisier or less valid than planned.** 7b's first-message primaries were invalidated by A/A noise
   (0.64-0.66 against 0.5); 30% of first messages were tool loading; the grader is strict on outdated facts, which is
   exactly the superseded stratum; a failing D could be a grading failure, not an absence of value. Mitigation:
   success as primary, per-task criteria frozen before runs, calibration and leakage gates, blind human sample with
   kappa ≥ 0.6, replicas for the noise floor, pilot before sizing.
3. **Private text leaks into the public repository, a new provider or the telemetry.** Real requests, corpus facts
   and replies are the study's raw material. The existing query hash is an unsalted SHA-1 prefix; the search trace
   writes query text; this project once wrote five rows of raw query text by mistake (`../../CLAUDE.md` rule 12).
   Mitigation: data directory outside git with two hashed copies, only hashes and aggregates committed, a schema test
   that fails on any text field or query hash, Gemini as the only extra provider, no host names in files.

Others, smaller: arm mechanics confound (the C checkpoint adds a turn and latency; D's channel differs from search
results, which C′ resolves); production interference if a run opens the live database (G6); quota exhaustion
mid-run (state `not_executed`, never imputed); the brief toggle of V-live is a production change and needs its own
review.

## 6. Feasible as stated?

Yes, with three adjustments the draft already makes: non-inferiority of task success for brief withdrawal is not
reachable on live traffic (about 47 non-heartbeat turns a week, 156 in 23 days, and no outcome grader), so V-live decides on tokens and
guardrails; correct first action is secondary, not primary; and tasks reconstructed from past sessions are clean only
when collected prospectively with the store as of each session.
