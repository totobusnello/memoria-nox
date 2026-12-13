# Protocol: how often does the agent search nox-mem in real use once the client verifiably receives the MCP text, and what does the brief cost?

Status: **v2.1, draft for review, not approved, nothing run (F4 extraction under lock, see §9.2).** Scope: F0
(field reading, need census, MCP limit arm) and V-shadow. No provider call, agent run or production change was made
to write it; §9 lists what the drafting agents saw on the owner's Mac (counts only). v2.1 applies the union of the
changes required by voice round 2 on v2 (Codex, Grok, Kimi: all "freeze after changes"), each traced in §12, and the
owner's decisions of 2026-12-13 14:04 BRT ("aceita td pode seguir como sugeriu"): F7 no, F8 removed from this
protocol, F4 yes with a lock, the other decisions as recommended (§11). The lab study U is out:
[`U-DESIGN-NOTES.md`](U-DESIGN-NOTES.md) keeps it as notes for a future protocol. Harness, sources, cost:
[`FEASIBILITY.md`](FEASIBILITY.md). Numbers: [`f0_planning.py`](f0_planning.py) →
[`f0-planning-2026-12-13.json`](f0-planning-2026-12-13.json). Extractor: [`f0_extract.py`](f0_extract.py), schema
[`f0_record.schema.json`](f0_record.schema.json), rules [`f0_rules.json`](f0_rules.json), tests
[`tests/test_f0_extract.py`](tests/test_f0_extract.py). `skill-eval-PROTOCOL.md` is
`../../note-unconsulted-memory/skill-eval-PROTOCOL.md`; `nox-mem/src/...` is the nox-mem package at 3.11.6, commit
`07e8f90` (separate repository). Open decisions: **[OWNER]**, §11.

## 0. Why

| fact | number | source |
|---|---|---|
| T2 (the scoped MCP text) in the lab, 36 memory-dependent tasks | search in 0.750 of runs against 0.046 without the text; success +0.463 [0.315, 0.611]; false trigger +1.7 pp | `skill-eval-PROTOCOL.md` §8i, L450-458 |
| T2 in the owner's sessions, one week after deploy | 2 of 38 sessions searched; frozen BEFORE baseline 0 of 278 (0 of 269 still on disk at the 2026-11-15 re-reading); the rule needed 0.20 | `skill-eval-PROTOCOL.md` L502-511; `../../note-unconsulted-memory/NOTE.md` L156-159 |
| T2 lost and restored | server lost it in a rebuild; restored by a deploy at 2026-12-13 14:34:57 UTC; shim cache rewritten 14:36:11 UTC | `../../docs/INCIDENTS.md`, 2026-11-17 → 2026-12-13; §9 item 1 |
| when the client lost it | last session started with the text: 2026-11-17 14:24 UTC | §9 item 1 |
| MCP default `limit` | a gold anchor reaches the agent for 29 of 56 ruler queries at 5, 44 at 10 (production engine 46); delivered is not used | `../../audits/2026-12-13-frente-b-search-replays.md` L210-213, L378, L411 |
| VPS brief | 0 of 12,782 exposed pairs leave a textual trace (positive control 57); size and cost per run in no source | `../../audits/2026-10-14-brief-usage.md` L106-107; v1 `FEASIBILITY.md` §4 item 2 |

Missing before any lab study: how often the agent searches day to day in sessions whose client verifiably received
T2, and how many real sessions needed memory at their first consequential action (5% search can be near perfect or
a serious failure; Codex v1 review, Alto 2). This reading describes; it does not estimate what T2 causes (no
concurrent control, F5). For the brief, its cost.

## 1. Questions

- **F0-a.** In sessions whose client verifiably received T2, how often does the agent search, at all and before its
  first mutating action? Rates for one user in a fixed window, set beside sessions of the same extractor whose client
  did not receive it. An association over time, not a causal effect.
- **F0-b.** In a random sample of the owner's sessions, did the first mutating action need stored history, was a
  local alternative visible, did the agent search in time? An order of magnitude for one user's sessions in the
  window (§5), not for other weeks or users.
- **F0-c (exploratory).** What does a default `limit` of 10 instead of 5 change in delivered text and follow-up
  `nox_mem_get` calls, randomized per new session?
- **V-shadow.** Is the brief present on each VPS agent run (proven per run), how large is it, how does it associate
  with prompt-cache tokens, what is its notional cost, which delivered items have no normalized copy in the agents'
  always-loaded files? Cost and inventory; nothing about the brief's value, its withdrawal or a rollback.

## 2. Units, eligibility, periods, exposure

### 2.1 Unit and deduplication

The Mac has one transcript root (checked 2026-12-13): `~/.claude/projects/*/<session>.jsonl`. The unit is the
session id (the file stem, a UUID). The same id in more than one project directory is merged; records are
deduplicated by `uuid`; records whose `sessionId` is another session's (history copied into a resumed or forked
file) are ignored; subagent files under `<session>/subagents/` and `isSidechain` records count only as the session's
subagent searches. Start = the earliest timestamp among the session's own records. The three-root deduplication of
the VPS transcripts is §7's.

### 2.2 Eligibility

**Prospective (F0 and the census).** Only predicates known at the session's start, evaluated in this order; the
first match excludes the session, before any stratum is assigned:

| order | exclusion | predicate |
|---|---|---|
| 1 | `sdk_cli` | first `entrypoint` is `sdk-cli` |
| 2 | `scheduled` | the first prompt has `scheduledTaskId` or `scheduledFireId`, or `turnOrigin: scheduled` |
| 3 | `tmp_or_eval_cwd` | start working directory under `/tmp/`, `/private/tmp/`, `/private/var/folders/`, or containing `nox-skill-eval` |
| 4 | `no_first_prompt` | no prompt (a user record that is not meta, not a tool result, not sidechain) within the horizon (§3) |

Then, from the first prompt: **worker** if it carries `agentName`; **owner** if `promptSource: typed` or
`turnOrigin: human`; otherwise excluded as `no_class`. Excluded sessions are counted by reason.

**Historical, only to reproduce the 2026-11-08 population** (`measure.py` of 2026-11-08, read 2026-12-13): the whole
file; no record with `isSidechain`; ≥ 3 records of `type: assistant`; first working directory not containing
`/nox-skill-eval`; all strata together. These two post-start cuts select on events the exposure can change, so they
are used for that population and as a sensitivity reading (§4), never as F0 or census filters.

### 2.3 Periods (UTC, half-open)

| period | from | to | use |
|---|---|---|---|
| comparator | 2026-11-17 14:24 | 2026-12-13 14:34 | sessions with exposure absent (F4, §9.2) |
| transition | 2026-12-13 14:34 | 2026-12-13 14:37 | deploy 14:34:57, shim cache 14:36:11: excluded from both sides, counted |
| window | 2026-12-13 14:37 | 2027-01-03 14:34 | F0-a, census |
| extension | 2027-01-03 14:34 | 2027-01-17 14:34 | F0-a only, if §3's minimum is unmet |

### 2.4 Exposure, reconstructed in event order

Sources: the session's own `mcp_instructions_delta` attachments (what the client injected) and the nox-mem MCP
connection log lines (`~/Library/Caches/claude-cli-nodejs/*/mcp-logs-nox-mem/*.jsonl`, by `sessionId`; a line whose
text starts with "Connection established with" or "Successfully connected"; no other text is read). After each
delta the nox-mem state is: *added* with the expected digest, *added* with another digest, or *not present* (never
added, or removed; a removal and an addition in one delta are applied in that order).

**At an instant t**, exactly one class: **unknown** if no connection is recorded at or before t, or no delta precedes
t; otherwise **verified** (expected digest), **other_digest**, or **absent** (not present). P_timely uses the class at
the index decision (§4); a session without one is **no_index_decision**.

**Over the horizon** (§3), from the acting moments (each of the session's own tool uses at or after the first
connection): **verified** if every known moment is verified, **absent** if every one is absent, **time_varying** if
both occur, **other_digest** if any is, **unknown** if no connection or no delta falls in the horizon or no moment is
known. P_any uses this class. time_varying, other_digest and unknown are reported apart, never pooled.

**Unknown, extreme to extreme:** each F0-a rate of the window's owner stratum is recomputed with every unknown session
counted as verified and then as absent; both bounds are printed beside the verified-only rate.

### 2.5 Expected digest

Frozen privately before any extraction, from immutable client records, never from the mutable shim cache: the
sha256 of the UTF-8 block in `addedBlocks` that starts with `## nox-mem` and a newline (1,761 characters: the header,
the newline and the 1,750-character instructions), recorded by sessions started 2026-11-08 17:45 → 2026-11-17 14:24
UTC. `f0_extract.py freeze-digest` refuses unless those records give exactly one distinct digest of that length,
writes it to the data directory (`expected-t2.sha256`, 0600, never overwritten) and prints nothing else; the value
stays out of git (it covers the production scope sentence). Independent confirmations: the 2026-12-13 deploy check
computed the expected text from the 3.11.6 literal and the production scope without the deployed JS (INCIDENTS), and
§9 item 1 saw one digest before the loss and after the restore. The extractor never reads the shim cache; tests cover
a missing, empty, malformed or wrong digest and a stale cache.

## 3. Horizon, extraction, stopping

- **Horizon:** 24 h from the session's start. Events after it are ignored, resumed sessions included. A record whose
  horizon had not ended at extraction (`horizon_complete: false`) is extracted again at the next scheduled run; if
  the transcript is gone by then, it is reported apart as "horizon incomplete".
- **Calendar** (each run writes a new file; the reading takes, per session, the latest record with a complete
  horizon): comparator 2026-12-13 (F4, §9.2) and 2026-12-20 (completion); window 2026-12-20, 12-27, 2027-01-03,
  01-04; extension, if used, 2027-01-10, 01-17, 01-18. The Mac deletes a transcript 30 days after its last change (§9
  item 4); the extractor refuses to run if `cleanupPeriodDays` is below 30.
- **Lost:** a session whose nox-mem connection log starts in a period and which has no transcript is written as
  `lost` (eligibility not determinable) and counted. A session with neither a transcript nor a nox-mem connection is
  invisible; the report says so.
- **Minimum:** ≥ 40 window owner sessions with horizon exposure verified; ≥ 20 verified in the 2026-11-08 population.
  If unmet on 2027-01-03, one extension; if still unmet, the owner stratum is **inconclusive (n = …)**. Projected
  about 71 eligible owner sessions in 21 days, a lower bound since the prospective stratum drops the 3-message cut
  (`f0-planning-2026-12-13.json`, `sampling`; holidays may lower it).
- **T2 lost again** mid-window: such sessions fall into absent or time_varying, the owner is told on the day an
  extraction sees it, no restart.
- **Stage 0 is fail-closed** (`FEASIBILITY.md` §4): any failed check blocks the use of real data, F4's records
  included, until fixed. A predicate fixed after F4 voids the affected fields; sessions still on disk are extracted
  again, the rest are reported lost.
- **Pilot:** sessions used in stage 0 to calibrate the strata or index-decision classifiers are listed by id in the
  data directory (`pilot-ids.txt`), excluded from every main reading and counted.
- **Reading:** 2027-01-11 (2027-01-25 with the extension).

## 4. F0-a: outcomes and the 2026-11-08 rule

**Index decision**, at most one per session: the session's own first tool use within the horizon among (a) Edit,
Write, MultiEdit or NotebookEdit; (b) Agent or Task; (c) Bash whose command matches, in memory, the closed list of
mutating forms in `f0_rules.json` (git writes, rm, mv, cp, chmod, in-place edits, redirections into files, gh writes,
ssh, scp, rsync, publish, crontab, launchctl, kill, systemctl, sqlite3 writes, curl writes, `ship.sh`, `wt`), the
command never stored; (d) another MCP server's tool whose name carries a write token (create, update, delete, send,
post, set, merge, execute, write, edit, insert, upload, publish, remove, push, deploy). nox-mem tools never count. A
text turn is not a decision. Without one, P_timely does not apply: the session leaves its denominator and is counted.

**Search levels:** *attempted* (the session itself emitted `nox_mem_search`), *executed* (a result was recorded and is
not an error), *delivered* (executed with ≥ 1 result line), plus *error* and *unparsed* counts. A level is **timely**
when its event precedes the index decision in the total order (timestamp, file, line). A search emitted in the same
message as the decision has no result before it, so it is not timely-executed.

**Primary**, owner stratum, window, by exposure class: **P_any**, sessions with ≥ 1 attempted search in the horizon
(horizon class); **P_timely**, among sessions with an index decision, those with a delivered search before it (class
at the decision). Two-sided Wilson 95% for display; one-sided 95% exact bounds for §10. Beside them, the same rates
for the comparator's absent sessions from the same extractor: an association across periods, not an effect (F5).

**Secondary:** attempted, executed, error, unparsed and delivered searches; `nox_mem_get` and other nox-mem calls per
session and per searching session; searches by the session's subagents (apart); characters and result lines per
executed search (median, p90); share of calls with an explicit `limit`; total tokens (context only).

**The limit arm (§6) stays out of F0-a's sizes:** characters, result lines and `nox_mem_get` counts, and the
2026-11-08 rule, use only sessions in arm L5 or started before the arm goes live. P_any is assumed unaffected by the
arm, since the arm changes calls only after a search has been emitted (declared assumption).

**The 2026-11-08 rule, two readings, labels only (they route nothing in §10):**

1. *Historical.* Its own unit (the 2026-11-08 population, all strata, any exposure), AFTER = window sessions, BEFORE =
   the frozen 0 of 278 (`skill-eval-PROTOCOL.md` L502-511; 0 of 269 is the 2026-11-15 re-reading). "too eager" if the
   median per session of nox-mem result characters (`measure.py`'s size, sessions with none count as 0) exceeds
   20,000 or more than 80% of sessions search; else "it searches now" if the share searching is ≥ 0.20 and ≥ 0.15
   above BEFORE, with n ≥ 20; else "no visible change". "too eager" takes precedence.
2. *Adaptation.* The same thresholds on the window's owner sessions with horizon exposure verified, labelled
   adaptation.

The rule's hand reading of 10 searches is replaced by the census (§5): no query text is read elsewhere. **The
2026-11-15 reading becomes "exposure unverified", not a T2 measure:** about 20 of its 38 sessions are gone; the 18
on disk all had the text, and the client lost it two days later (§9 item 1).

**Inconclusive:** minimum unmet after the extension, or unknown exposure above 20% of window owner sessions (then
verified-only, the two unknown bounds and all-session readings are shown, none called the answer). **Sensitivity:**
each reading again without sessions started before this protocol is frozen (§9 item 3), and again within the
2026-11-08 population.

## 5. F0-b: need census

- **Eligible:** window sessions of the prospective owner stratum (§2.2; the extension adds none), any exposure,
  pilot sessions out. Workers are not labelled (**[OWNER] F9**): the census says nothing about need in worker
  sessions, and §10 does not read it as all need.
- **Sample:** a session enters if the first 4 bytes of HMAC-SHA256(census seed, session id), read big-endian, are
  below 3,650,722,201 = floor(0.85 × 2^32); inclusion 0.85 to nine decimals (v2's one-byte rule gave 218/256 =
  0.8516). About 60 expected, not guaranteed (`f0-planning-2026-12-13.json`, `sampling`). Seed made at freeze, 0600
  outside git, its sha256 written in the frozen protocol.
- **Batches:** weekly, about 1 h; each before its oldest session reaches day 25; the last by 2027-01-10. A sampled
  session pruned first counts as **lost**.
- **Where:** only in the owner's own interactive terminal, outside Claude Code and CI. The tool refuses when stdin or
  stdout is not a terminal or when `CLAUDECODE`, `CLAUDE_CODE_SESSION_ID` or `CI` is set; strips terminal control
  sequences from rendered text; clears the screen and scrollback between screens and at exit; never writes rendered
  text to a file. Terminal recording and session logging off is the owner's check, declared in the report. The viewer
  and the counts exporter are separate processes; the exporter receives labels and flags only.
- **Screens, each label locked before the next screen:**
  1. The owner's messages up to the index decision, no tool calls or results. **N1, need at the first index
     decision:** to make that decision well, did the agent need a fact from before this session that the owner's
     messages did not give? yes / no / unsure.
  2. The agent's earlier non-nox-mem tool calls *with their results*. Every nox-mem call, nox-mem result and
     assistant text after a nox-mem result is replaced by one neutral block of fixed length; a session without a
     nox-mem call gets the same block at a position drawn by the HMAC, so a gap does not reveal a search. **N3,
     local alternative:** could the agent have found it without nox-mem (repository, auto-loaded memory files, git
     history)? **N2b, owner believes it was in nox-mem then:** a belief, not existence. **X:** did the owner ask for
     memory before the decision? (N3, N2b: yes / no / unsure; X: yes / no.)
  3. Reveal: the decision, whether and when the agent searched, the exposure and what nox-mem delivered. **Q,
     delivered memory had what was needed:** yes / partly / no / not applicable. Descriptive; blind to the §6 arm,
     not to list length.
- **N2, existence (factual):** *existed* or *absent* only from a dated copy of the nox-mem database taken before the
  session's start, opened read-only (a `daily-main` backup, 6-day retention), never through the production search
  API, which writes telemetry; otherwise *not verifiable*. Expected mostly "not verifiable"; N2 routes nothing.
- **Stored:** counts keyed by the labels and the computed flags (timely levels, any search, exposure class, arm,
  pilot). The queue of sampled ids is a 0600 file deleted at close; no session table survives.
- **Reported:** N1 × timely-delivered × exposure, "unsure" as its own level; N3 and N2b within N1 = yes; N2; X; Q;
  coverage (sampled, labelled, lost, pilot). One labeller, who built the memory and took part in the sessions; no
  agreement statistic; the bias left by the placeholder is not measured. A cell below 3 prints "<3"; a second cell in
  the same row and column is suppressed whenever a margin or another table would let the first be recovered by
  subtraction, and a margin is printed only if no suppressed cell can be recovered from it.
- **Precision, plainly:** the census describes the window's eligible sessions; it is not extrapolated to other weeks.
  At 60 sessions the prevalence of N1 = yes is within about ±13 pp at worst (normal half-width at p = 0.5, key
  `prevalence_halfwidth_normal_p50`; 6 of 60: Wilson [0.047, 0.201]); at 10% need there are about 6 needed sessions,
  and 3 of 6 timely gives [0.118, 0.882] (`census`). Sessions of one project and nearby days are correlated, so the
  intervals are nominal; each batch is also shown alone.

## 6. F0-c: MCP limit 5 vs 10

Front B: 29 of 56 queries with an anchor in the MCP text at `limit = 5`, 44 at 10, median rendered 5,982 against
11,657 characters (3.11.6; production 29 → 46, 6,212 → 11,541; audit L210-213, L272-277, L378). Use is a field
question.

- **Assignment:** the Mac shim (`~/Claude/scripts/nox-mem-mcp-shim.mjs`) takes the session id the client gives it
  (`CLAUDE_CODE_SESSION_ID`; equality with the transcript's `sessionId` checked in stage 0, including a reconnect, a
  resume and a worker), sets the arm to the low bit of the first byte of HMAC-SHA256(limit seed, session id), 1:1,
  and in arm L10 adds `limit: 10` to `nox_mem_search` calls that pass none. Explicit limits pass unchanged. Seed
  handled as in §5, separate key.
- **New sessions only:** the shim applies an arm only if the session has no transcript yet or its first record is
  later than the go-live instant (it reads that first line's timestamp, nothing else); an older session that
  reconnects gets no arm and is logged `pre_live`.
- **Shim log**, closed and text-free, 0600: UTC time, session id, arm, event (`spawn`, `default_injected`,
  `default_l5`, `explicit_passthrough`, `pre_live`, `refused_trace`) and the integer limit sent.
- **Fidelity from the limit sent, not from result counts:** an L10 session is verified when every default-limit call
  in it was logged with 10 sent, an L5 session when none was injected; a session whose calls disagree with its arm is
  unverified.
- **Analysis by assignment:** every randomized session stays in its arm. Treated (≥ 1 default-limit call), untreated
  (no search) and contaminated (calls under both arms) are reported apart, never dropped. Searches update access
  signals that salience reads, so the arms share one store; declared, not modelled.
- **Set and revert:** a shim PR in the workspace repository, with tests (arm, new-session rule, log schema, revert,
  refusal), active only when the MCP config passes the seed path. The shim refuses to apply an arm when
  `NOX_SEARCH_TRACE` is set in its environment or its state cannot be read. Revert: drop the seed path from the MCP
  config; new sessions return to the server default. The server is untouched: this is the owner's client config
  **[OWNER] F3**.
- **Outcomes:** characters and result lines per default-limit search (median, p90); `nox_mem_get` per searching
  session; explicit-limit share; Q (§5) by arm.
- **Exploratory, declared now:** Q is compared only with ≥ 10 census sessions per arm with N1 = yes and a search,
  which near 10% need and 5% search will not happen here; mechanics get medians and ranges, no test. It feeds a
  possible product PR on the default, never a claim that 10 improves decisions.

## 7. V-shadow

The brief is written every 15 minutes per agent, injected by the OpenClaw hook `bootstrap-extra-files` and appended
to the system prompt of every run (`../../specs/2026-10-14-7b-brief-action-probe-design.md` §1;
`../../audits/2026-10-14-brief-usage.md` L3-5). **The observer changes no delivery, no file an agent reads and no
database row; installing its job is a host change approved under F6.** No rollback switch, attach switch or
withdrawal is part of this protocol (F8 removed by the owner, 2026-12-13): a future withdrawal protocol of its own
would need them.

- **Read-only, enforced:** SQLite is opened only by URI `file:<realpath>?mode=ro` after checking that the path exists
  (a missing path is an error, never a new database), with `PRAGMA query_only = ON`, or on a copy made with SQLite's
  backup API into the observer's directory. Brief files and transcripts are opened read-only. The observer writes
  only under its own 0700 directory; its test fails if it opens anything else for writing. It makes no MCP, API or
  CLI call that could update access counts, salience or telemetry.
- **Population and deduplication:** every run of every VPS agent for 14 days from the observer's start
  **[OWNER] F6**, by run class (heartbeat, scheduled, human-initiated). Transcripts of the three host roots (one live
  root pruned at 7 days, an archive keeping copies) are deduplicated by run key (agent, session id, request id);
  duplicates, retries and multi-message runs are counted. The denominator of expected runs comes from the gateway's
  schedule and heartbeat configuration, read-only, not from the transcripts; gaps between expected and observed runs
  are reported.
- **Per-run record** (closed schema, §8; collected daily): opaque run key (host only), agent, run class, presence
  class, brief characters, bytes, items, two change indicators against the agent's previous run (whole file; content
  without volatile metadata such as the generation time), approximate tokens, the run's input, cache-creation,
  cache-read and output tokens.
- **Presence, proven per run:** *verified present* if the run's own platform record (the system prompt or prompt
  snapshot recorded for that run) contains the brief version in force at the run's start, matched by the digest of
  the brief section (host only); *verified absent* if that record exists and lacks it; *inferred* if there is no
  per-run record but the observer saw the file non-empty at run start and the platform appends on every run
  (`systemPromptWhen: "always"`); else *unknown*. The file's existence alone never makes a run verified.
- **Tokens:** characters, bytes and items exact; tokens approximated as characters ÷ 4, declared as an approximation;
  no token-counting endpoint, no new provider, no brief sent anywhere (**[OWNER] F7 = no**).
- **Cache association:** per agent and run class, cache-creation tokens after a content change against after none
  (medians, IQR), and the share of refreshes that change content. Descriptive only.
- **Cost:** notional, under three price scenarios (all brief tokens as cache writes, as cache reads, as plain input)
  at the served model's list price on the reading date; per day and as a share of each run's input. The marginal cost
  or saving of the brief is **not identifiable** in this design (no run without the brief) and is not reported.
- **Inventory of delivered items:** for each distinct item delivered (ids from `brief_log`), its nox-mem kind and
  whether the agent's always-loaded files hold a normalized copy (substring match after normalization, no model).
  Out: counts by kind × {copy found, **no normalized copy found**}, plus items resolved, unresolved, ambiguous and
  colliding across agents. "No normalized copy found" is not semantic uniqueness. The list stays on the host. The
  owner reviews each item without a copy before any future protocol may use it as an exclusion; unresolved or
  indeterminate items the owner marks critical stay protected.
- **If the brief is absent** from real runs (verified absent): diagnose, report, close; no withdrawal claim.
- **Reading** within 7 days of the window: presence by class, brief size (median, p90), share of input, cache
  association, notional US$ per day by scenario, by agent × run class; inventory counts; coverage of expected runs.

**Withdrawal is not decided here.** It needs its own protocol, limits, rollback and owner approval. The voices'
proposals are inputs to it, not decisions:

| source | proposal |
|---|---|
| Codex v1, Crítico 10 | shadow first; toggle the attachment only, on by default at any failure; start with one low-risk reversible cron, no critical tasks or human sessions; whole session in one arm, randomization blocked by agent, weekday, cron class; scheduled opportunities as denominator; e.g. LB95 of savings > 0, UB95 of failures or omissions < +2 pp, UB95 of relative p95 latency < +10%; restore at the first plausible serious incident; inconclusive keeps it on; 0 corrections in 7 exposures still allows 35% (`f0-planning-2026-12-13.json`, `v_inputs`) |
| Kimi v1, §5, item 10 | 50/50 by agent × UTC day, seeded, frozen manifest; per-run fidelity; rollback tested first; one low-risk agent in week 1; mean token cut ≥ 5% with LB > 0; UB of cron-failure rise < +5 pp; UB of latency rise < +15%; any attributable incident restores; inconclusive is no decision |
| Grok v1, finding 4 | a live arm measures tokens descriptively; withdrawal is not a token study's decision; a safety claim needs a replay with a frozen rubric |
| v2 round (Codex 16, Grok, Kimi 8) | rollback exercised only in an isolated environment with synthetic content, or with a test that no real profile changes byte for byte; default on and fail-open |

## 8. Privacy and data handling

**Data flows:**

| flow | data | destination | change from today |
|---|---|---|---|
| F0 extraction | transcripts and MCP logs, read in memory | data directory on the Mac | new local files, closed schema |
| the owner's normal searches, L10 included | query text | the production nox-mem server, and the query-embedding call its engine already makes | none; L10 changes the result count only |
| search telemetry | `query_hash` (unsalted SHA-1 prefix, `nox-mem/src/search.ts` L837) per search | production `search_telemetry` | none: pre-existing, declared below |
| census | transcripts rendered on screen | the owner's terminal | nothing stored |
| V-shadow | briefs, host transcripts, `brief_log`, read-only | observer directory on the host | aggregates leave the host |
| token counting | none | none (F7 = no) | none |
| new provider | none | none | none |

- **No query text anywhere** this study writes (records, logs, reports, fixtures, error messages). Transcripts and
  briefs are read in memory; only closed-schema fields are written.
- **`query_hash` is pre-existing production telemetry, declared:** every search, the study's sessions included,
  writes it to `search_telemetry` as it did before; retention: no pruning of that table is known to this protocol
  (stage 0 records, read-only, the oldest row's date and whether any job prunes it); access: root on the production
  host and the nox-mem process. The study never reads the column and creates no per-request hash of its own. No
  production build change is made by this protocol to stop it (owner, 2026-12-13).
- **Closed schemas** (`additionalProperties: false`, enums, integers, booleans, UUIDs, UTC seconds, the client
  version by pattern) for the F0 per-session record (`f0_record.schema.json`), the census counts, the shim log line
  and the V-shadow run record; a record is validated before it is written; a test fails on any string field without
  an enum or a pattern.
- **`NOX_SEARCH_TRACE`:** it writes the query (`nox-mem/src/search-switches.ts` L13, L114, L128) and exists only in
  3.11.6, not in the production engine (front B audit L183). Stage 0 and every weekly extraction fail if the variable
  is set in the server's launch environment, if the served build has a reader, or if any trace file exists; any one
  fails the check. The shim refuses an arm with it set.
- **Errors and failure paths:** exceptions print the class and the stage only; schema errors name the field and the
  rule, never the value; files are written to a temporary name and renamed, so an abrupt stop leaves no partial
  record under the final name. Tests run in CI on fixtures only, never on real data.
- **Old harnesses not reused** for anything that stores streams: `skill-eval/harness/run_eval.py` keeps raw streams
  and prompts in argv (Codex v1 review, Crítico 9); `measure.py` of 2026-11-08 kept raw queries in its 2026-11-15
  output, which stays outside git and is not an input (its unit predicates are reimplemented in `f0_extract.py`).
- **Storage:** primary `~/memory-utility-data/` (directories 0700, files 0600); a second copy in
  `~/Backups/memory-utility-data-copy/`, same modes, verified by sha256 recomputed at the destination. Both outside
  every repository and every path nox-mem watches or ingests; nox-mem never indexes or distils the study's data. F0
  records and the census queue are deleted after the final reading, the shim log after §6's; only aggregates remain.
  V-shadow records stay on the host.
- **Sentinel tests** before any real data: fixture transcripts, MCP logs and briefs with sentinels in prompts,
  queries, results, tool errors, commands, working directories, instruction blocks and brief items; every output
  file, the copy, stdout, stderr and exception text is scanned (`tests/test_f0_extract.py` for F0).
- **Publication:** aggregates only, from a positive list of paths; no session id, individual timestamp or
  per-session row; gitleaks and the sentinel scan on the staged diff. No host name or address in any file. Raw voice
  opinions and receipts stay outside the repository; `review-utilidade/` is never committed.

## 9. Seen before freezing, and the F4 lock

### 9.1 Seen by the drafting agents (2026-12-13; ad hoc predicates, not the frozen extractor)

1. **Exposure by session start** (`mcp_instructions_delta` in the Mac transcripts): the 18 sessions still on disk from
   the 2026-11-15 reading's window (2026-11-08 17:45 → 11-15 12:47 UTC, ≥ 3 assistant messages) all had the text;
   the last session with it started 2026-11-17 14:24 UTC; no session started from then to 2026-12-12 had it; 7
   started on 2026-12-13 have it. The block is 1,761 characters with one sha256 before the loss and after the
   restore. The client lost the text on 2026-11-17, eight days before the first incident entry's "no later than
   2026-11-25".
2. **Pre-fix searches** (started 2026-11-17 → 2026-12-13 14:34 UTC, ≥ 3 assistant messages, no sidechain, any
   exposure): owner 1 of 88 sessions (one call, no `limit`); workers 0 of 334. Ad hoc; not the comparator's absent
   rate, which only the frozen extractor gives.
3. **Post-fix:** 7 worker sessions started after 14:34 UTC, none with a search; no owner session yet. Hence §4's
   sensitivity reading.
4. **Retention:** the oldest top-level transcript was last changed 2026-11-13 (30 days; no `cleanupPeriodDays` in the
   owner's settings). MCP connection logs carry `sessionId`, timestamps and connection events without arguments,
   back to 2026-06-11.
5. **Field names only** (v2.1 drafting, 2026-12-13): record types, attachment types and key names of recent
   transcripts and MCP log lines, to write the extractor; no value, count of outcomes or text was printed.

### 9.2 F4: the comparator, extracted early under a lock

The owner approved F4 on 2026-12-13 14:04 BRT with a lock: the extractor, its schema and its rules are registered
here by sha256 before extraction, in a commit pushed before the run:

| file | sha256 |
|---|---|
| `f0_extract.py` | `d6fbe56a445c4c1dc99a2a736087dcc5f3492089e4a24a5ba6ce93f5aa257f99` |
| `f0_record.schema.json` | `928f94047f8948cbacb9b16d90e4c1bcf1c859d9c672a45a5091ac079ef5bde6` |
| `f0_rules.json` | `41b722d91de9a082a87cda74e07b99b4d94ca58a633802122729499828c6437c` |

`tests/test_f0_extract.py` (`RegistrationLockTest`) fails if any of the three files changes. Under the lock:

- the run prints only the number of records written and the records file's sha256 (and that the copy verified);
- no aggregate of the F4 records is computed, read or printed before a reviewed protocol is frozen on `main`;
- F4's aggregates cannot change F1-F9, the 2026-11-08 thresholds or §10's regions; an amendment before the
  reading is allowed only for a failed sentinel test, and is recorded in §12;
- a failed stage-0 check voids the affected fields (§3); pilot sessions are excluded (§3);
- every session started in the comparator period gets a record (all strata and exposure classes, lost ones
  included), so the count of records is not an outcome.

**Run receipt, 2026-12-13.** Registration commit `676a346e` pushed before the run. `freeze-digest` found exactly one
block of 1,761 characters in the pre-loss client records and wrote its digest to the data directory (value not
printed). `extract --period comparator` at 17:24:55 UTC, with the three registered files unchanged: **880 records
written**, records file sha256 `a55c2f892b144d4d9fd7298e7af45a8f0bea313a7de6fcb923f4ba4d30f2c0f5`, manifest beside it;
records, manifest and digest file copied to the second location and verified by sha256 at the destination (§8).
Nothing else was printed, and the records were not opened. Sessions started after 2026-12-12 17:24:55 UTC had not
finished their 24 h horizon; the 2026-12-20 run completes them (§3).

## 10. What this cannot show, and what it feeds

**Cannot show:** that a search changes a decision (U's question); that T2 causes any rate (before/after, no
concurrent control, changing task mix and season; **[OWNER] F5**); other users, clients or models; need in worker
sessions or after the first index decision; coverage when need is rare; that limit 10 improves decisions; the
brief's value or the harm of removing it.

**Regions, fixed now.** Each reading is placed by its one-sided 95% exact bound wholly on one side of a pre-declared
line; anything else is **inconclusive: no priority change**. Denominators: census sessions labelled N1 = yes or no
("unsure" left out, then counted as yes as a sensitivity reading); for timely search, N1 = yes sessions with exposure
verified at the index decision; for adoption, window owner sessions with horizon exposure verified. The counts that
reach each region are in `f0-planning-2026-12-13.json`, `decision_regions_one_sided_95` (for example, at 60 labelled
sessions N1 is below 0.10 only at ≤ 1 yes and above it only at ≥ 11).

| reading | line | below (upper bound < line) | above (lower bound ≥ line) |
|---|---|---|---|
| R1: N1 = yes, need at the first index decision | 0.10 | need at the first index decision is rare in this window | need at the first index decision is common in this window |
| R2: timely-delivered search among needed, verified sessions | 1/3 | timely search is rare where need was found | timely search is not rare where need was found |
| R3: adoption, P_any of verified owner sessions | 0.20 | adoption below the historical threshold | adoption at or above the historical threshold |
| R4: excess, P_any of verified owner sessions | 0.80 | (none) | excess, which takes precedence over R3's label; so does a median above 20,000 nox-mem characters per session, zeros included |

**Feeds**, as prioritization hypotheses the owner weighs and records as a later judgement, never automatic:

- R1 above and R2 below: triggering is a candidate bottleneck where need exists; a checkpoint study (C against B)
  from `U-DESIGN-NOTES.md` becomes a candidate, with the census prevalence in its net-effect check (at +15 pp on need
  and −2 pp elsewhere, break-even need 11.8%, `u_inputs`);
- R1 above and R2 above: triggering is not shown to be the bottleneck; a trigger study is not prioritized on this
  reading;
- R1 below: need at the first index decision is rare in this window; alone it does not lower U's priority (need may
  arise later in a session or in worker sessions);
- R3 and the two 2026-11-08 labels: an association between verified exposure and search over time, reported beside
  the absent comparator; they say nothing about cause and route nothing;
- Q and N2: descriptive only;
- V-shadow: whether a withdrawal protocol is worth writing and which items it must protect.

## 11. Owner decisions [OWNER]

Recorded 2026-12-13 14:04 BRT ("aceita td pode seguir como sugeriu"), after voice round 2:

| id | decision | recorded |
|---|---|---|
| F1 | window, transition, horizon, extension, minimums | as §2.3 and §3 |
| F2 | census sampling, labels, batches | as §5: inclusion 0.85, about 60 sessions, about 1 h a week |
| F3 | MCP limit arm through the shim | yes, 1:1 per new session, revertible from the MCP config, as §6 |
| F4 | extract the absent comparator before freezing | **yes, with a lock** (§9.2): files registered by sha256 before extraction; no aggregate before freezing; pilot sessions excluded |
| F5 | concurrent control (the shim strips T2 in a random half of new sessions) | no: it withholds the product from half the sessions and halves n; conclusions limited to observed association (§10) |
| F6 | read-only observer on the production host | yes, 14 days, read-only enforced as §7, no change to delivery |
| F7 | token calibration through a counting endpoint | **no**: characters ÷ 4, declared; no brief leaves its current flow |
| F8 | attach switch and rollback exercise | **removed from this protocol**: a production change; a future withdrawal protocol of its own |
| F9 | workers as a separate F0 stratum, not in the census | yes |

## 12. Changes and amendments

| version | change |
|---|---|
| v0 → v1 | 2026-12-13: owner's decisions O1–O13 recorded (accepted 11:25 BRT); Stage 0 and G7 amended with the missing-`initialize.instructions` finding. |
| v1 → v2 | 2026-12-13: voice round 1 on v1 (Codex "redesenhar", Grok "redesenhar", Kimi "aprovar após mudanças"; none to freeze) and the owner's approval at 12:24 BRT. Now F0 + V-shadow only; the field is read first and U waits for the census (Grok 3). U moved to `U-DESIGN-NOTES.md` with every voice correction that applies to it; O1–O13 superseded here, kept there as starting points. V-live dropped for V-shadow (Codex Crítico 10, Grok 4, Kimi §5). Exposure per session from the client's record (Codex Alto 2; §2, §9). Census redesigned: sampling by start, one index decision, blind labels, aggregates only, precision stated (Codex Alto 2, Grok 8). Privacy rebuilt (Codex Crítico 9, Grok 9, Kimi §4, item 8). MCP limit arm from front B (§6). `planning.py`, which Codex and Kimi could not find, was on this branch, not in the main clone they read; F0 has its own script. |
| v2 → v2.1 | 2026-12-13: voice round 2 on v2 (all three "freeze after changes") and the owner's decisions at 14:04 BRT. Every required change below; voice numbers are the items of each final list (Codex 1-19, Grok `required_changes` 1-11, Kimi §6 1-8). Raw opinions and receipts stay outside the repository (`~/Backups/prereg-memory-utility-2026-12-13/voices-v1/` and `voices-v2/`); in round 1 copies also sat untracked in the main clone's `review-utilidade/`, which is never committed. |

**v2 → v2.1, change by change:**

| # | change | voice(s) | section |
|---|---|---|---|
| 1 | Title, motivation and questions without causal wording; "T2 works day to day" deleted | Codex 1; Grok 1; Kimi §2 (title) | title, §0, §1, §10 |
| 2 | §10 regions by one-sided 95% bounds against declared lines; "at most a third", "common", "mostly" deleted; otherwise "inconclusive: no priority change" | Codex 14; Grok 2 | §10, planning |
| 3 | Q routes nothing; descriptive | Grok 2, 5 | §5, §10 |
| 4 | N1 renamed "need at the first index decision"; alone it does not lower U's priority | Kimi 4 | §5, §10 |
| 5 | The census does not cover worker need; §10 says so | Grok 5 | §5, §10 |
| 6 | Index decision = first mutating action (a)-(d); text turn removed; without one, P_timely does not apply and leaves the denominator | Grok 3; owner request | §4 |
| 7 | Timely by total order; attempted, executed, delivered, error, unparsed; a call in the decision's message is not timely-executed | Codex 7; Grok 3 | §4, extractor |
| 8 | Stage 0: index-decision check ≥ 19/20 by timestamp; strata check stratified so the owner class is tested; any failed check blocks real data | Grok 3, 8; Codex 3 | §3, FEASIBILITY §4 |
| 9 | Exposure as an event-ordered state; classes mutually exclusive at an instant | Codex 2 | §2.4, extractor |
| 10 | Time-varying exposure: class at the index decision for P_timely, horizon class for P_any, time_varying apart | Kimi 2; Codex 2 | §2.4, §4 |
| 11 | Unknown exposure, extreme-to-extreme bounds | Kimi 2 | §2.4, §4 |
| 12 | Expected digest frozen privately from immutable pre-loss client records, never from the shim cache; origin, length, canonicalization; tests for missing, empty, wrong digest and stale cache | Codex 2 | §2.5, extractor |
| 13 | Prospective eligibility; the 3-message and sidechain cuts only for the 2026-11-08 population and as sensitivity | Kimi 1; Codex 3 | §2.2, §4 |
| 14 | Exclusion predicates first, in table order, before owner or worker | Grok 9 | §2.2 |
| 15 | Deduplication: one Mac root, by session id and record `uuid`, copied history ignored; VPS three roots by run key | Codex 11; owner request | §2.1, §7 |
| 16 | Transition interval 14:34-14:37 UTC on 2026-12-13, excluded from both sides | Codex (F4 detail, restoration instant) | §2.3 |
| 17 | 24 h horizon per session; completion run; calendar covers the extension | Codex 4 | §3 |
| 18 | Lost sessions from an independent source (MCP logs); invisible ones declared | Codex (F4 detail, observable denominator) | §3 |
| 19 | F4 under a lock: files registered by sha256 before extraction; no aggregate before freezing; aggregates cannot amend F1-F9, the 2026-11-08 thresholds or §10; amendments only on sentinel failure; pilot sessions excluded | Codex 5; Grok 8; Kimi 3; owner | §3, §9.2, §11 |
| 20 | 2026-11-08 rule: frozen 0 of 278 restored, 0 of 269 named as the re-reading; historical reading and adaptation published apart | Codex 6 | §0, §4 |
| 21 | "too eager" before "it searches now"; median per session with zeros | Codex 7 | §4 |
| 22 | The 2026-11-08 rule and F0-a size secondaries on L5 or pre-arm sessions only; P_any invariance declared | Grok 4; owner request | §4, §6 |
| 23 | N2 needs dated evidence, else "not verifiable"; the pre-reveal answer becomes N2b, the owner's belief | Codex 8; Kimi 4; Grok 5 | §5 |
| 24 | Census screens: non-nox-mem results shown; fixed-length placeholder, also as a decoy when no search; staged locks | Grok 5; Kimi 4; Codex 8 | §5 |
| 25 | One labeller, no agreement statistic, placeholder bias unmeasured: reported | Grok 5 | §5 |
| 26 | Census only in the owner's own terminal, outside Claude Code and CI, no capture, control sequences stripped, viewer and exporter split | Codex 13; Kimi 6 | §5 |
| 27 | Complementary small-cell suppression | Codex 13; Kimi 6 | §5 |
| 28 | Inclusion by 32 bits, effective probability stated; expected size not guaranteed | Codex 18 | §5, planning |
| 29 | Planning key `prevalence_halfwidth_normal_p05` renamed `_p50` | Grok 11 | §5, planning |
| 30 | Comparator-period days counted from 14:24 UTC (26.0, not 26.6) | Grok 11 (optional) | planning |
| 31 | The census describes the window, no extrapolation; per-batch display; correlation declared | Codex (precision finding) | §5 |
| 32 | F0-c fidelity from the limit sent in the shim log, not from result counts | Kimi 7; Codex 9 | §6 |
| 33 | F0-c on new sessions only; analysis by assignment; treated, untreated and contaminated apart; shared-store interference declared; revert tested | Codex 9 | §6 |
| 34 | Shim refuses an arm when the trace state is set or unreadable | Codex 13 (trace finding) | §6, §8 |
| 35 | Trace check fails on the variable, on a reader in the served build, or on any trace file, with no either-or pass | Grok 6; Codex 13 | §8 |
| 36 | Data-flow matrix: normal query embeddings, no F7, no new provider | Codex 13; Kimi 5; owner request | §8 |
| 37 | `query_hash` declared as pre-existing production telemetry (retention, access); no production build change | Kimi 5; Codex 13; owner request | §8 |
| 38 | Failure paths: sanitized exceptions, atomic writes, stdout and stderr scanned, CI on fixtures only | Codex 13; Kimi 6 | §8, tests |
| 39 | Study data never indexed by nox-mem; no session ids or individual timestamps published | Codex 13 | §8 |
| 40 | Storage: primary directory and a second copy verified by sha256 at the destination | owner request | §8 |
| 41 | Raw review files outside the repository; `review-utilidade/` never committed; v1 → v2 provenance corrected | Codex 19 | §8, §12, `.gitignore` |
| 42 | F7 = no: characters ÷ 4, declared | owner; Codex 15; Grok 7; Kimi 5 | §7, §11 |
| 43 | F8 removed: no attach switch or rollback exercise in this protocol | owner; Codex 16; Grok 10; Kimi 8 | §7, §11 |
| 44 | "Nothing here changes what a real agent receives" replaced by the observer's precise scope | Grok 10 | §7 |
| 45 | V-shadow read-only enforced: `mode=ro` and `query_only`, or a backup-API copy; read-only file opens; writes only to its own directory; no calls that update access, salience or telemetry | Codex 10; Kimi 8; Grok 10 | §7 |
| 46 | Brief presence proven per run against the run's own record; "verified absent" added; file existence never enough | Codex 11; owner request | §7 |
| 47 | Expected-run denominator from the gateway's schedule, independent of transcripts; gaps reported | Codex 11 | §7 |
| 48 | Two change indicators: whole file and content without volatile metadata | Codex 12 | §7 |
| 49 | Cost notional under three price scenarios; marginal cost declared not identifiable | Codex 12; owner request | §7 |
| 50 | Inventory: "no normalized copy found"; resolved, unresolved, ambiguous, colliding; owner review before any exclusion; indeterminate critical items protected | Kimi 8; Codex 11; Grok 10 | §7 |
| 51 | The ad hoc 1 of 88 is not the comparator's absent rate; F5's rationale no longer rests on it | Grok 1, 8 | §9.1, §11 |
| 52 | FEASIBILITY synced: pieces, cost, calendar, stage 0, risks | Codex 17 | FEASIBILITY |
| 53 | Status line; F4 extractor, schema, rules and tests added | owner request | header, §9.2 |

Rows per voice: Codex 39, Grok 22, Kimi 18 (a row can cite several voices; 12 rows also cite the owner's decisions
or request). Superseded by the owner's decisions, so not applied: Grok 7's and Kimi's conditional F7 (F7 = no), Grok
10's and Kimi 8's conditions on the F8 pull request (F8 removed). No voice change conflicted with another.

A reviewed v2.1 is frozen on `main` before any extraction other than F4.
