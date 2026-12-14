# Protocol: how often does the agent search nox-mem in real use once the client verifiably receives the MCP text, and what does the brief cost?

Status: **v2.3, FROZEN: refrozen by the owner's decision of 2026-12-14 02:30 UTC ("B"), which reopened v2.2 for
Amendment 2 only (the index decision, §4, §12) and was checked by the voices before merge.** v2.2 was approved by
the owner on 2026-12-13 at 15:38 BRT ("Ok pode seguir", answering "Congelo o v2.2 e mantenho a lista Bash como
está?"); nothing has run except the F4-v1 extraction under lock (§9.2). Any later change is a conformity correction
(§3); Amendment 2 is the one registered exception to the bar on design amendments (§3, §9.2, §12). Owner's decision on the one round-3 conflict:
the Bash list of `f0_rules.json` stays as is (Grok, Kimi), its known misses pinned in the tests and declared in §4
(Codex 10, last clause, not applied). Scope: F0 (field reading, need census, MCP limit arm) and V-shadow. No provider call, agent run or
production change was made to write it; §9 lists what the drafting agents saw on the owner's Mac (counts only). v2.2
applies the union of the changes required by voice round 3 on v2.1 (Codex, Grok, Kimi: all "freeze after the listed
changes"); v2.1 applied round 2's and the owner's decisions of 2026-12-13 14:04 BRT ("aceita td pode seguir como
sugeriu"): F7 no, F8 removed from this protocol, F4 yes with a lock, the other decisions as recommended (§11). Every
change is traced in §12. The lab study U is out: [`U-DESIGN-NOTES.md`](U-DESIGN-NOTES.md) keeps it as notes for a
future protocol. Harness, sources, cost: [`FEASIBILITY.md`](FEASIBILITY.md). Numbers:
[`f0_planning.py`](f0_planning.py) → [`f0-planning-2026-12-13.json`](f0-planning-2026-12-13.json). Extractor F4-v4
(Amendment 2 of 2026-12-14, the owner's index decision; §4, §9.2, §12): [`f0_extract.py`](f0_extract.py),
schema [`f0_record.schema.json`](f0_record.schema.json), rules [`f0_rules.json`](f0_rules.json), tests
[`tests/test_f0_extract.py`](tests/test_f0_extract.py); the F4-v1 files that ran on 2026-12-13 are kept byte for
byte in [`f4-v1/`](f4-v1/), the F4-v2 files in [`f4-v2/`](f4-v2/), the F4-v3 files (the conformity correction of
2026-12-14 after stage 0 item 6) in [`f4-v3/`](f4-v3/) (§9.2). `skill-eval-PROTOCOL.md` is
`../../note-unconsulted-memory/skill-eval-PROTOCOL.md`; `nox-mem/src/...` is the nox-mem package at 3.11.6, commit
`07e8f90` (separate repository). Owner decisions: §11 (all decided).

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
T2, and how many real sessions needed memory at their first consequential action (since Amendment 2, the index
decision of §4: the first edit, write or agent launch; 5% search can be near perfect or
a serious failure; Codex v1 review, Alto 2). This reading describes; it does not estimate what T2 causes (no
concurrent control, F5). For the brief, its cost.

## 1. Questions

- **F0-a.** In sessions whose client verifiably received T2, how often does the agent search, at all and before its
  index decision (§4, Amendment 2: its first edit, write or agent launch)? Rates for one user in a fixed window, set beside sessions of the same extractor whose client
  did not receive it. An association over time, not a causal effect.
- **F0-b.** In a random sample of the owner's sessions, did the index decision (§4) need stored history, was a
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
subagent searches, once per record `uuid` across the two sources and once per tool-use id. Start = the earliest
timestamp among the session's own records outside sidechains (a session with none falls back to its earliest own
record; it has no prompt, so it is excluded). When any file of a session id changed on or after a period's start,
every file of that id is read, so an older file still sets the start; the period comes from that earliest
timestamp, never from a file's first line. The three-root deduplication of the VPS transcripts is §7's.

### 2.2 Eligibility

**Prospective (F0 and the census).** Lines 1-3 read only the session's own initial metadata: its records outside
sidechains up to and including the first prompt (up to the horizon's end if there is no prompt); line 4 alone looks
at the whole horizon. A later record never moves a session in or out. Evaluated in this order; the first match
excludes the session, before any stratum is assigned:

| order | exclusion | predicate |
|---|---|---|
| 1 | `sdk_cli` | first `entrypoint` in the initial metadata is `sdk-cli` |
| 2 | `scheduled` | the first prompt has `scheduledTaskId` or `scheduledFireId`, or `turnOrigin: scheduled` |
| 3 | `tmp_or_eval_cwd` | first working directory in the initial metadata under `/tmp/`, `/private/tmp/`, `/private/var/folders/`, or containing `nox-skill-eval` |
| 4 | `no_first_prompt` | no prompt (a user record that is not meta, not a tool result, not sidechain) within the horizon (§3) |

Then, from the first prompt: **worker** if it carries `agentName`; **owner** if `promptSource: typed` or
`turnOrigin: human`; otherwise excluded as `no_class`. Excluded sessions are counted by reason.

**Historical, only to reproduce the 2026-11-08 population** (`measure.py` of 2026-11-08, read 2026-12-13): all of the
session's own records after §2.1's deduplication, not only the horizon (copied history and repeated `uuid`s are out;
F4-v1 counted them, §9.2); no record with `isSidechain`; ≥ 3 records of `type: assistant`; first working directory not
containing `/nox-skill-eval`; all strata together. These two post-start cuts select on events the exposure can change,
so they are used for that population and as a sensitivity reading (§4), never as F0 or census filters.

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
the index decision (§4); a session without one is **no_index_decision**. P_timely_broad uses, the same way, the class
at the broad index decision (§4, Amendment 2).

**Over the horizon** (§3), from the acting moments (each of the session's own tool uses at or after the first
connection): **verified** if every known moment is verified, **absent** if every one is absent, **time_varying** if
both occur, **other_digest** if any is, **unknown** if no connection or no delta falls in the horizon, if there is no
acting moment, or if no acting moment has a known class. The state at the horizon's end never stands in for a
missing moment (F4-v1 did, §9.2). P_any uses this class. time_varying, other_digest and unknown are reported apart,
never pooled. Each record also counts the session's own delta records in the horizon (`instruction_deltas`), so a
week without any is visible (§8).

**Unknown: two scenarios and the extreme bounds.** Each F0-a rate of the window's owner stratum is recomputed with
every unknown session counted as verified and then as absent; both scenarios are printed beside the verified-only
rate. Neither is a bound. For each outcome, with x positives among n verified sessions, and u₁ positive and u₀
negative unknown sessions in that outcome's denominator, the extreme bounds over every allocation of the unknown
sessions are L = x / (n + u₀) and U = (x + u₁) / (n + u₁), printed too; computed apart for P_any (horizon class) and
P_timely (class at the index decision), and for the P_timely_broad sensitivity (class at the broad index decision);
a zero denominator prints N/A.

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
- **Calendar** (each run writes a new file; the reading takes, per session, the latest F4-v4 record with a complete
  horizon; F4-v2 in v2.2, F4-v4 since Amendment 2, §9.2): comparator 2026-12-13 (F4-v1, §9.2) and 2026-12-20
  (F4-v4: the whole comparator again, which also completes its horizons); transition 2026-12-20 (`extract --period transition`: counted, never pooled); window
  2026-12-20, 12-27, 2027-01-03, and 2027-01-04 at or after 14:34 UTC; extension, if used, 2027-01-10, 01-17, and
  2027-01-18 at or after 14:34 UTC. The run that closes a period starts at or after 14:34 UTC of the day after the
  period's end, so every horizon in it has closed; if it starts earlier, one more closing run after the last horizon
  is mandatory. Every run of this calendar is F4-v4 (§9.2) and waits for stage 0 and a trace-preflight pass
  receipt from the same UTC day (§8), which `extract` itself checks before opening any source; a run that waits is
  made as soon as both hold. The Mac deletes a transcript 30 days after its last change (§9 item 4); the extractor
  refuses to run if `cleanupPeriodDays` is below 30.
- **Lost:** a session whose nox-mem connection log starts in a period and which has no transcript is written as
  `lost` (eligibility not determinable) and counted. A session with neither a transcript nor a nox-mem connection is
  invisible; the report says so.
- **Minimum:** ≥ 40 window owner sessions with horizon exposure verified; ≥ 20 verified in the 2026-11-08 population.
  Projected about 71 eligible owner sessions in 21 days, a lower bound since the prospective stratum drops the
  3-message cut (`f0-planning-2026-12-13.json`, `sampling`; holidays may lower it). *2026-12-14, conformity
  correction (§12): the ≥ 20 count only sessions in arm L5 or started before the arm went live, as §4 reads the
  2026-11-08 rule; L10, contaminated and unknown-arm sessions do not count.*
- **Extension, decided once:** after the 2027-01-04 run at or after 14:34 UTC, from records with a complete horizon
  only. If the minimum is unmet, one extension: it starts at the window's end (2027-01-03 14:34 UTC), without a gap,
  and closes with the 2027-01-18 run at or after 14:34 UTC; if still unmet, the owner stratum is **inconclusive
  (n = …)**. With the extension, F0-a is read on window and extension combined (a session belongs to the period of
  its start; one extractor, horizon and exposure rule for both), and the window alone is printed beside it. The census
  stays on the window.
- **T2 lost again** mid-window: such sessions fall into absent or time_varying, the owner is told on the day an
  extraction sees it, no restart.
- **Stage 0 is fail-closed** (`FEASIBILITY.md` §4): any failed check blocks the use of real data, F4's records
  included, until fixed.
- **Conformity corrections**, only before any aggregate is read: a predicate that contradicts this protocol, shown
  blind on a synthetic fixture or by a stage-0 check, is fixed in a new extractor version, with a regression test and
  new sha256s registered in §9.2 before it runs; the earlier version, its files and its hashes stay unchanged; the
  fields it affects are void; sessions still on disk are extracted again, the rest are reported lost. A change of the
  design, a threshold, F1-F9 or §10 is an amendment, not a correction, and stays barred (§9.2). F4-v2 is the first
  such correction (round 3). **Amendment 2 (§12) is the one registered exception to this bar:** dated, the owner's
  decision of 2026-12-14 02:30 UTC, made before any outcome aggregate of the registered reading was consulted and
  adaptive to the stage-0 item-6 calibration counts only. It supersedes the bar solely for the separation of the
  primary and broad index decisions (§4) and gives no licence for any later amendment of the design, least of all
  after an outcome aggregate.
- **Pilot:** sessions used in stage 0 to calibrate the strata or index-decision classifiers are listed by id in the
  data directory (`pilot-ids.txt`), excluded from every main reading and counted.
- **Reading:** 2027-01-11 (2027-01-25 with the extension).

## 4. F0-a: outcomes and the 2026-11-08 rule

**Index decision (Amendment 2, §12)**, at most one per session: the session's own first tool use within the horizon
among (a) Edit, Write, MultiEdit or NotebookEdit and (b) Agent or Task. nox-mem tools never count; no Bash command and
no MCP tool counts, whatever it does. A text turn is not a decision. Without one, P_timely does not apply: the
session leaves its denominator and is counted. Wherever this protocol says "index decision" without "broad" (the
class at the decision, the timely levels, P_timely, the census and its N1, §10), it means this one. It is the
owner's criterion, applied by him in 20 of 20 labels of the item-6 re-check (§12), and a mechanical event: stage 0
item 6 checks its extraction (order, horizon, sidechains, deduplication) against the owner on new sessions
(≥ 19/20). Declared consequences: a shell write (`cat > f`, `sed -i`), a commit, a push, a deploy or an MCP write
before the first edit or agent launch is not the decision, so the decision can come after the session's first
change of another kind, and a search between such a change and the first edit or agent launch counts as timely; a
session whose only changes are commands or MCP tools has no index decision. This changes the estimand, not only its
name: the event, the denominator of P_timely (sessions with a first edit, write or agent launch), the populations of
N1, R1 and R2 (§5, §10) and the direction of P_timely's bias. The primary decision is never earlier than the broad one, so on a session with both a search is timely
against the primary decision whenever it is against the broad one: P_timely is not conservative relative to the broad
reading (v2.2 called its P_timely conservative because the Bash list moved the decision earlier; §12, Amendment 2).

**Broad index decision (secondary; the index decision of F4-v1 to F4-v3)**, at most one per session: the session's
own first tool use within the horizon among (a) Edit, Write, MultiEdit or NotebookEdit; (b) Agent or Task; (c) Bash
whose command matches, in memory, the closed list of mutating forms in `f0_rules.json` (git writes, rm, mv, cp,
chmod, in-place edits, redirections into files, gh writes, ssh, scp, rsync, publish, crontab, launchctl, kill, systemctl, sqlite3 writes, curl writes, `ship.sh`, `wt`), the
command never stored; (d) another MCP server's tool whose name carries a write token (create, update, delete, send,
post, set, merge, execute, write, edit, insert, upload, publish, remove, push, deploy). nox-mem tools never count. A
text turn is not a decision. Without one, P_timely_broad does not apply: the session leaves its denominator and is
counted. Every primary decision is also a broad one, so the broad decision is never later than the primary one.
The Bash list is a closed approximation, pinned by synthetic cases in the tests: `ssh` (any remote command), `tee`,
`git tag` and a command only printed (`echo git push`) count as mutating even when they read or print, which moves
the broad index decision earlier; redirections from other commands (`ls > f`) and the misses F4-v3 declares below
are not counted, which moves it later (`git add` and lower-case SQL in `sqlite3` were F4-v2's misses, counted since
F4-v3). The two errors go in opposite directions, so P_timely_broad is not conservative overall. Stage 0 checked
this classifier against the owner and it failed twice (§12); it is kept, unchanged, only for the P_timely_broad
sensitivity, never in §10's regions.

**F4-v3, the predicate after stage 0 item 6 (conformity correction, §3, §12).** Since Amendment 2 this paragraph
and the next describe the broad index decision, which F4-v4 keeps unchanged. The item-6 check failed at 1 of 20
(the owner's first mutating action earlier than the classifier's in 13, later in 5, none in 1, the same in 1); in 7
of the 20 the classifier had picked a context-mode `ctx_execute` call. The reference is the owner's criterion as the
check screen states it: a change is editing or writing a file, launching an agent, a "comando que altera arquivo,
git, processo, banco, publicação ou máquina remota", or an MCP tool that creates, sends or alters something; "Ler,
listar, buscar e só imprimir não mudam". F4-v3 changes the predicate only, each change with the direction it moves
the index decision:

- *(d), later:* a context-mode tool (server name containing `context-mode`, tool name starting `ctx_`) is never an
  MCP write, although `execute` is a write token. Declared approximation, like `ssh`: a sandboxed `ctx_execute` that
  writes a file, and `ctx_index` or `ctx_purge`, which change the plugin's own index, are missed. Every other server
  keeps the token rule.
- *(c), earlier, unambiguous writes the list missed:* git `pull`, `fetch`, `add`, `clone`, `init`, `gc`, `prune`,
  `update-ref`, `update-index`, the write forms of `branch` and `tag`, `worktree` move, prune, lock, unlock and
  repair, `submodule` and `remote` writes, also behind git's global options (`-c`, `--no-pager`, `--git-dir`,
  `--work-tree`; `-C` was already read); a command after leading `NAME=value` assignments; `mkdir`, `touch`, `ln`,
  `rmdir`, `unlink`, `chown`, `chgrp`, `truncate`, `ditto`, `trash`, `unzip` (not its listing flags), `tar` create or
  extract, `defaults write`; package installs (the npm, pnpm, yarn and bun install family, `pip install`,
  `python -m pip` and `-m venv`, `uv`, `brew`); downloads into a file (`curl -o` or `-O` other than to `/dev/null`
  or stdout, `wget` other than to stdout); lower-case SQL in `sqlite3`; `gh pr checkout`, release, workflow, run,
  secret, gist and label writes.
- *(c), earlier, two declared approximations:* **a script run** counts whatever the script does: a file with a
  script extension run by an interpreter (`python3 x.py`, `bash x.sh`, `node x.mjs`, `npx tsx x.ts`) or by its path
  (`./x.sh`, `scripts/x.py`), a package script (`npm run …`, `npm start`) and `make`; one that only reads moves the
  decision earlier and keeps P_timely conservative, as `ssh` does. Not counted by this rule, so missed when they
  write (later): test runs (a script path or package script whose name contains `test`, and `npm test`), inline code
  (`-c`, `-e`, a heredoc on stdin), module runs (`python3 -m …`) and other `npx` packages. **`open` and `osascript`**
  count (they start or drive an application: the owner's "processo"), also when `open` only displays a file.
- *(c), later:* `git tag` with nothing to write (bare, `-l`, `--sort`, `--contains`), `git stash list` and
  `show`, and any `sqlite3 -readonly` command no longer count.

Still declared from F4-v2: `ssh`, `tee` and a printed command count (earlier); redirections from other commands
(`ls > f`) are missed (later); and so are `git config` writes and built-in tools outside (a)-(d), such as
`SendMessage` or `TaskStop`, which only a design change could add. Each change is a synthetic case in
`ConformityV3Tests` (F4-v2 against F4-v3 on the same input and on whole sessions), each declared case in
`BashCalibrationCases`. Stage 0 re-checked item 6 on 20 new owner sessions (§12); it failed (2 of 20), which led to
Amendment 2.

**Search levels:** *attempted* (the session itself emitted `nox_mem_search`), *executed* (a result was recorded and is
not an error), *delivered* (executed with ≥ 1 result line), plus *error* and *unparsed* counts. A level is **timely**
when its event precedes the index decision in the total order (timestamp, file, line). A search emitted in the same
message as the decision has no result before it, so it is not timely-executed. The same levels against the broad
index decision are *timely-broad*.

**Primary**, owner stratum, window, by exposure class: **P_any**, sessions with ≥ 1 attempted search in the horizon
(horizon class); **P_timely**, among sessions with an index decision, those with a delivered search before it (class
at the decision). Two-sided Wilson 95% for display; one-sided 95% exact bounds for §10. Beside them, the same rates
for the comparator's absent sessions from the same extractor: an association across periods, not an effect (F5).

**P_timely_broad (Amendment 2), sensitivity only:** P_timely recomputed with the broad index decision: among
sessions with one, those with a timely-broad delivered search, by the class at the broad decision, with the same
unknown scenarios and bounds (§2.4) and the same comparator beside it. It examines only the timing of search
against the broad proxy; it never measures need at a command or an MCP tool. It is printed beside P_timely; it never
enters §10's regions or the 2026-11-08 labels and is never called the answer.

**Secondary:** attempted, executed, error, unparsed and delivered searches; `nox_mem_get` and other nox-mem calls per
session and per searching session; searches by the session's subagents (apart); characters and result lines per
executed search (median, p90); share of calls with an explicit `limit`; total tokens (context only).

**The limit arm (§6) stays out of F0-a's sizes:** characters, result lines, `nox_mem_get` counts and the share of
calls with an explicit `limit`, and the 2026-11-08 rule, use only sessions in arm L5 or started before the arm goes
live (the transcript keeps the agent's own input, so L10 should leave the explicit share alone; it is restricted
all the same). P_any is assumed unaffected by the arm, since the arm changes calls only after a search has been
emitted (declared assumption).

**The 2026-11-08 rule, two readings, labels only (they route nothing in §10):**

1. *Historical.* Its own unit (the 2026-11-08 population, all strata, any exposure), AFTER = window sessions, BEFORE =
   the frozen 0 of 278 (`skill-eval-PROTOCOL.md` L502-511; 0 of 269 is the 2026-11-15 re-reading). "too eager" if the
   median per session of nox-mem result characters (`measure.py`'s size, sessions with none count as 0) exceeds
   20,000 or more than 80% of sessions search; else "it searches now" if the share searching is ≥ 0.20 and ≥ 0.15
   above BEFORE, with n ≥ 20; else "no visible change". "too eager" takes precedence. The 20,000-character median is
   a point criterion of this label only, on L5 or pre-arm sessions; it is not a §10 region.
2. *Adaptation.* The same thresholds on the window's owner sessions with horizon exposure verified, labelled
   adaptation.

The rule's hand reading of 10 searches is replaced by the census (§5): no query text is read elsewhere. **The
2026-11-15 reading becomes "exposure unverified", not a T2 measure:** about 20 of its 38 sessions are gone; the 18
on disk all had the text, and the client lost it two days later (§9 item 1).

**Inconclusive:** minimum unmet after the extension, or unknown exposure above 20% of window owner sessions (then
verified-only, the two unknown scenarios, the extreme bounds (§2.4) and all-session readings are shown, none called
the answer). An inconclusive F0-a takes precedence over R3 and R4 (§10): their numbers are printed without a region
label. **Sensitivity:**
each reading again without sessions started before this protocol is frozen (§9 item 3), and again within the
2026-11-08 population; and P_timely_broad beside P_timely (above).

## 5. F0-b: need census

- **Eligible:** window sessions of the prospective owner stratum (§2.2; the extension adds none), any exposure,
  pilot sessions out. Workers are not labelled (**[OWNER] F9**): the census says nothing about need in worker
  sessions, and §10 does not read it as all need.
- **Sample:** a session enters if the first 4 bytes of HMAC-SHA256(census seed, session id), read big-endian, are
  below 3,650,722,201 = floor(0.85 × 2^32); inclusion 0.85 to nine decimals (v2's one-byte rule gave 218/256 =
  0.8516). About 60 expected, not guaranteed (`f0-planning-2026-12-13.json`, `sampling`). Seed made at freeze, 0600
  outside git, its sha256 written in the frozen protocol. It was not made at freeze; Amendment 1 (§12) made it on
  2026-12-13 at 23:46:58 UTC, before any census draw or aggregate: census seed sha256
  `1f366329b77be652ca53c6a8c0a713e15f1f6100ab2521a2ca5bac87844137ab`.
- **Batches:** weekly, about 1 h; each before its oldest session reaches day 25; the last by 2027-01-10. A sampled
  session pruned first counts as **lost**.
- **No index decision:** a sampled session without one (index kind `none`, §4) stays in the sample and in coverage,
  gets no screens and is recorded as N1 = `not_applicable_no_index`; it is counted and printed apart, and is left out
  of R1, R2 and the "unsure counted as yes" sensitivity. R1's prevalence is conditional on an index decision existing.
  The census uses the index decision of §4 (Amendment 2), never the broad one: a session whose only changes are
  commands or MCP tools is `not_applicable_no_index` (so fewer sampled sessions may reach the screens than the
  planning assumed), and a command before the first edit or agent launch is an earlier action shown on screen 2.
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
     memory before the decision? (N3, N2b: yes / no / unsure; X: yes / no.) Declared limit of the block (Amendment 2
     voice check): it masks the nox-mem records themselves, not content another tool reproduces. A nox-mem result
     copied into a later call's argument (a Bash command between the search and the decision, say) stays visible
     here and can reveal the search before N3, N2b and X are given; since Amendment 2 more such calls come before the
     decision. Not corrected; declared in the census report.
  3. Reveal: the decision, whether and when the agent searched, the exposure and what nox-mem delivered. **Q,
     delivered memory had what was needed:** yes / partly / no / not applicable. Descriptive; blind to the §6 arm,
     not to list length.
- **N2, existence (factual):** *existed* or *absent* only from a dated copy of the nox-mem database taken before the
  session's start, opened read-only (a `daily-main` backup, 6-day retention), never through the production search
  API, which writes telemetry; otherwise *not verifiable*. Expected mostly "not verifiable"; N2 routes nothing.
- **Stored:** counts keyed by the labels and the computed flags (timely levels, any search, exposure class, arm,
  pilot). The queue of sampled ids is a 0600 file deleted at close; no session table survives.
- **Reported:** N1 × timely-delivered × exposure, "unsure" as its own level; N3 and N2b within N1 = yes; N2; X; Q;
  coverage (sampled, labelled, `not_applicable_no_index`, lost, pilot). One labeller, who built the memory and took
  part in the sessions; no agreement statistic; the bias left by the placeholder is not measured. A cell below 3
  prints "<3"; a second cell in the same row and column is suppressed whenever a margin or another table would let the
  first be recovered by subtraction, and a margin is printed only if no suppressed cell can be recovered from it.
- **Precision, plainly:** the census describes the window's eligible sessions; it is not extrapolated to other weeks.
  Planning made before Amendment 2 and not recomputed (illustrative only; the eligible and labelled denominators are
  reported as observed, and fewer sessions may have an index decision now, §4):
  at 60 labelled sessions with an index decision the prevalence of N1 = yes is within about ±13 pp at worst (normal
  half-width at p = 0.5, key `prevalence_halfwidth_normal_p50`; 6 of 60: Wilson [0.047, 0.201]); at 10% need there are
  about 6 needed sessions, and 3 of 6 timely gives [0.118, 0.882] (`census`). Sessions of one project and nearby days
  are correlated, so the intervals are nominal; each batch is also shown alone.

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
  unverified; a session with a default-limit call that has no shim log line has **unknown** fidelity. The three are
  reported apart.
- **Analysis by assignment:** every randomized session stays in its arm and in exactly one class:
  `treated_default` (≥ 1 default-limit search), `untreated_explicit_only` (searches, all with an explicit limit) or
  `untreated_no_search`. Contamination (calls logged under both arms) is a separate flag on top of the class. All are
  reported, none dropped. Searches update access signals that salience reads, so the arms share one store; declared,
  not modelled.
- **Set and revert:** a shim PR in the workspace repository, with tests (arm, new-session rule, log schema, revert,
  refusal), active only when the MCP config passes the seed path. The shim refuses to apply an arm when
  `NOX_SEARCH_TRACE` is set in its environment or its state cannot be read. Revert: drop the seed path from the MCP
  config; new sessions return to the server default. The server is untouched: this is the owner's client config
  **[OWNER] F3**.
- **Outcomes:** characters and result lines per default-limit search (median, p90), from the record's closed
  per-call list `search_calls` (limit `default` or `explicit`, state `no_result`, `error`, `executed_unparsed` or
  `executed`, characters, lines), which keeps each size tied to its call and its limit (F4-v1's two pooled vectors
  could not); `nox_mem_get` per searching session; the explicit-limit share by arm, from the agent's own input (F0-a
  reads it on L5 or pre-arm sessions only, §4); Q (§5) by arm.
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
  fails the check. The shim refuses an arm with it set. **Trace preflight:** the extractor reads no host, so before
  every scheduled extraction a separate read-only check (`trace_preflight`, to build, with a test for each of the
  three checks and for an unreadable state) reads the production host, writes nothing there, and writes a dated pass
  or fail receipt in a closed format to the data directory on the Mac. A run without a pass receipt from the same UTC
  day is void: its records are not read and the run is repeated after a pass.
- **Weekly delta check:** each weekly run also counts the period's sessions with `instruction_deltas` > 0 (a
  data-quality count, not an outcome); a week with none is flagged as a possible client change (`FEASIBILITY.md` §5).
- **Errors and failure paths:** exceptions print the class and the stage only; schema errors add the field path and
  the rule, both schema names, never the value. Every file is written in full (size checked, synced) under a
  temporary 0600 name and renamed; the second copy is written the same way in its destination, and its sha256,
  recomputed there, must equal the source's before the rename. An abrupt stop leaves no partial file under a final
  name. Tests run in CI on fixtures only, never on real data.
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
6. **Nothing new** (v2.2 drafting, 2026-12-13): the round-3 corrections were written and tested on synthetic fixtures
   only; no transcript, MCP log or F4 record was read.

### 9.2 F4: the comparator, extracted early under a lock; F4-v1 to F4-v4

The owner approved F4 on 2026-12-13 14:04 BRT with a lock: the extractor, its schema and its rules are registered
here by sha256 before extraction, in a commit pushed before the run. Four versions are registered (F4-v1 to F4-v4;
the last by Amendment 2), and no table is ever edited. The reading uses F4-v4 records only (below).

**F4-v1**, registered in v2.1 at the package path (commit `676a346e` of the pre-registration branch, pushed before
the run; after a squash merge it stays reachable through the pull request's ref) and run once. The same bytes are
kept in `f4-v1/`:

| file | sha256 |
|---|---|
| `f4-v1/f0_extract.py` | `d6fbe56a445c4c1dc99a2a736087dcc5f3492089e4a24a5ba6ce93f5aa257f99` |
| `f4-v1/f0_record.schema.json` | `928f94047f8948cbacb9b16d90e4c1bcf1c859d9c672a45a5091ac079ef5bde6` |
| `f4-v1/f0_rules.json` | `41b722d91de9a082a87cda74e07b99b4d94ca58a633802122729499828c6437c` |

**F4-v2**, the conformity correction of F4-v1 (§3; round 3, §12), registered in v2.2 before it runs. The rules are
unchanged, byte for byte:

| file | sha256 |
|---|---|
| `f0_extract.py` | `f1a7a35b42212c028a2f4ba89ca2b8e7b726591f145162547c0436d35c253cb4` |
| `f0_record.schema.json` | `70aff9b11db6bb5250d2051273969d4b18d040a21b0588754efe8d856717755b` |
| `f0_rules.json` | `41b722d91de9a082a87cda74e07b99b4d94ca58a633802122729499828c6437c` |

`tests/test_f0_extract.py` checks each version separately (`RegistrationLockTest`; four since Amendment 2, below):
the F4-v1 hashes are also pinned in the test, so neither its rows nor its copies can move with a later edit, and the F4-v2 rows must match the
files at the package path. `ConformityV2Tests` run both versions on the same synthetic fixtures and show each
divergence in the table below. Under the lock:

- a run prints only the number of records written and the records file's sha256 (and that the copy verified);
- no aggregate of F4 records, of either version, is computed, read or printed before a reviewed protocol is frozen
  on `main`;
- F4's aggregates cannot change F1-F9, the 2026-11-08 thresholds or §10's regions. Before any aggregate is read, two
  kinds of change are kept apart. A **conformity correction** (§3: a predicate that contradicts this protocol, shown
  blind on a synthetic fixture or by a stage-0 check; new version, regression test, new sha256s registered here
  before it runs, earlier version and hashes kept, affected fields void) is allowed; a failed sentinel test is fixed
  the same way. An **amendment** of the design, a threshold, F1-F9 or §10 is barred; were one ever made, §12 would
  record it as adaptive. Amendment 2 (§12) is that record and the one registered exception: dated, the owner's,
  made before any outcome aggregate of the registered reading was consulted, adaptive to the stage-0 item-6
  calibration counts only, and no licence for any later amendment of the design;
- a failed stage-0 check voids the affected fields (§3); pilot sessions are excluded (§3);
- every session started in the comparator period gets a record (all strata and exposure classes, lost ones
  included), so the count of records is not an outcome.

**What F4-v2 corrects, and what it voids in F4-v1** (round 3; each row has a regression test):

| F4-v1 behaviour | F4-v2 | F4-v1 fields void |
|---|---|---|
| no acting moment after the connection: the state at the horizon's end was used, where §2.4 said unknown | unknown | `exposure_horizon` |
| the 2026-11-08 unit counted copied history and repeated `uuid`s | the session's own records after deduplication | `pop_2026_11_08`, `rule1108_*` |
| a subagent search in both sources counted twice | once per `uuid` and tool-use id | `subagent_searches` |
| start could come from a sidechain record; a file of the same id last changed before the period was dropped; the candidate period came from a file's first line | start from own records outside sidechains; the whole group read; earliest timestamp | `start_utc`, the period's membership, `horizon_complete` and every field bound to the horizon |
| `entrypoint` and `cwd` taken from anywhere in the file, even after the horizon | initial metadata only (§2.2) | `entrypoint_class`, `cwd_class`, `client_version`, `exclusion`, `stratum` |
| sizes in two pooled vectors; no count of delta records | closed per-call `search_calls`; `instruction_deltas` | none (new fields) |

The last two corrections can change any field of some session, and which sessions cannot be known without reading
them, so **F4-v1 is void as a whole for outcomes**: its records, manifest, second copy and hashes are kept as the
record of what ran, and no rate is ever read from them. **Comparator re-extraction** (written for F4-v2 in v2.2; the
registered extractor is F4-v4 since Amendment 2, below): only after the freeze and stage 0, blind and under the same
lock, `extract --period comparator` runs F4-v4 over every comparator session still on disk (planned with the
2026-12-20 run, §3). A session with an F4-v1 record and no F4-v4 record is counted **lost (pruned before the
re-extraction)**, by session id alone, after the freeze. The 30-day retention (§9.1 item 4) makes that loss grow by
about one comparator day for each day the run comes after 2026-12-17. The reading uses F4-v4 records only; F4-v1 is
void for outcomes, and F4-v2 and F4-v3 never wrote records. The versions are never chosen between, field by field or
whole, on observed rates.

**Run receipt, 2026-12-13 (F4-v1; text as in v2.1).** Registration commit `676a346e` pushed before the run.
`freeze-digest` found exactly one block of 1,761 characters in the pre-loss client records and wrote its digest to
the data directory (value not printed). `extract --period comparator` at 17:24:55 UTC, with the three registered
files unchanged: **880 records written**, records file sha256
`a55c2f892b144d4d9fd7298e7af45a8f0bea313a7de6fcb923f4ba4d30f2c0f5`, manifest beside it; records, manifest and digest
file copied to the second location and verified by sha256 at the destination (§8). Nothing else was printed, and the
records were not opened. Sessions started after 2026-12-12 17:24:55 UTC had not finished their 24 h horizon; the
2026-12-20 run completes them (§3).

**Since the receipt (v2.2):** nothing has run. Round 3 read only synthetic fixtures; the F4-v1 records, manifest and
copies were not opened. The 2026-12-20 run re-extracts the whole comparator (above) with F4-v4, the extractor
registered last (Amendment 2).

**F4-v3**, the conformity correction of F4-v2 after stage 0 item 6 failed (§3; the predicate in §4; the record in
§12), registered here before it runs. The schema is unchanged, byte for byte. F4-v2's three files are kept byte for
byte in `f4-v2/`; the F4-v2 table above names the package path where they were registered:

| file | sha256 |
|---|---|
| `f0_extract.py` | `24d748f3d73fa09e1c9e8c14a34fc6d4bbf5b7f249dad37a6f88a834ed5dabd7` |
| `f0_record.schema.json` | `70aff9b11db6bb5250d2051273969d4b18d040a21b0588754efe8d856717755b` |
| `f0_rules.json` | `d2d19030313a4a72f2a3d2e406ae77a60dd04a399c83a2538fb271ebfddb3b49` |

F4-v2 never wrote a record: its classifier ran only in memory, inside the stage-0 viewer. F4-v3 changes `index_kind`
and the fields bound to the index decision (`exposure_at_index`, `timely_attempted`, `timely_executed`,
`timely_delivered`), which are void in F4-v2; eligibility, strata and every other field are equal on the same
fixtures (`ConformityV3Tests`), so stage 0 item 1 (strata, 19 of 20 under the same stratum code) stands. Every run
that §3 and this section call F4-v2 (the comparator re-extraction and the window runs) is F4-v3 from this
registration, under the same lock; F4-v2 is never run on real data. `RegistrationLockTest` checks the three
versions separately: the F4-v1 and F4-v2 hashes are pinned in the test and checked against `f4-v1/` and `f4-v2/`;
the F4-v3 rows must match the package files. The item-6 viewer refuses unless the package files match the latest
release registered here, writes that release and the three hashes into its counts file, and
`stage0_checks.py status` reports an item-6 pass as `stale` once any of the three files changes.

**F4-v4**, the extractor of Amendment 2 (§4, §12), registered here before it runs. The rules are unchanged, byte for
byte; the schema is `f0-record.v3`. F4-v3's three files are kept byte for byte in `f4-v3/`; the F4-v3 table above
names the package path where they were registered:

| file | sha256 |
|---|---|
| `f0_extract.py` | `e64c4dae528c9690031cad62f5f150622ca152cba9fed2eb3a80c16294473707` |
| `f0_record.schema.json` | `1966570d4e66a82b1254799625a911eb539c0d8fdf44bd5dead86b93fd013fa1` |
| `f0_rules.json` | `d2d19030313a4a72f2a3d2e406ae77a60dd04a399c83a2538fb271ebfddb3b49` |

F4-v3 never wrote a record: its classifier ran only in memory, inside the stage-0 viewer (the item-6 re-check,
round 1). F4-v4 emits the primary index decision of §4 in `index_kind` (now only `edit`, `agent` or `none`) and its
bound fields (`exposure_at_index`, `timely_attempted`, `timely_executed`, `timely_delivered`), and F4-v3's
predicate, unchanged, in five new fields (`index_kind_broad`, `exposure_at_index_broad`, `timely_attempted_broad`,
`timely_executed_broad`, `timely_delivered_broad`); every other field is equal to F4-v3's on the same fixtures, and
the five broad fields equal F4-v3's index fields (`AmendmentTwoTests`). Every run that §3 and this section call F4-v2
or F4-v3 (the comparator re-extraction and the window runs) is F4-v4 from this registration, under the same lock;
F4-v3 is never run on real data. `RegistrationLockTest` checks the four versions separately: the F4-v1, F4-v2 and
F4-v3 hashes are pinned in the test and checked against `f4-v1/`, `f4-v2/` and `f4-v3/`; the F4-v4 hashes are pinned
in the test too, so this table, the pinned values and the package files must agree and cannot move together. The
commit that registers them is merged on `main` before any F4-v4 run. The item-6 viewer and the census use F4-v4's
primary decision. `extract` refuses before opening any source unless `stage0_checks.py status` passes every item and
a trace-preflight pass receipt exists from the same UTC day (§3, §8); item 6 passes only through a re-check of round
2 or later with 20 labels, ≥ 19 agreements and the three hashes of this table (§12, Amendment 2). Round 2 is pending.

## 10. What this cannot show, and what it feeds

**Cannot show:** that a search changes a decision (U's question); that T2 causes any rate (before/after, no
concurrent control, changing task mix and season; **[OWNER] F5**); other users, clients or models; need in worker
sessions or after the first index decision; need at a command or an MCP tool that came before the first edit or
agent launch (the index decision, §4; only P_timely_broad looks there, as sensitivity); coverage when need is rare;
that limit 10 improves decisions; the brief's value or the harm of removing it.

**Regions, fixed now.** Each reading is placed by its one-sided 95% exact bound wholly on one side of a pre-declared
line; anything else is **inconclusive: no priority change**. Every region reads only its one-sided bound; no point
criterion enters a region. Denominators: census sessions labelled N1 = yes or no ("unsure" left out, then counted as
yes as a sensitivity reading; `not_applicable_no_index` left out of both, §5); for timely search, N1 = yes sessions
with exposure verified at the index decision (§4, Amendment 2; P_timely_broad never enters a region); for adoption,
window owner sessions with horizon exposure verified. The counts that reach each region are in
`f0-planning-2026-12-13.json`, `decision_regions_one_sided_95` (for example, at 60 labelled sessions N1 is below 0.10
only at ≤ 1 yes and above it only at ≥ 11). That planning predates Amendment 2 and was not recomputed: its numbers
are illustrative, and the eligible and labelled denominators are reported as observed.

**The event and the populations since Amendment 2 (§4, §12).** The index decision is the session's first own Edit,
Write, MultiEdit, NotebookEdit, Agent or Task within the horizon. R1 reads need at that event among census sessions
that have one; R2 reads timely-delivered search among the N1 = yes sessions at that event with exposure verified
there. "Timely" means before that first edit, write or agent launch and may come after an earlier command or MCP
write, so R2 is not "search before the session's first change". Both are conditional populations, narrower than in
v2.2. Their lines, 0.10 and 1/3, are kept as prioritization lines for these populations by the owner's decision
(no new threshold, none moved). P_timely_broad examines only the timing of search against the broad proxy; it never
measures need at a command or an MCP tool and never enters a region.

| reading | line | below (upper bound < line) | above (lower bound ≥ line) |
|---|---|---|---|
| R1: N1 = yes, need at the first index decision, i.e. the first edit, write or agent launch (sessions with one) | 0.10 | need at the first index decision is rare in this window | need at the first index decision is common in this window |
| R2: timely-delivered search among sessions with N1 = yes at the index decision and exposure verified there | 1/3 | timely search is rare where need was found at that event | timely search is not rare where need was found at that event |
| R3: adoption, P_any of verified owner sessions | 0.20 | adoption below the historical threshold | adoption at or above the historical threshold |
| R4: excess, P_any of verified owner sessions | 0.80 | (none) | excess, which takes precedence over R3's label |

R4 reads only the one-sided bound of P_any; the 20,000-character median belongs to the historical label (§4), not to
a region. When §4 makes F0-a inconclusive, that takes precedence over R3 and R4: their numbers are printed without a
region label.

**Feeds**, as prioritization hypotheses the owner weighs and records as a later judgement, never automatic:

- R1 above and R2 below: triggering is a candidate bottleneck where need exists at the index decision; a checkpoint
  study (C against B) from `U-DESIGN-NOTES.md` becomes a candidate, with the census prevalence in its net-effect check
  (at +15 pp on need and −2 pp elsewhere, break-even need 11.8%, `u_inputs`) only for a checkpoint at that same event
  and on the same denominator (need at the first edit, write or agent launch, among sessions with one);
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
| v2.1 → v2.2 | 2026-12-13: voice round 3 on v2.1 (Codex, Grok, Kimi: all "freeze after the listed changes"), the short check of the sequence the owner approved at 14:04 BRT. Their union below, except one conflicting request left to the owner. Voice numbers: Codex §5 items 1-10 (§n.m for a section of its opinion); Grok `required_changes` 1-5 and `findings` f1-f9; Kimi §5 items 1-8 (§2.n for its errors). Raw opinions and receipts in `~/Backups/prereg-memory-utility-2026-12-13/voices-v21/`, outside the repository. |
| v2.2, F4-v3 | 2026-12-14: conformity correction (§3) of the index-decision predicate after stage 0 item 6 failed; extractor and rules registered as F4-v3 (§9.2), predicate and directions in §4; item 6 re-checked on 20 new owner sessions. Also recorded: the declared departures of the live limit arm and V-shadow observer, with the two hashes §5 and §6 required. No design, threshold, F1-F9 or §10 change. Details below. |
| v2.2 → v2.3, Amendment 2 | 2026-12-14: the owner's decision ("B", 02:30 UTC) after the item-6 re-check failed (2 of 20) reopened v2.2 for one change, the registered exception to the bar on design amendments (§3, §9.2). The index decision becomes the first own edit, write or agent launch (§4); F4-v3's (a)-(d) predicate is kept as the secondary broad index decision, read only as the P_timely_broad sensitivity. The event and the populations of P_timely, R1 and R2 change; F1-F9 and every numeric threshold do not. Extractor F4-v4 registered (§9.2); `extract` gated on stage 0 and a same-day trace preflight; item 6 re-checked on 20 new owner sessions (round 2, pending). No outcome aggregate of the registered reading was consulted. Checked by Codex, Grok and Kimi before merge, and refrozen as v2.3. Details below. |
| v2.3, conformity correction of the calendar runner | 2026-12-14: the owner's decision of 10:55 BRT. §3's minimum of ≥ 20 verified in the 2026-11-08 population counts only sessions in arm L5 or started before the arm went live, as §4 reads that rule; the calendar runner had counted every arm. Toward the extension only; made before any window extraction, no aggregate read. Extractor, schema, rules, thresholds and calendar unchanged. Details below. |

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

**v2.1 → v2.2, change by change:**

| # | change | voice(s) | section |
|---|---|---|---|
| 1 | No acting moment after the connection ⇒ horizon class unknown; F4-v1's end-of-horizon substitute removed; regression tests for no tool after the connection, tools only before it, and no moment of known class | Codex 1; Grok 1, f1; Kimi 1, §2.1 | §2.4, §9.2, extractor, tests |
| 2 | The 2026-11-08 unit counted after the `sessionId` and `uuid` filters | Kimi 1, §2.2 | §2.2, §9.2, extractor, tests |
| 3 | Subagent searches once per record `uuid` across transcript and subagent files, and once per tool-use id | Grok f8 | §2.1, extractor, tests |
| 4 | Start from the session's own records outside sidechains; every file of a candidate session id read; period from the earliest timestamp, not a first line | Codex 2 | §2.1, extractor, tests |
| 5 | Eligibility from the initial metadata (up to the first prompt); a later record cannot move a session; the §2.2 sentence now matches table line 4 | Codex 2; Grok f6 | §2.2, extractor, tests |
| 6 | Census: N1 = `not_applicable_no_index` for sampled sessions without an index decision; kept in sample and coverage, no screens, printed apart, out of R1, R2 and the unsure sensitivity; R1 conditional on a decision | Codex 3; Grok 3, f2 | §5, §10 |
| 7 | F0-c: closed per-call `search_calls` keeps each size with its call and limit; `treated_default`, `untreated_explicit_only`, `untreated_no_search`; contamination a separate flag; unknown fidelity apart | Codex 4 | §6, schema, extractor, tests |
| 8 | The explicit-limit share joins F0-a's L5-or-pre-arm list | Grok 5, f5 | §4, §6 |
| 9 | Calendar: closing runs at or after 14:34 UTC on 2027-01-04 and 01-18, else one more closing run; extension decided once after the 01-04 run from complete horizons, starting at the window's end without a gap; combined reading with the window alone beside it; census on the window; transition counted on 2026-12-20 | Codex 5, §3.2; Grok 4, f4 | §3, FEASIBILITY §3 |
| 10 | Unknown exposure: the two allocations kept and called scenarios; extreme bounds L = x/(n+u₀) and U = (x+u₁)/(n+u₁) per outcome; N/A on a zero denominator | Codex 6 | §2.4, §4 |
| 11 | Conformity corrections (blind, regression test, new version and hashes, earlier ones kept, affected fields void) allowed before any aggregate; amendments of design, thresholds, F1-F9 or §10 barred; a sentinel failure follows the correction path | Codex 7; Grok 2, f3; Kimi 7, §2.3 | §3, §9.2 |
| 12 | F4-v1 kept untouched: same bytes in `f4-v1/`, hashes pinned in the test; F4-v2 registered beside it; `RegistrationLockTest` checks the versions separately; `ConformityV2Tests` run both on the same fixtures | Codex 7, §4.3; Kimi 7 | §9.2, `f4-v1/`, tests |
| 13 | F4-v1 void for outcomes (the start and eligibility corrections can reach any field); F4-v2 re-extracts the comparator only after the freeze and stage 0, blind; sessions pruned first are lost; versions never chosen on rates | Codex §4.3; Grok 1; Kimi 8, §4 | §9.2, §3 |
| 14 | R4 on the one-sided bound only; the 20,000-character median stays in the historical label; §4's inconclusiveness takes precedence over R3 and R4 | Codex 8 | §4, §10 |
| 15 | Full write (size checked, synced); second copy through a 0600 temporary file in the destination, sha256 checked before the rename | Codex 9; Kimi 6, §2.5 | §8, extractor, tests |
| 16 | Schema errors print the field path and the rule (schema names), never the value | Grok f7; Kimi 6, §2.5 | §8, extractor, tests |
| 17 | Bash list: synthetic cases pinned in the tests; declared false positives (`ssh`, `tee`, `git tag`, an echoed command) and false negatives (`git add`, other redirections, lower-case SQL), with the direction each moves the index decision | Codex 10, §3.3; Grok f9 | §4, tests |
| 18 | Trace preflight named: read-only, before every scheduled extraction, dated receipt, fail-closed, tests per check | Codex 10, §2.10; Kimi 5 | §8, FEASIBILITY §2, §4 |
| 19 | `instruction_deltas` per record; each weekly run flags a week with no delta records | Codex 10, §2.10 | §2.4, §8, schema, FEASIBILITY §5 |
| 20 | Stage 0 session-id check: a reconnection, a resume and a worker, each its own case, as §6 already said | Codex 10, §2.10; Kimi 4, §2.4 | FEASIBILITY §4 |
| 21 | Freeze package: tests, CI workflow and the `review-utilidade/` line in `.gitignore` are on this branch since `676a346e` (the voices read the main clone, which lacks them); raw opinions never committed | Codex §5 (note); Kimi 2, 3, §2.6 | branch |
| 22 | Status, header and FEASIBILITY at v2.2 | owner (the approved sequence) | header, FEASIBILITY |

Rows per voice: Codex 17, Grok 10, Kimi 10 (a row can cite several voices; 1 row cites the owner). §10's lines and
thresholds, F1-F9 and the 2026-11-08 baseline are unchanged; row 14 drops a duplicate point criterion from R4, which
§4 keeps, decided before any aggregate was read (Kimi 8 asks that §10 not move on F4 data; it did not).

**Not applied in v2.2:**

- *Codex 10, its last clause*: "corrigir os falsos negativos inequívocos de escrita" in the Bash list. It conflicts
  with Grok f9 and its answer 3 ("Não alterar `f0_rules.json` nesta ronda"; a change would void F4's `index_kind`),
  and Kimi accepted the list as it stands. The rules stay byte for byte (same sha256 in both versions); the cases
  are pinned and declared (row 17). The choice is the owner's; if the list changes, it is a conformity correction
  under §3, registered as a new version before any run.
- *Grok 1, its timing*: "reextrair `--period comparator`" now. F4-v2 runs after the freeze and stage 0 instead
  (Codex §4.3, Kimi 8, the owner's sequence); nothing was extracted in round 3.

v2.2 is frozen on `main` on the owner's approval, before any extraction other than F4-v1; F4-v2 runs only after the
freeze and stage 0 (§9.2).

**Amendment 1 (2026-12-13), operational: the census seed.** §5 required the census seed to be made at freeze, 0600
outside git, with its sha256 written in the frozen protocol. At the freeze (v2.2, 2026-12-13 15:38 BRT) no seed was
made and no sha256 was written. The owner approved making it now on 2026-12-13 at 20:45 BRT ("faz o q sugeriu"),
answering a message that said the seed "precisa ser resolvido antes do primeiro lote do censo, em 20/12, como
correção registrada e às cegas". The seed is 32 bytes from Python's `secrets.token_bytes(32)`, made on 2026-12-13 at
23:46:58 UTC in the private data directory (`census-seed.bin`, 0600), with a second copy whose sha256 was recomputed
at the destination and matched (§8). It was made before any census draw or aggregate existed: no census tool was on
`main`, no session id had been hashed with any census key, and no window session had been read for the census.
**census seed sha256 `1f366329b77be652ca53c6a8c0a713e15f1f6100ab2521a2ca5bac87844137ab`** (also in §5; the census
tool reads it from §5 and refuses any other seed). Nothing else changed: the sampling rule (HMAC-SHA256, first 4
bytes big-endian, below 3,650,722,201), the inclusion probability, the design, every threshold, F1-F9 and §10's
regions are as frozen. It supplies a value the frozen text required and lacked; it is neither a conformity
correction of an extractor (§3) nor an amendment of the kind §9.2 bars.

**Conformity correction F4-v3 (2026-12-14), after stage 0 item 6.**

- *What failed.* The owner labelled item 6 on 2026-12-14 at 01:31:42 UTC (item 1, strata, passed 19 of 20 at
  01:29:12): 1 of 20 agreed, below 19. Relations: the owner's first mutating action earlier than the classifier's
  13, later 5, the owner saw none where the classifier had one 1, the same 1; classifier kinds Bash 9, MCP write 7,
  Edit 2, Agent 2 (counts file in the data directory, no text). FEASIBILITY §4 item 6 then fixes the predicate before
  any reading, as a conformity correction (§3).
- *Diagnosis, categories only.* The owner's session ran a category-only listing over the 20 pilot sessions (no text,
  path or argument printed): the classifier's pick was a context-mode `ctx_execute` call in 7, `ssh` 3, `wt` 2, Agent
  2, other Bash 2, and `cp`, Edit, Write and `osascript` 1 each; before it (median 4 actions, at most 22) came mostly
  reads, and a few likely writes the list missed: `git pull`, `git fetch`, a `python3` script, a `bash` script and
  `open`, one session each. The tool stored only the relation, not the owner's pick, so the 13 earlier picks cannot
  be attributed further.
- *Correction.* F4-v3: the predicate and the direction of each change in §4, the hashes in §9.2. The predicate only:
  eligibility, strata, exposure, search levels and the schema are unchanged; F4-v2's index-bound fields are void (it
  wrote no record).
- *Re-check.* The 20 diagnosed sessions are calibration sessions and stay in `pilot-ids.txt`. `stage0_pilot.py
  index-recheck --round 1` labels 20 new owner sessions: none in `pilot-ids.txt`, ranked by HMAC-SHA256(pilot seed,
  `recheck-1|<id>`), a tag no earlier draw used; sessions that feed no reading (started before the comparator, still
  on disk and changed within 28 days, so none is pruned mid-check) come first and the comparator fills the rest; the
  20 go to `pilot-ids.txt` and to the round's own list before the first screen, so a run aborted mid-way shows the
  same 20 again. Same threshold (19 of 20) and screens, with two display changes: the page count and "n = próxima
  página" stand at the top and the bottom of a session with more than one page; and each action shows its tool's type
  first ("lê arquivo", "edita arquivo", "comando", "ferramenta MCP"; no hint of mutating for a command or an MCP tool,
  which is the owner's judgement) under the line "Olhe o TIPO da ação, não o arquivo", because the owner,
  reading an example screen, took "Read x" and "Edit x" for the same action when the file column dominated. Each label
  also records closed categories of the owner's pick and of the classifier's pick (a built-in tool name, a Bash verb
  from a closed list, an MCP tool's short name; never an argument, a path or text), the kind F4-v3 gives the owner's
  pick and the rule that fired, so a failed re-check can be diagnosed from counts. `index` refuses once item 6 has a
  counts file, and a pass counts in `stage0_checks.py status` only with the files it was labelled with. A second
  failure follows the same path (a new version, `--round 2`).
- *Cost to the comparator.* The item-6 pool had 87 comparator owner sessions with a closed horizon; the pilot took 20
  (item 1's 10 owner sessions among them). The re-check takes at most 20 more, so at least 47 remain for the
  comparator reading before the 30-day pruning (§9.2); the re-check's counts file records the exact number.
- *Unchanged.* The design, every threshold, F1-F9, §10, the 2026-11-08 rule, the schema, the census seed and the
  other stage-0 items.

**Declared departures of the live limit arm and the V-shadow observer (recorded 2026-12-14; no design change).**
Both went live on 2026-12-13 with their departures declared in their own pull requests (the limit arm in the
workspace repository, #221, live from 23:59:54 UTC; the observer in #821 and #822, `VSHADOW.md`). They are recorded
here, with two hashes that §5 and §6 required and no frozen text carried:

1. *New-session rule (§6).* §6 reads the timestamp of the transcript's first line; in 188 of 200 recent transcripts
   that line is metadata without one, so the literal rule decides nothing. The shim reads the session's first own
   record with a timestamp, the start of §2.1.
2. *Fidelity (§6).* `/clear` inside a session changes the client's session id without respawning the MCP server:
   later calls stay in the old id's arm and log, have no log line under the new id, and so have **unknown** fidelity
   as §6 defines it. An unreadable shim state (seed, go-live instant, session id or transcript) gives no arm and no
   log line: also **unknown**.
3. *Brief presence (§7).* No run can be verified present or absent: the host's transcripts do not record the system
   prompt and no per-run prompt file persists, so presence is only **inferred** or **unknown** (`VSHADOW.md`,
   departure 2).
4. *Where records live, sizes and keys (§6, §7, §8).* The V-shadow per-run records are on the Mac, without the
   fields §7 keeps on the host (`VSHADOW.md`, departure 1). The shim log carries the limit sent and no returned size,
   so sizes come only from the extractor's `search_calls` (§6, outcomes). The observer's HMAC key
   (`vshadow-key.bin`, 0600, dated 2026-12-14 00:10:49 UTC) had no recorded hash. Recorded now: **observer key
   sha256 `54231c45320c05cd9f5cc5f0ddaf40feff4d0d718c628848d12878e7a9594fb5`**; and, because §6 handles the limit
   seed "as in §5", which writes the seed's sha256 into the protocol, **limit seed sha256
   `566547115d331b706b6ea4270b22ee4a546d58d55972e12473944da355cd876f`** (until now only in the private deploy
   receipt).

`VSHADOW.md` departures 3-5 (live sessions, two added run classes, and the expected-run denominator, inventory and
cost that the observer does not compute) stay declared there.

**Amendment 2 (2026-12-14): the index decision is the owner's criterion; v2.2 reopened for it and refrozen as
v2.3.**

- *What failed, and what is evidence.* The item-6 re-check of F4-v3 (round 1) was labelled on 2026-12-14 at
  02:20:12 UTC: 2 of 20 agreed, below 19. Relations: the owner's pick later than the classifier's 13, the owner saw
  none where the classifier had one 5, the same 2. The owner's picks by kind: an edit or a write 12, an agent launch
  3, none 5; never a command and never an MCP tool. The classifier's: a command 16, the rest an MCP write or a Write.
  In the 18 disagreements the classifier had taken an earlier command or MCP tool: `mkdir` 3, a script run 4, and
  fewer than 3 each of `npm install`, `ssh`, the MCP tool `update_plan`, `uv`, `wt`, `defaults`, `cat` with a
  redirection and `git fetch`. Some are ambiguous by nature (the script runs, `ssh`, `update_plan`: whether they
  change anything cannot be decided from the call); the rest include writes F4-v3 counted as unambiguous (`mkdir`,
  `npm install`, `git fetch`), which the owner, labelling, did not count either. Counts file in the data directory,
  closed categories only, no text; here a category count below 3 prints as "fewer than 3" (counts privacy). Round 1
  is the evidence about the owner's criterion. The first check (F4-v2, 1 of 20) is not: its relations ran the other
  way (the owner's pick earlier than the classifier's in 13, later in 5), and it stored no category of the owner's
  pick.
- *Decision.* Asked on 2026-12-14 "comando conta como «agir»? A. Comando conta (protocolo como está) … B. Só conta
  editar ou escrever arquivo e lançar agente, o critério que você aplicou nas 20 … emenda 2 ao protocolo congelado,
  datada, antes de qualquer resultado ser lido, com conferência rápida das vozes", the owner answered «B» at 02:30
  UTC (23:30 BRT on 2026-12-13).
- *Why.* Round 1 showed the owner applying a narrower criterion than the screen stated: in all 20 labels he picked
  an edit, a write, an agent launch or nothing, while the broad predicate took commands and MCP tools, some ambiguous
  by nature and some unambiguous writes he did not count. A third correction of the command list would keep
  calibrating a classifier against a criterion the owner, labelling, did not apply; the narrower event is his own,
  is extracted mechanically, and leaves no judgement in the classifier. This changes the construct, not a
  classifier's error: v2.2's §4 counted commands and MCP writes on purpose, so it is an amendment, not a conformity
  correction (§3).
- *Change.* §4: the index decision is the session's first own tool use within the horizon among (a) Edit, Write,
  MultiEdit, NotebookEdit and (b) Agent or Task; no command and no MCP tool counts. The previous (a)-(d) predicate
  (F4-v3: the closed Bash list and the MCP write tokens included) is kept, unchanged, as the **broad index
  decision**: P_timely_broad and the timely-broad levels, printed as a sensitivity reading only, never in §10's
  regions, the 2026-11-08 labels or the census; it examines the timing of search, never need. The estimand changes:
  the event (the first edit, write or agent launch, not the first change of any kind); the denominator of P_timely
  and the populations of N1, R1 and R2 (sessions with that event; a session whose only changes are commands or MCP
  tools has no index decision); and the direction of P_timely's bias (the decision can come after an earlier command
  or MCP write, and a search between the two counts as timely, so P_timely is not conservative relative to the broad
  reading). Every place that uses the index decision now means the primary one: §0, §1 (F0-a, F0-b), §2.4, §4, §5,
  §10. The planning numbers (`f0-planning-2026-12-13.json`) predate the amendment and are not recomputed; the
  denominators are reported as observed.
- *Extractor.* F4-v4 (§9.2): `index_kind` is the primary decision (`edit`, `agent`, `none`) and its four bound fields;
  five new fields carry the broad one (`index_kind_broad`, `exposure_at_index_broad`, `timely_attempted_broad`,
  `timely_executed_broad`, `timely_delivered_broad`), equal to F4-v3's index fields on the same fixtures; schema
  `f0-record.v3`; rules unchanged. `AmendmentTwoTests` show on synthetic sessions that the two decisions differ
  exactly where the broad one is a command or an MCP write. `extract` refuses before opening any source unless every
  stage-0 item passes and a trace-preflight pass receipt exists from the same UTC day. The F4-v4 hashes are pinned in
  `RegistrationLockTest`. F4-v3 is kept in `f4-v3/`. The census and the item-6 viewer use the primary decision.
- *What item 6 now checks.* The extraction of a mechanical event (the order of the session's own records, the 24 h
  horizon, sidechains and deduplication) against the owner on new sessions, ≥ 19 of 20. The owner checks his choice
  in the rendered list; agreement is on the selected call (its record's position and, within one message, its
  block's position), while timeliness keeps §4's per-message order. `index-recheck --round 2` draws 20 owner sessions
  outside `pilot-ids.txt` and outside round 1's own list (`recheck-01-ids.txt`; a missing earlier list refuses),
  ranked by HMAC-SHA256(pilot seed, `recheck-2|<id>`), the sessions that feed no reading first, as in round 1. Its
  screen asks «Qual é a PRIMEIRA ação do tipo "edita arquivo", "escreve arquivo" ou "lança agente"? 0 = nenhuma nas
  24 h» and keeps the type column, the pages and `v N`. Item 6 passes only through a re-check of round 2 or later
  with 20 labels, ≥ 19 agreements and F4-v4's registered hashes; the earlier draws are history. **Round 2 is
  pending**: until its receipt, stage 0 is not passed, `extract` refuses, and no real data is read. Round 1's 20
  sessions stay pilot; whether F4-v4 agrees with the owner on them is not computed (they are not scored again, and
  the counts keep relations and categories, not positions).
- *Cost to the comparator.* A `--dry-run` of round 2 (counts only, run before the pull request) found 87 comparator
  owner sessions with a closed horizon still on disk and no drawable owner session that feeds no reading (round 1
  used them), so round 2 takes its 20 from the comparator and leaves 37 for the comparator reading (round 1 had left
  57). The 37 are a projection from the draw, before pruning and before the reading's own filters (eligibility,
  horizon, exposure); the counts file of round 2 records the number at labelling, and pruning lowers it by about one
  comparator day for each day the re-extraction comes after 2026-12-17 (§9.2).
- *Before any result, and the exception.* No outcome aggregate of the registered reading (rates, timely levels,
  exposure classes, census labels) was consulted: the F4-v1 records stay unopened (§9.2), no F4-v2, F4-v3 or F4-v4
  extraction has run, and no census batch has run. The only aggregates seen were stage-0 calibration counts
  (agreement relations and closed categories of the picks in 40 pilot sessions, excluded from every reading). §3
  bars a design amendment "before any aggregate is read", and those counts are aggregates, so this is not a change
  v2.2 permitted: it is the one registered exception to that bar (§3, §9.2), dated, the owner's, adaptive to the
  item-6 calibration counts only, and no licence for any later amendment of the design, least of all after an
  outcome aggregate. The owner's decision reopened v2.2 for this change alone; with the voices' changes applied
  (below) the protocol is refrozen as v2.3.
- *Changed and unchanged.* Changed: the event, the denominators of P_timely, R1 and R2, the direction of P_timely's
  bias, and the N1 population (above); the extractor and the schema, only to represent the primary and broad
  decisions separately; the stage-0 gate. Unchanged: F1-F9; every numeric threshold (item 6's 19 of 20, and §10's
  lines 0.10 and 1/3, kept for the new populations); the 2026-11-08 rule; eligibility, strata, the exposure rule, the
  search levels; the census sampling and seed; the other stage-0 items.

**Amendment 2, voice check (2026-12-14), change by change.** Codex, Grok and Kimi read the pull request: all
"aprovar após mudanças". Their union is applied below. Voice numbers: Codex items 1-5; Grok's verdict items 1-4 and
findings F1-F8; Kimi's blockers B1-B4, prioritized findings A1-A2, its answer to the first question (Q1), its required
changes 1-4 and its judgement points. Raw opinions and receipts stay outside the repository, beside the earlier
rounds'.

| # | change | voice(s) | section |
|---|---|---|---|
| 1 | Item-6 agreement on the selected call: the block's position within its message as tie-break, so a Read and an Edit of one message are two positions; timeliness keeps §4's per-message order; regression test; the view checked against the extractor's own horizon, copied-history, sidechain and duplicate filters on fixtures | Codex 2 | §12, STAGE0.md, `stage0_pilot.py`, tests |
| 2 | `extract` refuses before opening any source unless every stage-0 item passes and a trace-preflight pass receipt exists from the same UTC day; fixtures for missing receipts, a pending round, a hash mismatch, a short count and a stale trace receipt | Codex 1; Kimi B4 | §3, §9.2, `f0_extract.py`, `stage0_checks.py`, tests |
| 3 | Item 6 passes only through a re-check of round 2 or later with 20 labels, ≥ 19 agreements and the hashes of the release registered last | Codex 1 | §9.2, §12, STAGE0.md, `stage0_checks.py`, tests |
| 4 | F4-v4 hashes pinned in the test: the table, the pinned values and the files must agree | Kimi B4 | §9.2, tests |
| 5 | A missing earlier round's id list refuses the next round (fail-closed) | Kimi A2 | §12, `stage0_pilot.py`, tests |
| 6 | "Failed the same way" removed: the first failure ran the other way and stored no owner category; round 1 is the evidence and includes unambiguous writes (`mkdir`, `npm install`, `git fetch`) | Grok 1, F2; Codex 5 | §12 |
| 7 | "Before any outcome existed" and "Only the wording … moved" removed; the change of estimand (event, denominator, direction of P_timely's bias, N1 population) stated; the unchanged list kept to what did not change | Grok 2, F4; Codex 5; Kimi B1, change 2 | §4, §12 |
| 8 | Amendment 2 named as the one registered exception to the bar in §3 and §9.2, adaptive to item-6 calibration counts only, no licence for later amendments; "no outcome aggregate of the registered reading was consulted" | Grok 3, F5; Codex 5; Kimi Q1, change 1 | §3, §9.2, §12 |
| 9 | Protocol marked v2.3, refrozen by the owner's decision of 2026-12-14 02:30 UTC | Kimi Q1 | header, §12 |
| 10 | §9.2 lists four versions; the reading uses F4-v4 records only; the comparator re-extraction and the 2026-12-20 run are F4-v4 | Kimi B2, change 4 | §3, §9.2 |
| 11 | The event named in §0 and §10; "timely" is before the first edit, write or agent launch and may follow an earlier command or MCP write; R1 (0.10) and R2 (1/3) kept as lines for the conditional populations, no new threshold; R2's label and the feeds worded for that event; U's use of the prevalence conditioned on the same event and denominator; P_timely_broad measures timing only, never need, never in a region | Grok 4, F3; Codex 3; Kimi B1, change 3 | §0, §4, §10 |
| 12 | The 60-session planning examples marked as pre-amendment and not recomputed | Grok 4, F4; Kimi change 3 | §5, §10 |
| 13 | `git add` and lower-case SQL identified as F4-v2's misses; P_timely_broad no longer called conservative | Codex 3 | §4 |
| 14 | Round 2 marked pending; F4-v4 named the operating version; the 37 comparator owner sessions a projection before pruning and filters | Codex 5; Kimi B3 | §3, §12, FEASIBILITY, STAGE0.md |
| 15 | FEASIBILITY synced: status, built pieces, calendar and conclusion (no "ready to freeze", no F4-v2 run) | Kimi B3, change 4 | FEASIBILITY |
| 16 | Every MCP pick recorded as `mcp:other` under F4-v4; the exporter refuses a canary MCP name | Codex 4 | STAGE0.md, `stage0_pilot.py`, `stage0_pilot_export.py`, tests |
| 17 | Declared: the census block masks nox-mem records, not content another tool copies from a nox-mem result, which screen 2 can show | Codex 4 | §5, CENSUS.md |
| 18 | Counts privacy: the item-6 counts file keeps no pick margin or joint `pairs` cell below 3 (relations, kinds and agreement stay exact); this section prints category counts below 3 as "fewer than 3" | Kimi, judgement point | §12, STAGE0.md, `stage0_pilot_export.py`, tests |

Not applied: Kimi A1 ("the frozen F4-v3 copies are missing"): they were left out of the review diff on purpose and
are in the pull request byte for byte, checked by `RegistrationLockTest`. Grok F6 asked whether the item-6 comparison
uses the primary or the broad predicate: the primary (`Rules.index_kind`), as `pick_rule` and the tests show; no
change. Also fixed while testing: an unclosed receipt file in `stage0_checks.py` could print a `ResourceWarning`
naming a data-directory path on stderr.

**Conformity correction of the calendar runner (2026-12-14), the owner's decision of 10:55 BRT.**

- *What contradicted the protocol.* `f0_calendar.py` (#826) counted §3's second minimum (≥ 20 verified in the
  2026-11-08 population) over every arm. §4 reads the 2026-11-08 rule only on sessions in arm L5 or started before
  the arm went live, because L10 changes the delivered size: an L10 session can never be used by that reading, so
  counting it toward the reading's minimum could close the window without the 20 sessions the rule needs. Shown on
  synthetic fixtures (`tests/test_f0_calendar.py`), not on data.
- *Decision.* The owner, 2026-12-14 10:55 BRT (13:55 UTC), "sim faz o que recomendou", answering whether that
  minimum should count only the sessions with 5 results (L5 or pre-arm) or stay as it was.
- *Correction.* The runner counts that minimum on L5 and pre-arm sessions only. The arm of each session is the
  census's (`census.py`: `read_arm_log` on the shim's log, `read_live_at` from the deploy receipt, `arm_of` with the
  record's `start_utc`); L10, contaminated, `refused_trace` and `no_log` sessions do not count and are reported apart
  in `runs/extension-decision.json` (schema v2); a missing or malformed log or deploy receipt fails the decision
  (fail-closed). The owner minimum (≥ 40 window owner sessions with horizon exposure verified) is unchanged.
  Regression tests on fixtures; seven mutations of the count were each caught.
- *Direction.* The count can only fall, so the correction can only move the decision toward the extension; it never
  shortens the study.
- *No aggregate read.* Made before the first window extraction (due 2026-12-20): no window or transition record
  existed, and no aggregate of any reading was consulted.
- *Unchanged.* The extractor, schema and rules (F4-v4, hashes in §9.2: no new version, since the extractor is not
  touched), every threshold, F1-F9, §10, the calendar and the census. Not an amendment: it brings the runner into
  line with §4, which the minimum already implied.
