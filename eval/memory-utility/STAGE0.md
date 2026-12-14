# Stage 0 tools (FEASIBILITY §4; PROTOCOL v2.3 §3, §5, §8; Amendment 2 in §12)

Implementation of the stage-0 checks of the frozen protocol. The tools change no design; item 6 failed on
2026-12-14 and led to the F4-v3 conformity correction of the extractor, and its re-check (round 1) failed
too and led to Amendment 2 and F4-v4 (PROTOCOL §4, §9.2, §12): the index decision is the first own edit,
write or agent launch. `RegistrationLockTest` pins F4-v1's, F4-v2's and F4-v3's sha256s and checks F4-v4's.
Results live only in the private data directory (`~/memory-utility-data/stage0/`, 0700/0600) and its
verified second copy; this repository holds code and synthetic fixtures only.

| item | check | tool | needs the owner |
|---|---|---|---|
| 1 | strata classifier (§2.2) vs the owner, 20 sessions, ≥ 19 agree | `stage0_pilot.py strata` | yes, in his own terminal |
| 2 | `CLAUDE_CODE_SESSION_ID` the shim receives = transcript `sessionId`: reconnected, resumed, worker | `stage0_checks.py session-id` | yes, to create the reconnected and resumed cases |
| 3 | expected digest re-derived from pre-loss records = frozen; equal in ≥ 1 window session | `stage0_checks.py digest` | no |
| 4 | trace preflight: variable unset in the launch environment, no reader in the served build, no trace file | `trace_preflight.py` | no |
| 5 | `cleanupPeriodDays` absent or ≥ 30 | `stage0_checks.py retention` | no |
| 6 | index decision (§4, Amendment 2: first edit, write or agent launch) vs the owner, 20 sessions, ≥ 19 agree; after a failure, 20 new sessions per round | `stage0_pilot.py index`, then `index-recheck --round N` (round 2 since Amendment 2) | yes, in his own terminal |
| 7 | production host, read-only: brief freshness, per-run system-prompt record, archive copying, `brief_log` and `search_telemetry` oldest rows and pruning, gateway schedule | `stage0_checks.py vps` | no |

`stage0_checks.py status --require-pass` exits 1 unless the latest result of all seven items is pass.
`f0_extract.py extract` (F4-v4, the operating version) runs the same check itself before opening any source,
and also refuses without a trace-preflight pass receipt from the same UTC day (PROTOCOL §3, §8). Item 6
counts only a re-check of round 2 or later (Amendment 2) with 20 labels, ≥ 19 agreements and the three
hashes of the release registered last in PROTOCOL §9.2: earlier draws are history, and the status is
`pending` until then (**round 2 is pending**), `stale` for a pass that lacks any of these.
`stage0_checks.py backup` writes the second copy (§8).

## Owner's checks (items 1 and 6)

- **Where:** only an interactive terminal; the viewer refuses when stdin or stdout is not a TTY or when
  `CLAUDECODE`, `CLAUDE_CODE_SESSION_ID` or `CI` is set. It strips control sequences, clears the screen and
  the scrollback before each screen and at exit, and never writes rendered text. Labels are locked screen by
  screen.
- **Viewer and exporter are separate processes.** `stage0_pilot_export.py` receives only session ids
  (UUIDs, for `pilot-ids.txt`) and enum labels (for the counts file); anything else is refused before a byte
  is written, and the refusal names a schema field, never a value.
- **Pool:** sessions started in the comparator period, horizon closed, still on disk, classified by the
  registered extractor (`f0_extract.Session.record`: F4-v2 for item 1 and the first item 6, F4-v3 for
  the re-check round 1, F4-v4 since Amendment 2).
  The window (the primary readings and the census) is never used; the pre-comparator days (being pruned)
  only by the item-6 re-check, which takes them first because they feed no reading (below).
- **Draw:** ranked by HMAC-SHA256(pilot seed, session id); the seed is 32 random bytes in the data directory
  (0600, never overwritten; its sha256 is in the pull request that added these tools). Item 1: the 10
  lowest-ranked owner sessions and the 10 lowest-ranked of the rest, shown in a second HMAC order. Item 6:
  the 20 lowest-ranked owner sessions (item 1's 10 and the next 10): every reading that uses the index
  decision is on the owner stratum, and the overlap keeps the pilot at 20 owner sessions instead of 30.
- **Shown:** item 1, start time, working directory and the first two user messages, never the classifier's
  fields; item 6, the session's own tool calls within the 24 h horizon, numbered, nox-mem calls omitted (they
  never count, §4), with the full command on request. Agreement in item 6 is on the selected call: its
  position in the total order (§4: timestamp, file, line) and, within one message, its block's position,
  so a Read and an Edit of one message are two positions; the owner checks his choice in the rendered list.
  Timeliness keeps §4's per-message order; only this comparison uses the block position.
- **Pilot:** every drawn id goes to `pilot-ids.txt` before the first screen; those sessions are excluded
  from every main reading and counted (§3).
- **Re-check after a failed item 6** (PROTOCOL §12, F4-v3): the failed check's 20 sessions were used to
  diagnose the predicate, so they stay pilot and are never labelled again (`index` refuses once item 6 has
  a counts file). `index-recheck --round N` draws 20 owner sessions outside `pilot-ids.txt` and outside every
  earlier round's list (`stage0/recheck-MM-ids.txt`, M < N; a missing earlier list refuses), ranked by
  HMAC-SHA256(pilot seed, `recheck-N|<id>`): first those started before the comparator (they feed no
  reading; only those changed within 28 days, so none is pruned mid-check), then the comparator. The
  round's ids are kept in `stage0/recheck-NN-ids.txt`: a run aborted mid-way shows the same 20 again. Its
  `--dry-run` prints the pool, how many come from each side and how many comparator owner sessions remain
  for the reading; the counts file records the same.
- **Registered classifier:** the index checks refuse unless `f0_extract.py`, `f0_rules.json` and
  `f0_record.schema.json` match the latest release registered in PROTOCOL §9.2, and the counts file
  carries that release and the three hashes; `stage0_checks.py status` reports an item-6 pass as `stale`
  when any of the three has changed since.
- **Categories of the picks (item 6):** each label also records the category of the owner's pick and of
  the classifier's pick (a built-in tool name, a Bash verb from the closed lists in
  `stage0_pilot_export.py`, and `mcp:other` for every MCP tool since F4-v4, so no server's tool name is
  kept; never an argument, a path or text), the kind the registered release gives the owner's pick and the
  rule that fired (since F4-v4: `edit`, `agent` or `not_counted`, rule `tool` or `none`). Counts privacy:
  the counts file keeps no pick margin or joint `pairs` cell below 3 (`"<3"`, or left out of `pairs` with
  their total in `pairs_suppressed_sessions`); the relations, kinds and agreement stay exact. The counts file has their margins and their joint counts
  with the relation, so a failure can be read from counts alone.
- **Pages:** a session with more than 18 actions shows the page count and "n = próxima página" at the top
  and at the bottom of every page.
- **Action type:** each row shows the tool's type before its name (`lê arquivo`, `edita arquivo`,
  `lança agente`, …; `comando` for Bash and `ferramenta MCP` for MCP tools, with no hint of mutating,
  which is the owner's call), under "Olhe o TIPO da ação, não o arquivo". MCP tools show as
  `<server>/<tool>`, so a long server prefix never cuts the tool's name.
- **Question (Amendment 2):** «Qual é a PRIMEIRA ação do tipo "edita arquivo", "escreve arquivo" ou
  "lança agente"?», answered with the action's number, `0` (none in the 24 h) or `?`. The three types are
  exactly those of the primary predicate's tools (Edit, MultiEdit, NotebookEdit; Write; Agent, Task), which a
  test pins.

## Tests

`tests/test_stage0_tools.py` (fixtures only): the viewer end to end in a pseudo-terminal with the sentinel
in prompts, commands, paths and working directories (every written file and the exporter output scanned;
a deliberate leak was confirmed to fail it), refusals, control-sequence stripping, the draw, the exporter's
closed format, the trace preflight per check and for an unreadable state, the receipts' closed format and
the absence of any host name.
