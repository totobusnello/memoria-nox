# Feasibility of protocol v2: F0 field reading, need census, MCP limit arm, V-shadow

Status: **companion of [`PROTOCOL.md`](PROTOCOL.md) v2; draft; nothing run.** Inventory taken on 2026-12-13 by local
reads on the owner's Mac (counts and field names only) and by reading files of this repository; no provider call,
agent run or host write. The feasibility of the lab study U (v1 §1-§3 of this file) is condensed in
[`U-DESIGN-NOTES.md`](U-DESIGN-NOTES.md) §1; the full v1 text is at commit `4248b333` of this branch. Decisions are
the **[OWNER]** ids of PROTOCOL §11.

## 1. Data sources and retention

| source | where | gives | holds text? | retention |
|---|---|---|---|---|
| Mac transcripts | `~/.claude/projects/*/<session>.jsonl` (top level) | session start; stratum fields (`promptSource`, `turnOrigin`, `agentName`, `entrypoint`, `scheduledTaskId`, `isSidechain`, `cwd`); tool calls and results with timestamps; usage; `mcp_instructions_delta` attachments; client `version` | yes: prompts, queries, results, replies (read in memory only) | deleted 30 days after the last change (PROTOCOL §9 item 4) |
| MCP connection logs | `~/Library/Caches/claude-cli-nodejs/*/mcp-logs-nox-mem/*.jsonl` | `sessionId`, connection and tool-call timestamps, tool names, durations | no arguments; a tool error line can carry an error message, and `cwd` is a path: only closed patterns are read | none seen: files since 2026-06-11 |
| shim handshake cache | `~/.cache/nox-mem-mcp-shim/handshake.json` | `saved_at`, `initialize` (the T2 text), `tools`: the expected digest's source | the T2 text with the production scope sentence | rewritten at every remote spawn |
| shim arm log (to build) | data directory | UTC time, session id, arm, event | no | deleted after the §6 reading |
| VPS brief files | `agents/<p>/brief/MEMORY.md` on the production host | the brief each run receives | yes: memory items | rewritten every 15 minutes (`../../specs/2026-10-14-7b-brief-action-probe-design.md` §1) |
| `brief_log` | nox-mem database on the host | brief ids and item ids over time | ids only | not checked for this draft (stage 0) |
| VPS agent transcripts | three roots on the host; one live root pruned at 7 days, an archive keeps copies | per-run usage (input, cache creation, cache read, output) | yes (host only) | `../../audits/2026-10-14-brief-usage.md` § "2026-10-22 — rerun" |

Per-session exposure needs no stored text: the digest of the nox-mem block is computed in memory and only the class
(verified, absent, unknown) is written. The census is feasible inside the Mac's 30-day retention with weekly batches;
the 7-day pruning concerns one VPS root and only affects V-shadow, whose per-run extractor runs daily and also reads
the archive.

## 2. Pieces: what exists and what must be built

Each built piece lands on `main` with tests before it touches real data. Estimates are the drafting agent's.

| piece | content | status | estimate |
|---|---|---|---|
| F0 extractor | transcripts + MCP logs → closed-schema per-session record: stratum, exclusion reason, 2026-11-08 population flag, exposure class, index decision kind, search, get and other read counts, timely search, subagent searches, explicit-limit share, delivered characters and results per search, tokens; idempotent weekly runs; tests: schema, sentinels, the 2026-11-08 predicates on fixtures, index-decision fixtures, a refusal to write any field outside the schema | to build (`measure.py` is not reused: it kept raw queries, PROTOCOL §8) | 1-1.5 days |
| census tool | HMAC sampler; terminal screen with nox-mem calls, results and later assistant text removed; label lock; reveal; counts file; queue deletion at close; sentinel tests | to build | 0.5-1 day |
| shim limit arm | HMAC arm from the client's session id; `limit: 10` added to default-limit `nox_mem_search` calls in L10; text-free log; refusal when `NOX_SEARCH_TRACE` is set; tests; PR in the workspace repository | to build; the shim exists (`~/Claude/scripts/nox-mem-mcp-shim.mjs`) | 0.5 day |
| F0 report | aggregates, Wilson and exact intervals, the 2026-11-08 rule, census tables, limit-arm medians | to build; interval code exists (`f0_planning.py`) | 0.5 day |
| V-shadow observer | read-only job on the host at each refresh: brief characters, bytes, items, changed-since-previous (digest kept on the host) **[OWNER] F6** | to build | 0.5 day |
| V-shadow per-run extractor | per-run usage from the three roots, collected daily; presence class; closed-schema record on the host | to build; trace detectors of `../../audits/2026-10-14-brief-usage.py` show the roots | 0.5-1 day |
| token calibration | ≤ 20 briefs through the token-counting endpoint **[OWNER] F7** | to build | 0.1 day |
| critical-rule inventory | item kinds from nox-mem, normalized substring match against the agents' always-loaded files; counts out, list stays on the host | to build | 0.5 day |
| attach switch and rollback exercise | default-on switch scoped to a fictitious agent, PR in the platform repository **[OWNER] F8**; three off/on cycles | to build | 0.5-1 day |

Total: about **4.5-7 days** of agent sessions, against 6.5-11.5 for v1's U plus V-live (v1 §1.2 of this file).

## 3. Cost and calendar

- **Model calls:** none for F0 beyond the owner's normal use. The L10 arm hands the agent more text: front B's
  rendered medians are 11,657 against 5,982 characters per search at limits 10 and 5 (3.11.6 engine; 11,541 against
  6,212 for the production engine; `../../audits/2026-12-13-frente-b-search-replays.md` L272-277), about +5.5k
  characters, roughly +1.4k tokens at 4 characters per token (an approximation), per default-limit search in L10,
  on the subscription allowance. V-shadow: up to 20 token-counting calls, no generation.
- **Owner time:** stage-0 checks about 0.5 h; census about 1 h a week for 4 weeks (about 59 sessions,
  `f0-planning-2026-12-13.json` `sampling`); critical-rule review about 1 h; four approvals (F4, F6, F7, F8). About
  5-6 h over 4-6 weeks.

| when | F0 | V-shadow |
|---|---|---|
| week of 2026-12-14 | stage 0; extractor and tests; comparator extraction (F4) from about 2026-12-17; shim arm PR; census tool; review and freeze of v2 | observer (after F6); per-run extractor |
| 2026-12-20, 12-27, 2027-01-03, 01-04 | weekly extractions; census batches | 14-day collection from the observer's start |
| 2027-01-10 | last census batch | reading within 7 days of the window's end; rollback exercise after the observer |
| 2027-01-11 (01-25 with the extension) | F0 reading | |

## 4. Preconditions to check in stage 0 (read-only)

1. **Strata:** the classifier of PROTOCOL §2 against the owner's judgement on 20 random sessions; at least 19 agree,
   else it is fixed before any extraction.
2. **Session id:** the `CLAUDE_CODE_SESSION_ID` the shim receives equals the transcript's `sessionId` (3 sessions).
3. **Digest:** the expected digest computed from the shim cache equals the injected block of at least one session
   started after 2026-12-13 14:36 UTC.
4. **Trace:** by name only, the served build has no `NOX_SEARCH_TRACE` reader or it is unset in the server's launch
   environment.
5. **Retention:** the Mac client's retention not lowered (no `cleanupPeriodDays` below 30).
6. **Index decision:** the classifier on 20 sessions checked by hand (the drafting agent's fixtures plus an owner
   sample of 5).
7. **VPS:** the brief cron runs and the files are fresh; whether a per-run presence signal exists; the archive root
   still copies; how long `brief_log` keeps its rows.

## 5. Risks

1. **Too few owner sessions** over the holidays: one pre-set extension, then "inconclusive" with counts (PROTOCOL §3).
2. **The exposure record is a client-internal attachment** (`mcp_instructions_delta`) that a client update could
   rename or drop: such sessions fall into "unknown", the client version is recorded, and the weekly extraction
   flags a week with no delta records.
3. **One labeller who built the memory:** the census screen hides searches and results and locks the labels before
   the reveal, "unsure" is allowed, and there is no second labeller to measure agreement (nobody else knows the
   context); the report says so.
4. **Private text everywhere in the sources:** in-memory reads, closed schemas, sentinel tests, aggregates only
   (PROTOCOL §8).
5. **A job on the production host:** read-only, approved (F6), no change to delivery; the attach switch is scoped to a
   fictitious agent (F8).

## 6. Feasible as stated?

Yes. Exposure per session is decidable without storing text, and the census fits inside the Mac's 30-day retention
with weekly batches. Two dates matter: the comparator loses about a day of sessions to pruning for each day of
delay from about 2026-12-17 (F4), and the census must label each batch before its oldest session reaches day 25.
