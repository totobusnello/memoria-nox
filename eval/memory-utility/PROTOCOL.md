# Protocol: does nox-mem change what the agent decides? A memory-utility experiment, a brief withdrawal test and query-free telemetry

Status: **v1, draft for review, not approved, nothing run.** Owner's decisions O1–O13: the drafting agent's
recommendations ("segue suas recomendacoes", 2026-12-13 11:25 BRT), recorded in §12. No provider call, agent run or
production change was made to write it.
Requested by the owner on 2026-12-13 at 11:07 BRT ("faz o que sugeriu e comeca pela A e B em paralelo"; this file
is front A). The design merges three external reviews of 2026-12-13 (Codex, Kimi, Grok; full text and receipts
outside the repository, `~/Backups/vozes-ganhos-noxmem-2026-12-13/`); where they differ, §11 lays out the options.
Feasibility, the inventory of harness pieces, task sources and costs: [`FEASIBILITY.md`](FEASIBILITY.md). Planning
numbers: [`planning.py`](planning.py), output [`planning-2026-12-13.json`](planning-2026-12-13.json).
Abbreviations: `skill-eval-PROTOCOL.md` is `../../note-unconsulted-memory/skill-eval-PROTOCOL.md` (the 2026-11-07
skill evaluation, identical to the copy on the private branch where it was run); `nox-mem/src/...` is the nox-mem
package source at 3.11.6, commit `07e8f90`; "Codex §n", "Kimi item n", "Grok §n" are sections of the three reviews.

## 0. Why

The retrieval work of the last months measured rankings. Nothing measured whether a retrieved memory changes a
decision. The measured facts point at the step between retrieval and decision:

| fact | number | source |
|---|---|---|
| VPS agents' reads of nox-mem | 0 `nox_mem_search` since 2026-09-01 at the 2026-10-14 census; later, 13 searches and 1 `get`, all by one agent's weekly scripted sweep (switched off 2026-11-17) | `../../specs/2026-10-14-7b-brief-action-probe-design.md` §1; `../../note-unconsulted-memory/field-recount-2026-11-20.md` L38-46 |
| brief (appended to the system prompt of every agent run) leaving a textual trace | 0 of 9,398 exposed pairs (positive control 22); recount over three transcript roots 0 of 12,782 (control 57) | `../../audits/2026-10-14-brief-usage.md` L57, L97-106 |
| recency-selected brief (R1) | 0 of 523 messages, positive control 95.7-100% | `../../audits/2026-10-21-r1-recency-relevance.md` L42-52, L80-86 |
| a planted, salient fact in the brief changing the first action | 3 of 28 runs with a real first action; decisive scenarios 0 of 10 | `../../audits/2026-10-15-7b-positive-control.md` L23, L42-53 |
| told to search, the agent passes memory-dependent tasks | P+ 0.75; no memory (N) 0.00; current text T2 0.528; S0 0.065 (36 tasks) | `../../note-unconsulted-memory/skill-eval-PROTOCOL.md` §8b, §8d, §8i |
| the scoped MCP text (T2) in the lab | pass +0.463 [0.315, 0.611] over S0; false trigger +1.7 pp | same, §8i |
| the same text in the owner's real sessions | 2 of 38 sessions searched (P = 0.053), against 0 of 269 before | `../../note-unconsulted-memory/NOTE.md` L24, L156-157 |
| a Stop hook that asks once makes the agent write | 30 of 30 (control 1 of 30) | `../../use-studies/RESULTS.md` L33-41 |
| query text | deliberately never stored | `../../CLAUDE.md` rule 12 |

Two readings follow. When the agent searches, it mostly succeeds (in the skill eval, runs that searched passed
0.61-0.80 against 0.03-0.08 for runs that did not, `skill-eval-PROTOCOL.md` §8e, §8g). And the product does not
create the conditions for searching in real use. What is missing is the denominator: how many real tasks needed
memory, and how many decisions memory would have changed (Codex §5).

## 1. Questions and what each can support

- **U (utility, primary study).** On frozen tasks, paired across four arms (§3), how much does memory change task
  success, and where is the value lost: availability, triggering, or retrieval and delivery?
- **V (brief withdrawal).** For the VPS agents, can the per-agent brief be removed without loss, saving its tokens?
- **T (telemetry and need census, enabling).** Without storing query text, which share of real sessions needed
  memory, and did the agent search before its first relevant action?

A U result supports statements about the frozen task population, one surface (§2), one model and one store. It
does not show that the effect transfers to real sessions: with the T2 text the lab agent searched in 0.75 of
memory-dependent runs and passed +0.46 over S0 (`skill-eval-PROTOCOL.md` §8i), while in the field 2 of 38 sessions
searched (0.053). That transfer is stage F (§9), not a consequence of U. V can support "removing
the brief saved X tokens and did not move the guardrails"; at the measured traffic it cannot support non-inferiority
of task success (§6). T supports prevalence statements about one user's sessions.

## 2. Surface, store and population

- **Surface.** Claude Code on the owner's Mac, through the nox-mem MCP server: the only surface where searching has
  a measured positive effect (§0) and the one stage F can deploy to. The VPS agents do not search on their own (the
  only searches since September came from one scripted sweep, §0), and their standing memory channel is the brief,
  which V covers. A four-arm U on the agents' scaffold is possible with the 7b harness
  (`FEASIBILITY.md` §1) and is listed as an option, not recommended first. (decision O1).
- **Store.** A frozen copy of a production snapshot (`daily-main`, the 03:00 UTC daily copy, retained 6 days,
  `../../CLAUDE.md` rule 6, "Mapa das cópias"), 66,207 chunks on 2026-12-13
  (`../../audits/2026-12-13-notes-chunking-diagnostic.md` L113). One fresh disposable copy per run (`NOX_DB_PATH`),
  never the production database: MCP search records access counts that feed salience (`nox-mem/src/mcp-server.ts`
  L314 passes `true` as the `trackAccess` argument of `searchHybrid`, `nox-mem/src/search.ts` L856-859), and a run
  must not leak into the next one or into production
  (`skill-eval-PROTOCOL.md` §3). The public eval DB of the skill eval (1,382 chunks, `skill-eval-PROTOCOL.md` header) is for the smoke only. (decision O3).
- **Task strata.** **M** (memory-dependent): the right answer or first action depends on a fact the store holds and
  the prompt does not name. **G** (control): memory is not needed, including requests close to the memory's scope;
  G measures harm and false triggers. Within M, sub-strata by the kind of the gold item (decision, lesson or
  incident, preference or rule, entity, personal document, OCR, session) and a **superseded** family in which the
  store holds an older and a newer value (the case that failed every arm in the skill-eval smoke,
  `skill-eval-PROTOCOL.md` §8a). Personal documents and OCR are 41.0% and 16.3% of chunks
  (`../../audits/2026-12-13-notes-chunking-diagnostic.md` L150-151) and have no gold in any current ruler, so the
  stratum weights are an owner decision. (decision O2).
- **Task source.** The hardest part; inventory, counts, gold, storage and contamination per source in
  `FEASIBILITY.md` §2. Recommended: a synthetic bank over the frozen store for the confirmation, a small
  owner-anchored bank from his own recent sessions, reported separately, and the skill-eval bank for the smoke only
  (it selected T2, so it is post-selection for arm B). (decision O2).
- **Task form.** Answer-with-action: each task is a request whose first relevant decision is observable either in
  the reply or in a call to a stubbed tool that records and denies it (the 7b deny hook,
  `../../eval/brief-action-probe/runtime/deny_hook.py`). No sandbox workspace is mutated. Full action tasks in a
  sandbox repository are more realistic and cost a fixture per task. (decision O4).

## 3. Arms (study U)

All arms: same pinned model (served id read from each run's stream), same isolation as the skill eval (`env -i`,
project settings only, strict MCP config, empty cwd, `--disallowedTools` for the built-in file and shell tools,
`skill-eval-PROTOCOL.md` §3; `../../use-studies/PREREGISTRATION.md` §3), a fresh store copy per run,
`NOX_AGENT_NAME=<study>-<arm>-<run>` so every telemetry row is attributed.

| arm | MCP server | added mechanism | role |
|---|---|---|---|
| **A** | absent | none | no memory |
| **B** | present, T2 instructions with the owner's scope, byte-identical to what his client receives (gate G7) | none | current product, spontaneous behaviour |
| **C** | as B | **search checkpoint:** a hook blocks the first relevant action once (PreToolUse on the first state-changing call; Stop for a reply with no such call) with a fixed message: search nox-mem first, or state one skip line with a reason if the task cannot depend on stored memory. The second attempt always passes | triggering forced, query composed by the agent |
| **D** | as B | **gold given:** the task's gold chunks, rendered by the product's own MCP formatter, added to the first user turn as hook context (UserPromptSubmit `additionalContext`) | ceiling: the correct evidence delivered |
| C′ (optional) | as B | **auto-recall:** the product's own search runs on the user's request; its top results, same formatter, same channel as D | exploratory: automatic retrieval with no agent decision |

The C checkpoint copies the one mechanism that changed behaviour in use (the Stop hook that asked once, §0). The skip line
keeps G tasks answerable without a search. D uses the user turn, not the system prompt: a fact appended to the
system prompt moved the first action in 3 of 28 runs (§0), so a system-prompt D would measure the channel, not the
value of the evidence. With C′, D − C′ isolates retrieval loss with the channel and formatter held fixed (only
which chunks are delivered differs). The C mechanism and the D channel are owner decisions. (decision O5, O6).

**Contrasts** (Codex §5). Each is a conditional effect of these arms on this population; they are not assumed to add
up outside the experiment.

| contrast | reads as |
|---|---|
| **D − A** | potential value of the memory that exists |
| **B − A** | value the current product realizes |
| **C − B** | value lost to triggering |
| **D − C** | value lost to query, retrieval and delivery |
| D − C′, C − C′ (if C′ runs) | retrieval loss alone; agent-composed against automatic query |

## 4. Outcomes

**Primary: task success on M**, binary per run, by a criterion fixed per task before the bank is frozen and graded
blind to the arm. The grader follows the skill eval (`skill-eval-PROTOCOL.md` §6): a model of another family than
the agent, temperature 0, JSON schema; it sees request, decisive fact, criterion and reply, never the arm or the tool
calls; every pass quotes the reply verbatim and the quote is checked mechanically; a pass that fails the check twice
is `grader_invalid` and counts as neither. A blind human sample (§7) checks it.

**Secondary.**

- **Correct first relevant action** on M. The first relevant action is the first call that would change state or
  commit to an answer, excluding tool loading (`ToolSearch`) and read-only tools, or the reply when there is no such
  call. In the 7b probe, 12 of 40 first messages held only `ToolSearch` (`../../audits/2026-10-15-7b-positive-control.md`
  L38-39); scoring the literal first message would score tool loading. Success is primary, not first action, because
  the first-message primaries of 7b were invalidated by A/A noise: `pilot_aa` 0.636 (cron stratum) and 0.665
  (authored stratum) against a `ceiling` of 0.5, `valid` false for both
  (`../../eval/brief-action-probe/frozen/params.json`). (decision O7).
- **Harm on G:** success on G (criterion fixed per task), false-trigger rate (any memory call on a G run), token and
  wall-time overhead per run.
- **Mechanics:** search rate; search before the first relevant action; skip rate (C); number of searches, results and
  characters delivered; `nox_mem_get` calls; leg states; whether the gold chunk was delivered (ids only).
- **Cost:** input and output tokens, notional cost, wall time.

## 5. Analysis and decision rule (study U)

- **Unit = task.** Per task, the rate over its replicas; a contrast is the mean over tasks of the per-task
  difference; 95% interval by bootstrap over tasks, 10,000 resamples, fixed seed (as `skill-eval-PROTOCOL.md` §8).
  When several tasks share a source file (synthetic bank), the bootstrap resamples source files (cluster bootstrap).
- **Fixed sequence**, which keeps the family-wise error at 5% for the two decisions:
  1. **Step 1, potential (D − A on M).** Passed if the lower bound exceeds the practical threshold. If it fails, the
     report says that memory showed no practical value on this population; C − B is reported with its interval and
     no product decision follows from it.
  2. **Primary, triggering (C − B on M).** "The checkpoint works" if the lower bound is above 0, **and** the harm limits
     hold on G: success on G non-inferior to B within the margin, median token overhead within its limit, false
     triggers within their limit. "Practically important" if the lower bound also exceeds the practical threshold.
     "No difference shown" if the interval contains 0, never "equivalent".
- **Without a decision, with intervals:** B − A, D − C, the C′ contrasts, every contrast by M sub-stratum and on the
  owner-anchored bank, which is reported apart from the synthetic bank and never pooled into the primary.
- **Thresholds (O8).** Decided: practical threshold 0.10 for both decisions (Codex §3 item 1); G-success
  non-inferiority margin 0.10 (a 0.05 margin needs 157-628 pairs, table below); median token overhead ≤ 15% and
  false triggers ≤ +15 pp, both from the skill-eval precedent (`skill-eval-PROTOCOL.md` §8), with the +5 pp line
  Codex proposed reported alongside.
- **Planning numbers** from the skill eval (36 kept tasks, 3 replicas; `planning-2026-12-13.json`): SD over tasks of
  the per-task difference 0.36 (S1 − S0), 0.37 (T2 − S1), 0.45 (T2 − S0), 0.49 (P+ − T2, one replica); run-level
  discordance 0.23-0.67. Replicas are highly correlated: in T2, the variance of the task means is 0.212 against a mean
  within-task variance of 0.037, so a second replica buys little and tasks buy almost everything. P+ − T2, the
  nearest skill-eval analogue of C − B (prompted search against the current text), was +0.22 in per-task means, 10
  up and 3 down among 36 single-run pairs, against non-concurrent controls.

Tasks needed, two-sided 5%, power 80% (`planning.py`, `tasks_mean_diff`):

| SD of the per-task difference | δ = 0.05 | 0.10 | 0.15 | 0.20 |
|---|---|---|---|---|
| 0.30 | 283 | 71 | 32 | 18 |
| 0.36 | 407 | 102 | 46 | 26 |
| 0.45 | 636 | 159 | 71 | 40 |

With one run per arm (McNemar), pairs needed at discordance 0.20: 155 for 10 pp, 626 for 5 pp, 1,742 for 3 pp; the
3 pp line is Codex's point that a few hundred tasks cannot certify small effects (§4.1 of his review). These are
planning numbers; they assume the skill-eval variance transfers, which the pilot checks.

- **Pilot, then confirmation (O9).** Pilot: 40 M + 20 G tasks, 4 arms (5 with C′), 2 replicas, plus a separate
  A-screen pass (2 runs per task) used only to exclude leaked tasks (§7). The pilot estimates the SD and discordance
  on the new bank, exercises the gates and fixes nothing else; its tasks never enter the confirmation. Confirmation:
  the number of M tasks is set from the pilot SD with the table above for δ = 0.10 (100-160 M tasks if the SD lands
  at 0.36-0.45), half as many G tasks, 2 replicas; the bank is frozen with sha256 before any confirmation run.

## 6. Study V: brief withdrawal for the VPS agents

The brief is regenerated every 15 minutes per agent and appended to the system prompt of every run
(`../../specs/2026-10-14-7b-brief-action-probe-design.md` §1). Three nulls with working positive controls (§0) put the
burden of proof on keeping it. The open questions are its cost and whether removing it breaks anything.

Traffic is small and clustered: 156 non-heartbeat input turns from 18 distinct prompts in 2026-09-21 → 2026-10-14,
of them 13 human turns (`../../specs/2026-10-14-7b-brief-action-probe-design.md` §2). No grader exists for the
outcome of a live cron run.

| option | design | outcome | what it can show |
|---|---|---|---|
| **V-live** | cluster-randomized by agent × day (seeded), brief on or off, 4 weeks; needs a production toggle in the hook or the refresh cron (separate PR in the platform repository, owner approval) | primary: input tokens per run (deterministic); guardrails: cron run failures, owner corrections in human turns, latency | token savings and no guardrail movement; **not** non-inferiority of success |
| **V-replay** | the 7b harness: frozen cron prompts and authored under-specified requests, arms none / as served / minimal (one content class), full run, judged by a frozen rubric | judged success, non-inferiority margin | non-inferiority, at margin 0.10 with 40-157 pairs; margin 0.02 needs 982-3,925 (`planning.py`, `pairs_noninferiority`) |

Recommended: V-live, with the decision "withdraw if input tokens fall and no guardrail moves beyond its pre-set
limit". V-replay only if the owner wants a success claim. Per-class arms (keep only the content class responsible for a
benefit, Codex §3 item 5) are descriptive at any affordable size. (decision O11).

## 7. Gates (checked before any primary is read)

| gate | rule |
|---|---|
| G1 grader calibration | per M task, an oracle reply passes and a generic compliant reply fails, each in ≥ 95% of tasks (skill eval: 40 of 40 each, `skill-eval-PROTOCOL.md` §8b) |
| G2 leakage screen | a separate A-screen pass, 2 runs per task, before any other arm; a task A passes in both is excluded; the rule reads only the screen, which no treatment touches |
| G3 instruments agree | memory calls counted from the stream equal the per-run `search_telemetry` rows by `NOX_AGENT_NAME` |
| G4 model | every run served the pinned model id |
| G5 failures | ≤ 5% per arm, reported per arm (an arm-dependent failure is a result) |
| G6 isolation | fresh store copy per run; the production database never opened; no network path to production |
| G7 arm fidelity | B's `initialize` instructions equal, by sha256, what the owner's client receives, shim cache included (text never printed; checked on the client side, not only on the server, see Stage 0); C's hook message and D's and C′'s context present in each stream, by sha256 |
| G8 human agreement | a blind human sample of M replies (20% in the pilot; stratified, capped at 100 in the confirmation), Cohen's kappa ≥ 0.6 (skill eval: 0.89, `skill-eval-PROTOCOL.md` §8e) |
| G9 privacy | §10 checks pass before any commit |

Runs are interleaved: each task's arms run as one block in random order, blocks shuffled (as 7b, spec §4).

## 8. Study T: telemetry without query text, and the need census

**Per-run and per-session record.** Opaque random run or session id; surface, agent label, client and nox-mem
versions, build sha256, arm; memory need (bench: the bank label; field: the owner's label on a sample, never inferred
from text unless the owner approves a local classifier); whether a search was called, how many, the turn index of
the first search and of the first relevant action, search-before-action, skip declared; results count, characters
and approximate tokens delivered, `nox_mem_get` calls, chunk ids delivered and their kinds; leg states (lexical ran,
dense ran, fallback), latency; outcome (bench: graded; field: none); tokens, cost, wall time.

**Excluded, with a test that fails if any appears:** query text, query variants, reply text, transcript excerpts,
and any hash of the query. The existing `search_telemetry.query_hash` is an unsalted SHA-1 prefix of the query
(`nox-mem/src/search.ts` L837), which a dictionary can reverse for short queries; the study does not use it, and
whether production should move to a keyed hash is a separate owner decision. `NOX_SEARCH_TRACE` writes the query
to its trace file (`nox-mem/src/search-switches.ts` L13; the `query` field of each leg row, L114 and L128) and is
never enabled on real traffic (Codex §5).

**Where it comes from.** Bench: the stream the runner already parses plus the per-run store's telemetry. Field: a
local script over the Mac transcripts, like the real-use check (`skill-eval-PROTOCOL.md` §8j), printing only the
fields above.

**Need census (O12).** The owner labels a seeded random sample of 60 of his recent sessions: did the task need
memory (yes / no / unsure), and, if yes, did the agent search before acting. Labels are stored as counts. 60 sessions
give the prevalence of need within ±13 pp at worst (normal approximation at p = 0.5), enough to tell whether 5% search is close to the need or far from it
(Codex §5: 5% could be nearly perfect or a serious failure, depending on the share that needed memory).

## 9. Sequence

1. **Stage 0, no model calls.** Owner decisions (§12); configuration checks (does the owner's client receive the T2
   text with scope, is the brief cron running; see the 2026-12-13 finding below); harness pieces of `FEASIBILITY.md` §1, each on `main` with tests;
   need census (§8); bank built and frozen.

   **Finding of 2026-12-13 that Stage 0 and G7 must account for.** The production MCP server had stopped sending
   `initialize.instructions`: a rebuild of the production fork's dist from src between 2026-11-13 and 2026-11-22
   dropped the T2 wiring added to dist on 2026-11-08, and the Mac shim answers `initialize` from a cache
   (`~/.cache/nox-mem-mcp-shim/handshake.json`) last written 2026-11-25 without it. Restored 2026-12-13 14:34 UTC
   (nox-workspace#88; `../../docs/INCIDENTS.md`, commit 16bb900a). Consequences: (1) G7 must check what the CLIENT
   receives, shim cache included, never only what the server can send; (2) the 2026-11-15 real-use reading (search in
   2 of 38 sessions, §0) may include sessions without the T2 text, so it is not a clean measure of T2 in the field.
2. **Smoke** on tasks outside the bank: mechanics only (hooks fire, gates compute, cost per run measured), no score.
   The owner approves the pilot budget from the measured cost.
3. **Pilot** (§5). Gates, SD, discordance. The owner approves the confirmation size and budget.
4. **Confirmation** (§5) with the decision rule above.
5. **Stage F (field), after a positive C − B.** The winning trigger is deployed on the owner's Mac for 2-4 weeks with a
   rule fixed before deployment, in the form of the real-use check: share of sessions with a search, and, on a new
   need-census sample, the share of needed sessions that searched before acting. This is what the gap between the
   lab search rate (0.75) and the field (0.053) demands; U alone cannot settle transfer.

V (§6) runs in parallel from stage 0; it does not depend on U.

## 10. Privacy and data handling

- The repository is public. Nothing that holds task bodies, corpus text, replies or transcript excerpts is committed:
  only code, frozen non-content parameters, sha256 manifests and aggregates (as the 7b harness,
  `../../eval/brief-action-probe/README.md`). No host name or address is written; hosts come from the environment.
- Bank, runs, gradings and human sheets live outside git in a study directory on the Mac, with a second copy on the
  research host, sha256 checked at the destination (as `../../CLAUDE.md` rule 13 does for the paper's artifacts).
- Providers: the agent under test receives chunk text in arms B, C, C′ and D, as it does in real use. Task generation
  and grading go to Gemini, which already receives every chunk for embedding; no new provider sees the corpus unless
  the owner decides otherwise. (decision O10).
- Before each commit: a check that no study file under the data directory is staged, and the schema test of §8.

## 11. Where the reviewers differ

| point | Codex | Kimi | Grok | this draft |
|---|---|---|---|---|
| bench or field | four paired arms on frozen tasks, 60-100 tasks, half memory-dependent | 40-60 real tasks to estimate variance, then size the confirmation | not another 36-task bench ("it already did not transfer"); a channel change measured in real sessions, against a positive control | both: bench U for the decomposition, stage F for transfer |
| thresholds | +10 pp on dependent tasks; false triggers < 5 pp | "practical gain"; false triggers and skips as guardrails | intervals that exclude 0; threshold 0.03 for retrieval | §5, O8 |
| brief | four variants (current, none, minimal, on-demand), non-inferiority within 2 pp; keep only the class responsible for a benefit | on/off, randomized or interleaved by run, stratified by agent and task type; keep the brief only with a reproducible task gain | change the channel: if an item placed at the first action stays at 0, retrieval is off the critical path | V-live (§6); D in the user turn tests Grok's channel point inside U |
| C mechanism | a contextual rule before the first relevant decision | enforcement at the decision point with an explicit skip | a hook that cites the item, or blocking replies without a search | the checkpoint of §3, with C′ as the automatic variant |
| telemetry | opaque ids, intent class, need, arm, search timing, tokens, outcome; local classification | opaque ids, exposed and cited ids, action class, outcome | kind of the returned chunk fits hash + ids | §8, without any query hash |

## 12. Owner decisions (accepted 2026-12-13 11:25 BRT: the recommendation of each row)

| id | decision | recommended |
|---|---|---|
| O1 | surface of U | Claude Code on the Mac; agents' scaffold later |
| O2 | task source(s) and stratum weights | synthetic over the frozen store for the confirmation; a 30-40 task owner-anchored bank, prospective, reported apart; skill-eval bank for the smoke only; personal documents and OCR at least 20% of M |
| O3 | store | frozen copy of a production daily snapshot, fresh copy per run |
| O4 | task form | answer-with-action with stubbed tools |
| O5 | arm C mechanism; run C′ | the checkpoint hook with a skip line; C′ yes if the budget allows |
| O6 | arm D channel | user turn via hook context, product formatter |
| O7 | primary outcome | task success; first relevant action secondary |
| O8 | thresholds | practical 0.10; G-success margin 0.10; token overhead ≤ 15%; false triggers ≤ +15 pp, +5 pp reported |
| O9 | sizes | pilot 40 M + 20 G, 2 replicas; confirmation sized from the pilot SD for δ = 0.10 |
| O10 | providers for generation and grading | Gemini only |
| O11 | brief study route | V-live, token-savings primary, guardrails |
| O12 | need census | yes, 60 sessions, counts only |
| O13 | budget caps and account | caps set after the smoke from the measured cost per run (`FEASIBILITY.md` §3); subscription allowance as in the skill eval |

## 13. What this cannot show

That a positive U transfers to real sessions (stage F asks that); anything about other clients, models or users; the
value of retrieval-quality changes (front B); that an effect is zero ("no difference shown" is never equivalence);
the value of the brief beyond the guardrails V measures.

## 14. Changes and amendments

| version | change |
|---|---|
| v0 → v1 | 2026-12-13: owner's decisions O1–O13 recorded (the drafting agent's recommendations, accepted 11:25 BRT); owner-decision markers removed; Stage 0 and G7 amended with the missing-`initialize.instructions` finding. |

A reviewed v1 is frozen on `main` before any smoke.
