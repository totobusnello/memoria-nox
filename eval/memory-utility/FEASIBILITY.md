# Feasibility of protocol v2.3: F0 field reading, need census, MCP limit arm, V-shadow

Status: **companion of [`PROTOCOL.md`](PROTOCOL.md) v2.3** (v2.2 frozen on 2026-12-13; reopened for Amendment 2 and
refrozen as v2.3 by the owner's decision of 2026-12-14 02:30 UTC, PROTOCOL §12). **Run so far:** the F4-v1
extraction under its lock (PROTOCOL §9.2) and the stage-0 checks; the shim limit arm and the V-shadow observer are
live (below). **Not run:** any F4-v2, F4-v3 or F4-v4 extraction and any census batch; stage 0 waits only for item
6, round 2 (PROTOCOL §12). Inventory taken on 2026-12-13 by local reads on the owner's Mac (counts and field names only) and by reading
files of this repository; no provider call, agent run or host write. The feasibility of the lab study U (v1 §1-§3 of
this file) is condensed in [`U-DESIGN-NOTES.md`](U-DESIGN-NOTES.md) §1; the full v1 text is at commit `4248b333` of
this branch. Decisions are the **[OWNER]** ids of PROTOCOL §11 (recorded 2026-12-13 14:04 BRT).

## 1. Data sources and retention

| source | where | gives | holds text? | retention |
|---|---|---|---|---|
| Mac transcripts | `~/.claude/projects/*/<session>.jsonl` (top level; the only root on the Mac) | session start; stratum fields (`promptSource`, `turnOrigin`, `agentName`, `entrypoint`, `scheduledTaskId`, `isSidechain`, `cwd`); tool calls and results with timestamps; usage; `mcp_instructions_delta` attachments; client `version` | yes: prompts, queries, results, replies (read in memory only) | deleted 30 days after the last change (PROTOCOL §9.1 item 4) |
| MCP connection logs | `~/Library/Caches/claude-cli-nodejs/*/mcp-logs-nox-mem/*.jsonl` | `sessionId`, timestamps, connection events (`debug` lines), `cwd` | a `debug` or `error` line can carry text and `cwd` is a path: only closed prefixes are matched and only the `cwd` class is written | none seen: files since 2026-06-11 |
| shim handshake cache | `~/.cache/nox-mem-mcp-shim/handshake.json` | `saved_at`, `initialize` (the T2 text), `tools` | the T2 text with the production scope sentence | rewritten at every remote spawn; **not read by the extractor** (the expected digest comes from pre-loss client records, PROTOCOL §2.5) |
| shim arm log (live since 2026-12-13) | data directory | UTC time, session id, arm, event, integer limit sent | no | deleted after the §6 reading |
| VPS brief files | `agents/<p>/brief/MEMORY.md` on the production host | the brief each run receives | yes: memory items | rewritten every 15 minutes (`../../specs/2026-10-14-7b-brief-action-probe-design.md` §1) |
| `brief_log` | nox-mem database on the host | brief ids and item ids over time | ids only | stage 0 |
| VPS agent transcripts | three roots on the host; one live root pruned at 7 days, an archive keeps copies | per-run usage (input, cache creation, cache read, output); per-run system prompt or prompt snapshot, if recorded | yes (host only) | `../../audits/2026-10-14-brief-usage.md` § "2026-10-22 — rerun" |
| `search_telemetry` | production nox-mem database | `query_hash` per search (pre-existing; PROTOCOL §8) | a hash of the query | stage 0 (oldest row, pruning job) |

Per-session exposure needs no stored text: the digest of the nox-mem block is computed in memory and only the class
is written. The census fits inside the Mac's 30-day retention with weekly batches; the 7-day pruning concerns one VPS
root and only affects V-shadow, whose per-run extractor runs daily and also reads the archive.

## 2. Pieces: what exists and what must be built

Each built piece lands with tests before it touches real data.

| piece | content | status | estimate |
|---|---|---|---|
| F0 extractor | `f0_extract.py` + `f0_record.schema.json` + `f0_rules.json`: transcripts + MCP logs → closed-schema per-session record (stratum, exclusion, 2026-11-08 unit, exposure at the index decision and over the horizon, index-decision kind, search levels, timely levels, gets, other nox-mem calls, subagent searches, result lines and characters, the closed per-call `search_calls`, `instruction_deltas`, tokens, horizon completeness, lost sessions); digest freeze; private storage and verified atomic copy; `tests/test_f0_extract.py` (sentinels, schema closure including nested objects, sanitized errors with schema field and rule, exposure, index decision, Bash calibration cases, eligibility, dedup, periods, horizon, permissions, full and atomic writes, registration lock for both versions, F4-v1 against F4-v2 on the same fixtures) | **F4-v1** built, registered and run 2026-12-13, kept in `f4-v1/`; **F4-v2** (round-3 conformity corrections) built with regression tests and registered in v2.2, not run, kept in `f4-v2/`; **F4-v3** (stage-0 item-6 correction) registered, not run, kept in `f4-v3/`; **F4-v4** (Amendment 2: primary index decision = first edit, write or agent launch; F4-v3's predicate kept as the broad one; `extract` gated on stage 0 and a same-day trace preflight) registered, the operating version, not run (PROTOCOL §9.2, §12) | done |
| trace preflight | read-only check of the production host before every scheduled extraction: `NOX_SEARCH_TRACE` in the server's launch environment, a reader in the served build, any trace file; writes nothing on the host; dated pass or fail receipt in a closed format in the data directory; a run without a same-day pass receipt is void (PROTOCOL §8), and `extract` refuses without one; tests per check and for an unreadable state | built (`trace_preflight.py`, stage 0 item 4; #819) | done |
| census tool | HMAC sampler (4 bytes); terminal-only viewer (refuses outside a TTY, under Claude Code or CI; strips control sequences; clears screen and scrollback); three screens with staged locks; fixed-length placeholder and decoy; reveal; separate counts exporter with complementary suppression; queue deletion at close; sentinel tests | built (`census.py`, `census_export.py`, `CENSUS.md`; #820), primary index decision since Amendment 2; no batch run | done |
| shim limit arm | HMAC arm from the client's session id; new-session rule; `limit: 10` added to default-limit `nox_mem_search` calls in L10; closed text-free log with the limit sent; refusal when `NOX_SEARCH_TRACE` is set or unreadable; tests including revert; PR in the workspace repository | live since 2026-12-13 23:59:54 UTC (workspace #221; departures in PROTOCOL §12) | done |
| F0 report | aggregates, Wilson and one-sided exact bounds, §10 regions, the 2026-11-08 rule's two readings, unknown bounds, census tables, limit-arm medians | to build; interval code exists (`f0_planning.py`) | 0.5 day |
| V-shadow observer | read-only job on the host at each refresh (`mode=ro` + `query_only`, or a backup-API copy): brief characters, bytes, items, two change indicators (digests kept on the host) **[OWNER] F6** | live, read-only from the Mac (`vshadow_observer.py`, `VSHADOW.md`; #821, #822) | done |
| V-shadow per-run extractor | per-run usage and presence class from the three roots, deduplicated by run key, collected daily; expected-run denominator from the gateway schedule; closed-schema record on the host | in the observer, with declared departures (records on the Mac, presence only inferred or unknown, no expected-run denominator; `VSHADOW.md`) | done, with departures |
| critical-rule inventory | item kinds from nox-mem; normalized substring match against the agents' always-loaded files; resolved, unresolved, ambiguous, colliding; counts out, list stays on the host | not computed by the observer (declared departure, `VSHADOW.md`) | open |

Removed in v2.1: token calibration through a counting endpoint (F7 = no) and the attach switch with its rollback
exercise (F8 removed from this protocol). Added in v2.2: the trace preflight. Left to build: the F0 report (about
0.5 day); the V-shadow inventory, expected-run denominator and cost stay declared departures (`VSHADOW.md`).

## 3. Cost and calendar

- **Model calls:** none for F0 beyond the owner's normal use. The L10 arm hands the agent more text: front B's
  rendered medians are 11,657 against 5,982 characters per search at limits 10 and 5 (3.11.6 engine; 11,541 against
  6,212 for the production engine; `../../audits/2026-12-13-frente-b-search-replays.md` L272-277), about +5.5k
  characters, roughly +1.4k tokens at 4 characters per token (an approximation), per default-limit search in L10,
  on the subscription allowance. V-shadow: no provider call (F7 = no).
- **Owner time:** stage-0 checks about 1 h (strata and index-decision samples); census about 1 h a week for 4 weeks
  (about 60 sessions, `f0-planning-2026-12-13.json` `sampling`); review of items without a normalized copy about 1 h.
  About 6 h over 4-6 weeks.

| when | F0 | V-shadow |
|---|---|---|
| 2026-12-13 | F4-v1: extractor, schema, rules and tests registered by sha256; expected digest frozen; comparator run (records and sha256 only). Round 3 of the voices; F4-v2 registered in v2.2 (nothing run) | |
| week of 2026-12-14 | owner's approval and freeze of v2.2; stage 0 (fail-closed); trace preflight; census tool; shim arm PR | stage 0 on the host; observer (after F6); per-run extractor |
| 2026-12-20 | F4-v4 comparator re-extraction (blind; completes its horizons); transition count; first window extraction; census batch; each run after stage 0 passes and a same-day pass receipt of the trace preflight, which `extract` checks itself | 14-day collection from the observer's start |
| 2026-12-27, 2027-01-03 | window extractions; census batches | |
| 2027-01-04, at or after 14:34 UTC | window closing run; extension decided once, from complete horizons only | |
| 2027-01-10, 01-17 | last census batch (01-10); extension extractions if used | reading within 7 days of the window's end |
| 2027-01-18, at or after 14:34 UTC | extension closing run, if used (a later closing run if it starts earlier) | |
| 2027-01-11 (01-25 with the extension) | F0 reading | |

Every F0 run after 2026-12-13 is F4-v4 (Amendment 2; F4-v2 in v2.2) and waits for stage 0, including item 6's
round 2 (pending), and a same-day trace-preflight pass receipt; `extract` refuses otherwise, and a run that waits is
made as soon as both hold. Comparator sessions pruned before the re-extraction are lost: about one comparator day
for each day it comes after 2026-12-17 (30-day retention).

## 4. Preconditions to check in stage 0 (read-only; any failure blocks real data, F4 included)

1. **Strata:** the classifier of PROTOCOL §2.2 against the owner's judgement on 20 sessions drawn 10 from those
   classified owner and 10 from the rest; at least 19 agree, else it is fixed before any reading. The 20 become pilot
   sessions (`pilot-ids.txt`).
2. **Session id:** the `CLAUDE_CODE_SESSION_ID` the shim receives equals the transcript's `sessionId` in three
   separate cases, each of which must pass: a reconnected session, a resumed session and a worker (PROTOCOL §6).
3. **Digest:** frozen by `f0_extract.py freeze-digest` from pre-loss client records (one distinct digest, 1,761
   characters); it equals the injected block of at least one session started after 2026-12-13 14:37 UTC (checked by
   digest equality only).
4. **Trace:** fails if `NOX_SEARCH_TRACE` is set in the server's launch environment, if the served build has a
   reader, or if any trace file exists. The same three checks are the trace preflight, run before every scheduled
   extraction with a dated receipt; fail-closed (PROTOCOL §8).
5. **Retention:** `cleanupPeriodDays` absent or ≥ 30 (the extractor also refuses otherwise).
6. **Index decision:** the extractor's index decision (PROTOCOL §4, Amendment 2: the session's first own edit,
   write or agent launch within the horizon) on 20 owner sessions checked by hand against the owner's answer to
   «Qual é a PRIMEIRA ação do tipo "edita arquivo", "escreve arquivo" ou "lança agente"?»; at least 19 agree, else
   it is fixed before any reading. What is checked is the extraction of a mechanical event: the order of the
   session's own records, the 24 h horizon, sidechains and deduplication. Pilot sessions as in item 1. History: on
   2026-12-14 the broad predicate (commands and MCP writes included) failed twice, 1 of 20 (F4-v2) and 2 of 20 in
   the re-check (F4-v3, round 1); the owner then chose the narrower criterion (Amendment 2, F4-v4), and round 2
   labels 20 new owner sessions outside the pilot and round 1, with the picks' categories recorded (PROTOCOL §12).
   Agreement is on the selected call (within one message, its block's position), which the owner checks in the
   rendered list. Only a re-check of round 2 or later with 20 labels, ≥ 19 agreements and F4-v4's registered hashes
   passes item 6; **round 2 is pending**.
7. **VPS:** the brief cron runs and the files are fresh; whether a per-run record of the system prompt exists (the
   presence classes depend on it); the archive root still copies; how long `brief_log` keeps its rows; the gateway
   schedule is readable; `search_telemetry`'s oldest row and whether a job prunes it.

## 5. Risks

1. **Too few owner sessions** over the holidays: one pre-set extension, then "inconclusive" with counts (PROTOCOL §3).
2. **The exposure record is a client-internal attachment** (`mcp_instructions_delta`) that a client update could
   rename or drop: such sessions fall into "unknown", the client version is recorded, and each weekly run counts
   sessions with `instruction_deltas` > 0 and flags a week with none (PROTOCOL §8).
3. **One labeller who built the memory:** the census hides searches behind a fixed placeholder (with a decoy when
   there was none), locks labels screen by screen, allows "unsure", and reports that there is no second labeller and
   that the placeholder's bias is unmeasured.
4. **Private text everywhere in the sources:** in-memory reads, closed schemas, sentinel tests, sanitized errors,
   aggregates only (PROTOCOL §8).
5. **A job on the production host:** read-only enforced, approved (F6), no change to delivery.
6. **F4 predicate found wrong:** round 3 found F4-v1 diverging from the protocol; F4-v2 corrects it blind, F4-v1 is
   void for outcomes, and comparator sessions pruned before the re-extraction (F4-v4 since Amendment 2) are lost
   (PROTOCOL §9.2). A later failure
   in stage 0 follows the same conformity-correction path (PROTOCOL §3); after two item-6 failures the owner amended
   the index decision itself (Amendment 2, PROTOCOL §12), and each re-check round takes 20 more owner sessions.

## 6. Feasible as stated?

Yes. Exposure per session is decidable without storing text, the census fits inside the Mac's 30-day retention with
weekly batches, and F4-v1 recorded the comparator under the lock without reading any outcome; F4-v4 re-extracts it
blind once stage 0 passes, losing only what is pruned by then. The census must
label each batch before its oldest session reaches day 25.
