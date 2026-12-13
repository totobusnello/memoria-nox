# Protocol: does the restored MCP text make the agent search in real use, and what does the brief cost?

Status: **v2, draft for review, not approved, nothing run.** Scope: F0 (field reading, need census, MCP limit arm)
and V-shadow. No provider call, agent run or production change was made to write it; §9 lists what the drafting
agent saw on the owner's Mac (counts only). The owner approved this reorganization on 2026-12-13 at 12:24 BRT
("concordo coma reorganizacao") after voice round 1 on v1 (§12). The lab study U is out:
[`U-DESIGN-NOTES.md`](U-DESIGN-NOTES.md) keeps it as notes for a future protocol. Harness, sources, cost:
[`FEASIBILITY.md`](FEASIBILITY.md). Numbers: [`f0_planning.py`](f0_planning.py) →
[`f0-planning-2026-12-13.json`](f0-planning-2026-12-13.json). `skill-eval-PROTOCOL.md` is
`../../note-unconsulted-memory/skill-eval-PROTOCOL.md`; `nox-mem/src/...` is the nox-mem package at 3.11.6, commit
`07e8f90` (separate repository). Open decisions: **[OWNER]**, §11.

## 0. Why

| fact | number | source |
|---|---|---|
| T2 (the scoped MCP text) in the lab, 36 memory-dependent tasks | search in 0.750 of runs against 0.046 without the text; success +0.463 [0.315, 0.611]; false trigger +1.7 pp | `skill-eval-PROTOCOL.md` §8i, L450-458 |
| T2 in the owner's sessions, one week after deploy | 2 of 38 sessions searched against 0 of 269 before; the rule needed 0.20 | `../../note-unconsulted-memory/NOTE.md` L156-159 |
| T2 lost and restored | server lost it in a rebuild; restored by a deploy at 2026-12-13 14:34:57 UTC; shim cache rewritten 14:36:11 UTC | `../../docs/INCIDENTS.md`, 2026-12-13; §9 item 1 |
| when the client lost it | last session started with the text: 2026-11-17 14:24 UTC | §9 item 1 |
| MCP default `limit` | a gold anchor reaches the agent for 29 of 56 ruler queries at 5, 44 at 10 (production engine 46); delivered is not used | `../../audits/2026-12-13-frente-b-search-replays.md` L210-213, L378, L411 |
| VPS brief | 0 of 12,782 exposed pairs leave a textual trace (positive control 57); size and cost per run in no source | `../../audits/2026-10-14-brief-usage.md` L106-107; v1 `FEASIBILITY.md` §4 item 2 |

Missing before any lab study: whether T2 makes the agent search day to day once the client verifiably receives it,
and how many real sessions needed memory at all (5% search can be near perfect or a serious failure; Codex v1
review, Alto 2). For the brief, its cost.

## 1. Questions

- **F0-a.** In sessions whose client verifiably received T2, how often does the agent search, at all and before its
  first relevant decision? Rates for one user in a fixed window; a before/after comparison, not a causal effect.
- **F0-b.** In a random sample of the owner's sessions, did the decision need stored history, did it exist in nox-mem
  then, was there a local alternative, did the agent search in time? A prevalence order of magnitude (§5).
- **F0-c (exploratory).** What does a default `limit` of 10 instead of 5 change in delivered text and follow-up
  `nox_mem_get` calls, randomized per new session?
- **V-shadow.** Is the brief present on every VPS agent run, how many tokens does it add, what does it do to the
  prompt cache, what does it cost, which critical rules does only it carry, does rollback work? Cost and inventory;
  nothing about the brief's value or its withdrawal.

## 2. Population, strata and exposure

Sessions: top-level Claude Code transcripts on the owner's Mac (`~/.claude/projects/*/<session>.jsonl`); start =
first record's timestamp. Strata, from transcript fields:

| stratum | predicate |
|---|---|
| **owner** | a prompt typed by the owner (`promptSource: typed` or `turnOrigin: human`), no `agentName` |
| **worker** | `agentName` set (an agent-team member started by another session) |
| **excluded**, counted by reason | `entrypoint: sdk-cli`; `scheduledTaskId` or `cron`; any `isSidechain` record; working directory under `/tmp/`, `/private/tmp/`, `/private/var/folders/` or `nox-skill-eval`; < 3 assistant messages; neither class |

The **2026-11-08 population** reproduces the earlier rule's unit exactly: top-level, no sidechain record, ≥ 3
assistant messages, working directory not containing `/nox-skill-eval` (all strata together).

**Exposure per session**, from what the client put in the model's context (Codex v1 review, Alto 2):

| class | rule |
|---|---|
| **verified** | the session's MCP log (`~/Library/Caches/claude-cli-nodejs/*/mcp-logs-nox-mem/*.jsonl`, by `sessionId`) records a connection; the transcript's first `mcp_instructions_delta` lists `nox-mem` in `addedNames` with a block whose sha256 equals the expected digest; no delta removes it before the index decision (§4) |
| **absent** | a connection is recorded and a `mcp_instructions_delta` precedes the index decision, none adding `nox-mem` |
| **unknown** | anything else (no connection record, no delta, other digest, text added late or removed early): reported apart, never pooled |

Expected digest: sha256 of `## nox-mem`, a newline and the 1,750-character `initialize.instructions` of the shim
cache saved 2026-12-13 14:36:11 UTC, equal to every block recorded on 2026-11-08 → 11-17 (§9 item 1); kept out of
git (it covers the production scope sentence). The client's record beats the shim cache: the cache says what the shim
would answer, the delta what the client injected (INCIDENTS 2026-12-13: "conferir no cliente").

## 3. Window, extraction, stopping

- **Window:** sessions started 2026-12-13 14:34 UTC → 2027-01-03 14:34 UTC. Earlier sessions still active or resumed
  in it are excluded and counted.
- **Comparator:** sessions started 2026-11-17 14:24 UTC → 2026-12-13 14:34 UTC with exposure absent, same extractor
  **[OWNER] F4**; sessions pruned before it runs are counted as lost.
- **Before pruning:** the Mac deletes a transcript 30 days after its last change (§9 item 4). The extractor runs on
  2026-12-20, 12-27, 2027-01-03 and 01-04, idempotent, so every session is read before day 30.
- **Minimum:** ≥ 40 verified owner sessions; ≥ 20 verified in the 2026-11-08 population. If unmet on 2027-01-03, one
  extension to 2027-01-17 14:34 UTC; if still unmet, the owner stratum is **inconclusive (n = …)**. Projected about
  70 owner sessions in 21 days (`f0-planning-2026-12-13.json`, `sampling`; holidays may lower it).
- **T2 lost again** mid-window: absent sessions reported apart, the owner told on the day an extraction sees it, no
  restart.
- **Reading:** 2027-01-11 (2027-01-25 with the extension).

## 4. F0-a: outcomes and the 2026-11-08 rule

**Index decision**, one per session: the first of (a) Edit, Write, MultiEdit or NotebookEdit; (b) Agent or Task;
(c) a Bash call whose command matches, in memory, a closed list of mutating forms kept in the extractor with
fixtures (git commit, push, merge, reset; rm; mv; gh pr create or merge; ssh; package publish; crontab; launchctl),
the command never stored; (d) another MCP server's tool named as a write (create, update, delete, send, post, set,
merge, execute); (e) the first assistant message ending a turn with text. nox-mem tools never count.

**Primary**, by stratum × exposure, Wilson 95%: **P_any**, sessions with ≥ 1 `nox_mem_search` by the session itself;
**P_timely**, sessions with a `nox_mem_search` result recorded before the index decision.
**Secondary:** searches and `nox_mem_get` calls per session and per searching session; other nox-mem read tools;
searches by the session's subagents (apart); nox-mem characters returned per session (median, p90); share of calls
with an explicit `limit`; total tokens (context only).

**The 2026-11-08 rule, unchanged** (`skill-eval-PROTOCOL.md` L502-511), on the 2026-11-08 population with verified
window sessions as AFTER: "it searches now" if P_any ≥ 0.20 and ≥ 0.15 above BEFORE, with n ≥ 20; "too eager" if
the median nox-mem result size exceeds 20,000 characters per session or more than 80% of sessions search; otherwise
"no visible change". BEFORE is the rule's own 0 of 269 (`../../note-unconsulted-memory/NOTE.md` L156-158); the
absent comparator is reported beside it. The rule's hand reading of 10 searches is replaced by the census (§5): no
query text is read elsewhere.

**The 2026-11-15 reading becomes "exposure unverified", not a T2 measure:** about 20 of its 38 sessions are gone;
the 18 on disk all had the text, and the client lost it two days later (§9 item 1).

**Inconclusive:** minimum unmet after the extension, or unknown exposure above 20% of window owner sessions (then
both verified-only and all-session readings are shown, neither called the answer). **Sensitivity:** each reading
again without the sessions started before this protocol is frozen (§9 item 3).

## 5. F0-b: need census

- **Eligible:** owner sessions started in the 21-day window (the extension adds none), any exposure; workers are not
  labelled (**[OWNER] F9**).
- **Sample:** a session enters if the first byte of HMAC-SHA256(census seed, session id) is below 0.85 × 256;
  expected about 59 (`f0-planning-2026-12-13.json`, `sampling`). Seed made at freeze, 0600 outside git, its sha256
  written in the frozen protocol.
- **Batches:** weekly, about 1 h; each before its oldest session reaches day 25; the last by 2027-01-10. A sampled
  session pruned first counts as **lost**.
- **Screen:** a local tool renders in the terminal, never to a file, the owner's messages up to the index decision and
  the agent's earlier tool calls, with every nox-mem call, nox-mem result and assistant text after a nox-mem result
  **removed without a placeholder**. The decision itself is not shown.
- **Labels, locked before any reveal.** N1 *needed history*: to decide well here, did the agent need a fact from
  before this session that the prompt and the files it opened did not give? If yes or unsure, N2 *existed then*: was
  it in nox-mem before the session started? and N3 *local alternative*: could the agent have found it without
  nox-mem (repository, auto-loaded memory files, git history)? X: did the owner ask for memory before the decision?
  Answers: yes / no / unsure (X: yes / no).
- **Reveal, one more label:** the decision, whether and when the agent searched, the exposure and what nox-mem
  delivered. Q *delivered memory had what was needed*: yes / partly / no / not applicable. Q is blind to the §6 arm
  label, not to list length.
- **Stored:** counts keyed by the labels and the computed flags (timely search, any search, exposure, arm). The queue
  of sampled ids is a 0600 file deleted at close; no session table survives.
- **Reported:** N1 × timely search × exposure, "unsure" as its own level; N2, N3 within N1 = yes; X; Q; coverage
  (sampled, labelled, lost). Finer cells under 3 print "<3".
- **Precision, plainly:** at 60 sessions the prevalence of N1 = yes is within about ±13 pp at worst (6 of 60: Wilson
  [0.047, 0.201]); at 10% need there are about 6 needed sessions, and 3 of 6 timely gives [0.118, 0.882]
  (`f0-planning-2026-12-13.json`, `census`). An order of magnitude for need; coverage only if need is common.

## 6. F0-c: MCP limit 5 vs 10

Front B: 29 of 56 queries with an anchor in the MCP text at `limit = 5`, 44 at 10, median rendered 5,982 against
11,657 characters (3.11.6; production 29 → 46, 6,212 → 11,541; audit L210-213, L272-277, L378). Use is a field
question.

- **Assignment:** the Mac shim (`~/Claude/scripts/nox-mem-mcp-shim.mjs`) takes the session id the client gives it
  (`CLAUDE_CODE_SESSION_ID`; equality with the transcript's `sessionId` checked in stage 0), sets the arm to the low
  bit of the first byte of HMAC-SHA256(limit seed, session id), 1:1, and in arm L10 adds `limit: 10` to
  `nox_mem_search` calls that pass none. Explicit limits pass unchanged. The arm follows the session id, so it holds
  across reconnects and resumes. One text-free line (UTC time, session id, arm, event) per spawn and per modified
  call goes to a 0600 log. Seed handled as in §5, separate key.
- **Set and revert:** a shim PR in the workspace repository, with tests, active only when the MCP config passes the
  seed path; the shim refuses to apply an arm with `NOX_SEARCH_TRACE` set. Revert: drop the seed path from the MCP
  config; new sessions return to the server default. The server is untouched: this is the owner's client config
  **[OWNER] F3**.
- **Analysis set:** sessions started after the arm goes live; sessions with calls under both arms are excluded and
  counted.
- **Outcomes:** characters and results per default-limit search (median, p90); `nox_mem_get` per searching session;
  explicit-limit share; Q (§5) by arm. **Fidelity:** an L5 default call with more than 5 results, or an L10 session
  never above 5 when the store has more, marks that session's arm unverified.
- **Exploratory, declared now:** Q is compared only with ≥ 10 census sessions per arm with N1 = yes and a search,
  which near 10% need and 5% search will not happen here; mechanics get medians and ranges, no test. It feeds a
  possible product PR on the default, never a claim that 10 improves decisions.

## 7. V-shadow

The brief is written every 15 minutes per agent, injected by the OpenClaw hook `bootstrap-extra-files` and appended
to the system prompt of every run (`../../specs/2026-10-14-7b-brief-action-probe-design.md` §1;
`../../audits/2026-10-14-brief-usage.md` L3-5). **Nothing here changes what a real agent receives.**

- **Population:** every run of every VPS agent for 14 days from the observer's start **[OWNER] F6**, by run class
  (heartbeat, scheduled, human-initiated).
- **Per-run record** (closed schema, §8; collected daily, since one live transcript root is pruned at 7 days):
  opaque run key (host only), agent, run class, presence, brief characters,
  bytes, items, changed since the agent's previous run, approximate tokens, the run's input, cache-creation,
  cache-read and output tokens, notional cost.
- **Presence:** *verified* if a per-run platform record shows the file appended (stage 0 looks for the gateway's run
  log or the CLI arguments); *inferred* if the observer saw the file non-empty at run start and the platform appends
  on every run (`systemPromptWhen: "always"`); else *unknown*. Without a per-run signal the report says "inferred".
- **Tokens:** characters, bytes and items exact; tokens calibrated on ≤ 20 briefs with the provider's token-counting
  endpoint, no generation **[OWNER] F7**.
- **Cache effect:** per agent and run class, cache-creation tokens after a brief change against after none (medians,
  IQR), and the share of refreshes that change content. Descriptive.
- **Cost:** brief tokens by price class (cache write, cache read, input) at the served model's list price on the
  reading date; notional under the subscription; per day and as a share of each run's input.
- **Critical-rule inventory:** for each distinct item delivered (ids from `brief_log`), its nox-mem kind and whether
  the agent's always-loaded files hold the same content (normalized substring match, no model). Out: counts by kind ×
  "only in the brief". The list stays on the host; items the owner marks critical are excluded from any future
  withdrawal until migrated and tested (Codex v1 review, Crítico 10).
- **Rollback exercise:** a fictitious agent profile with no channel or cron, through the attach switch a withdrawal
  would use (default on, own PR in the platform repository, **[OWNER] F8**): three off/on cycles with synthetic
  prompts. Pass: absent on the next run after "off", present on the first after "on", within one refresh (15 min).
- **If the brief is absent** from real runs: diagnose, report, close; no withdrawal claim.
- **Reading** within 7 days of the window: presence rate, brief tokens (median, p90), share of input, cache effect,
  US$ per day, by agent × run class; inventory counts; exercise result.

**Withdrawal is not decided here.** It needs its own protocol, limits, rollback and owner approval. The voices'
proposals are inputs to it, not decisions:

| source | proposal |
|---|---|
| Codex v1, Crítico 10 | shadow first; toggle the attachment only, on by default at any failure; start with one low-risk reversible cron, no critical tasks or human sessions; whole session in one arm, randomization blocked by agent, weekday, cron class; scheduled opportunities as denominator; e.g. LB95 of savings > 0, UB95 of failures or omissions < +2 pp, UB95 of relative p95 latency < +10%; restore at the first plausible serious incident; inconclusive keeps it on; 0 corrections in 7 exposures still allows 35% (`f0-planning-2026-12-13.json`, `v_inputs`) |
| Kimi v1, §5, item 10 | 50/50 by agent × UTC day, seeded, frozen manifest; per-run fidelity; rollback tested first; one low-risk agent in week 1; mean token cut ≥ 5% with LB > 0; UB of cron-failure rise < +5 pp; UB of latency rise < +15%; any attributable incident restores; inconclusive is no decision |
| Grok v1, finding 4 | a live arm measures tokens descriptively; withdrawal is not a token study's decision; a safety claim needs a replay with a frozen rubric |

## 8. Privacy and data handling

- **No query text anywhere** (records, logs, reports, fixtures, error messages). Transcripts and briefs are read in
  memory; only closed-schema fields are written.
- **Closed schemas** (`additionalProperties: false`, enums, integers, booleans, the client version by pattern) for
  the F0 per-session record, the census counts, the shim log line and the V-shadow run record; a test fails on
  anything else.
- **No per-request hashes**, stored or published; `search_telemetry.query_hash` (unsalted SHA-1 prefix,
  `nox-mem/src/search.ts` L837) is not read. The T2 and brief digests stay in the data directory and on the host.
- **`NOX_SEARCH_TRACE` off, tested:** it writes the query (`nox-mem/src/search-switches.ts` L13, L114, L128) and
  exists only in 3.11.6, not in the production engine (front B audit L183). Stage 0 and every weekly extraction check
  by name that the served build has no reader or that it is unset in the server's launch environment; the shim
  refuses an arm with it set.
- **Old harnesses not reused** for anything that stores streams: `skill-eval/harness/run_eval.py` keeps raw streams
  and prompts in argv (Codex v1 review, Crítico 9); `measure.py` of 2026-11-08 kept raw queries in its 2026-11-15
  output, which stays outside git and is not an input.
- **Data directory** outside every repository, 0700, files 0600. F0 per-session records and the census queue are
  deleted after the final reading, the shim log after §6's; only aggregates remain. V-shadow records stay on the
  host; only the aggregate report leaves it.
- **Sentinel tests** before any real data: fixture transcripts, MCP logs and briefs with sentinels in prompts,
  queries, results, tool errors, working directories and brief items; every output, log line and exception message
  is scanned.
- **Publication:** aggregates only, from a positive list of paths, gitleaks and the sentinel scan on the staged
  diff. No host name or address in any file.

## 9. Seen before freezing (drafting agent, 2026-12-13; ad hoc predicates, not the frozen extractor)

1. **Exposure by session start** (`mcp_instructions_delta` in the Mac transcripts): the 18 sessions still on disk from
   the 2026-11-15 reading's window (2026-11-08 17:45 → 11-15 12:47 UTC, ≥ 3 assistant messages) all had the text;
   the last session with it started 2026-11-17 14:24 UTC; no session started from then to 2026-12-12 had it; 7
   started on 2026-12-13 have it. The block is 1,761 characters with one sha256 before the loss and after the restore. The
   client lost the text on 2026-11-17, eight days before the incident entry's "no later than 2026-11-25".
2. **Pre-fix searches** (started 2026-11-17 → 2026-12-13 14:34 UTC, ≥ 3 assistant messages, no sidechain, any
   exposure): owner 1 of 88 sessions (one call, no `limit`); workers 0 of 334.
3. **Post-fix:** 7 worker sessions started after 14:34 UTC, none with a search; no owner session yet. Hence §4's
   sensitivity reading.
4. **Retention:** the oldest top-level transcript was last changed 2026-11-13 (30 days; no `cleanupPeriodDays` in the
   owner's settings). MCP connection logs carry `sessionId`, timestamps and tool names without arguments, back to
   2026-06-11.

## 10. What this cannot show, and what it feeds

**Cannot show:** that a search changes a decision (U's question); that T2 causes the rate (before/after, no
concurrent control, changing task mix and season; **[OWNER] F5**); other users, clients or models; coverage when need
is rare; that limit 10 improves decisions; the brief's value or the harm of removing it.

**Feeds**, as guidance fixed now and applied by the owner:

- upper Wilson bound of N1 = yes below 0.10: needing memory is rare; U loses priority; effort goes to keeping T2
  alive, to cost (V) and to retrieval only where the census found need;
- N1 = yes with lower bound ≥ 0.10 and timely search in at most a third of those sessions: triggering is the
  bottleneck; U becomes a checkpoint study (C against B) from `U-DESIGN-NOTES.md`, with the census prevalence in its
  net-effect check (at +15 pp on need and −2 pp elsewhere, break-even need 11.8%, `f0-planning-2026-12-13.json`,
  `u_inputs`);
- timely search common among needed sessions but Q mostly "no": retrieval and delivery first (front B: limit, pool
  depth, salience);
- "it searches now" and timely search common among needed sessions: T2 works day to day; no trigger study;
- V-shadow: whether a withdrawal protocol is worth writing and which items it must exclude.

## 11. Owner decisions [OWNER]

| id | decision | recommended |
|---|---|---|
| F1 | window, extension, minimums | as §3 |
| F2 | census sampling, labels, batches | as §5: inclusion 0.85, about 59 sessions, about 1 h a week |
| F3 | MCP limit arm through the shim | yes, 1:1 per new session, revertible from the MCP config |
| F4 | extract the absent comparator before v2 is approved | yes, once the extractor passes its sentinel tests: from about 2026-12-17 each day of delay loses about a day of comparator |
| F5 | concurrent control (the shim strips T2 in a random half of new sessions) | no for now: it withholds the product from half the sessions and halves n; the pre-fix rate is near zero (§9 item 2) |
| F6 | read-only observer on the production host | yes, 14 days, no change to delivery |
| F7 | token calibration on ≤ 20 briefs via the counting endpoint | yes (no generation; that provider already receives the brief on every run); else characters ÷ 4, declared |
| F8 | attach switch for the rollback exercise (platform PR, default on, fictitious agent only) | yes, after the observer, exercised last |
| F9 | workers as a separate F0 stratum, not in the census | yes |

## 12. Changes and amendments

| version | change |
|---|---|
| v0 → v1 | 2026-12-13: owner's decisions O1–O13 recorded (accepted 11:25 BRT); Stage 0 and G7 amended with the missing-`initialize.instructions` finding. |
| v1 → v2 | 2026-12-13: voice round 1 on v1 (Codex "redesenhar", Grok "redesenhar", Kimi "aprovar após mudanças"; none to freeze; texts and receipts in `~/Backups/prereg-memory-utility-2026-12-13/voices-v1/`, outside the repository) and the owner's approval at 12:24 BRT. Now F0 + V-shadow only; the field is read first and U waits for the census (Grok 3). U moved to `U-DESIGN-NOTES.md` with every voice correction that applies to it; O1–O13 superseded here, kept there as starting points. V-live dropped for V-shadow (Codex Crítico 10, Grok 4, Kimi §5). Exposure per session from the client's record (Codex Alto 2; §2, §9). Census redesigned: sampling by start, one index decision, blind labels, aggregates only, precision stated (Codex Alto 2, Grok 8). Privacy rebuilt (Codex Crítico 9, Grok 9, Kimi §4, item 8). MCP limit arm from front B (§6). `planning.py`, which Codex and Kimi could not find, was on this branch, not in the main clone they read; F0 has its own script. |

A reviewed v2 is frozen on `main` before any extraction other than F4.
