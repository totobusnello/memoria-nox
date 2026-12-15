# F0-b need census tools (PROTOCOL v2.3 §5, §8; Amendments 1 and 2 in §12)

Implementation of the census of the frozen protocol. Nothing here changes the protocol's design, the registered
extractor (F4-v4 since Amendment 2), its schema or its rules (their sha256s are pinned by `RegistrationLockTest`).
The census seed was made by Amendment 1 (§12) before any draw; its sha256 is registered in §5 and the viewer
refuses any other seed. Data lives only in the private data directory and its verified second copy; this
repository holds code and synthetic fixtures only.

| file | role |
|---|---|
| `census.py batch` | the viewer: one weekly batch, in the owner's own terminal only |
| `census_export.py` | the exporter, a separate process: ids, enum labels and computed flags in; counts out |
| `tests/test_census.py` | sentinel, refusal, sampling, screen, read-only, exporter, suppression and pseudo-terminal tests |

    python3 -I census.py batch --data-dir ~/memory-utility-data --copy-to ~/Backups/memory-utility-data-copy \
      --arm-log ~/memory-utility-data/shim-arm

## Viewer

- **Where:** refuses when stdin or stdout is not a terminal, or when `CLAUDECODE`, `CLAUDE_CODE_SESSION_ID` or
  `CI` is set; strips control sequences; clears the screen and the scrollback before each screen and at exit;
  never writes rendered text. It also refuses unless the seed matches §5, `cleanupPeriodDays` is absent or
  ≥ 30, and the latest result of all seven stage-0 items is pass (§3: stage 0 is fail-closed; item 6 only
  through a re-check of round 2 or later, Amendment 2).
- **Sample:** window sessions of the prospective owner stratum (§2.2, the registered classifier), horizon
  closed (a session whose 24 h are still open waits for the next batch), pilot ids out (counted). A session
  enters when the first 4 bytes of HMAC-SHA256(seed, session id), big-endian, are below 3,650,722,201.
  Sessions are shown in HMAC order (`"order|" + id`), never by date.
- **Screens, each label locked before the next:** (1) the owner's messages up to the index decision (§4,
  Amendment 2: the first own edit, write or agent launch; never a command or an MCP tool, and never the broad
  decision), and the decision's kind only (edit or agent), never its content → N1; (2) what came
  before the decision: the owner's messages, the agent's text, its non-nox-mem tool calls with their results;
  every nox-mem call and result, and every agent text after the block, collapse into one neutral block of fixed
  text; a session with no nox-mem call before the decision gets the same block at slot
  HMAC-SHA256(seed, `"decoy|" + id`) mod (items + 1); no timestamps are shown, so a time gap cannot reveal a
  search → N3, N2b, X. Declared limit (PROTOCOL §5): the block masks the nox-mem records themselves, not
  content another tool reproduces; a nox-mem result copied into a later call's argument (a Bash command
  between the search and the decision, say) stays visible on screen 2 and can reveal the search before N3,
  N2b and X; (3) reveal: the decision, each nox-mem call with its position against the decision,
  the timely levels, the exposure class at the decision and over the horizon (not the §6 arm), and what
  nox-mem returned → Q.
- **N2 (existence):** asked only when N1 is yes or unsure and a dated copy taken before the session's start
  exists in `--n2-copies` (files named as the `daily-main` snapshots, `daily-main-main-<UTC 14 digits>-…db`,
  the instant read from the name); the copy is opened by URI `mode=ro&immutable=1` with `query_only`, after
  checking the file exists; the owner's search terms stay in memory. Otherwise N2 = `not_verifiable` with no
  screen. The tool fetches nothing: bringing a copy of the production database to the Mac is a data flow that
  §8's table does not list, so without the owner's decision on it every N2 is `not_verifiable`, which §5
  already expects ("mostly").
- **No index decision:** no screens; committed as N1 = `not_applicable_no_index` (§5).
- **Arm (§6):** read from `--arm-log`, the shim's own log directory (`DATA_DIR/shim-arm`, 0700): one 0600 file per
  event, `<UTC time>-<pid>-<seq>.json`, holding one JSON line with exactly `t, session, arm, event, limit`
  (`nox-mem-mcp-shim.mjs`, class `ArmLog`). Fail-closed before anything is written: a missing or open directory,
  a foreign file name, a file that is not 0600, larger than 512 bytes, not exactly one ASCII JSON line, with other
  keys, an enum or pattern outside the shim's, a limit its event never writes, or a `t` that differs from its file
  name refuses the batch; in-flight `.<name>.tmp` files are skipped. Per session: L5 or L10 from its own events
  (both: `contaminated`); else `pre_live` when the shim logged it or the session started at or before the go-live
  instant (`live_at` of `limit-arm-deploy.json`, the shim's own rule; an older session logs `pre_live` only if it
  reconnects); else `refused_trace`; else `no_log` (e.g. a session id changed by `/clear`, §12 departure 2).
  Once the arm is deployed (`limit-arm-deploy.json` in the data directory) a batch without `--arm-log` refuses;
  `not_live` remains only for a data directory without the arm. The arm is stored as a flag and never shown.

## Exporter and storage

`DIR/census/census-state.json` (0600 under 0700), rewritten whole and atomically at each step. It holds the
queue (sampled id → pending, revealed, done; no label is ever stored by id) and, per ISO week of the run,
the counts per combination of labels and flags (`n1`, `n3`, `n2b`, `x`, `q`, `n2`, index kind, the three
timely levels, any search, exposure at the decision and over the horizon, arm), the coverage (queued,
labelled, `not_applicable_no_index`, lost, abandoned after reveal, unlabelled at close) and the last run's
on-disk snapshot (eligible, in sample, pilot excluded, horizon still open, in sample with a nox-mem
connection and no transcript). Every line is checked against a closed format and impossible combinations
are refused; a refusal names a field, never a value.

- **Stops:** a session stopped before its reveal stays pending and comes back; one stopped after its reveal
  is counted `abandoned_after_reveal` at the next batch and never shown again (no label after a reveal). A
  queued session whose transcript is gone is counted lost.
- **Close:** `census_export.py close --data-dir DIR` after the last batch deletes the queue (§5) and counts
  any session still pending; then `backup --copy-to DIR2` replaces the second copy with the closed state.
- **Report:** `census_export.py report --data-dir DIR` refuses before close, so no aggregate exists while
  labelling. It prints N1 × timely delivered × exposure at the decision (all batches and each batch), N3 ×
  N2b within N1 = yes, and N1 × N2, × X, × Q, plus coverage (counts that carry no label; sampled and labelled
  are hidden whenever the grand total is). In the tables every number below 3, margins included, prints
  `<3`. Complementary suppression then runs until no small number can be recovered: by subtraction (the
  number's linear functional is not in the span of the printed ones, checked with exact rational
  arithmetic, batches included as a dimension, so an all-batches cell minus the other batches cannot
  recover a batch cell) or by non-negativity (a printed margin minus its printed cells never leaves 0 over
  hidden cells). Tables share the N1 totals and the grand total: one printed or derivable in any table
  counts as printed in all, one dropped is dropped in all. Declared limit: across tables, only those shared
  N1 functionals are tracked (each table's other dimensions are disjoint), and interval disclosure beyond
  the zero case is not audited.

## Tests

`tests/test_census.py` (fixtures only): the viewer end to end in a pseudo-terminal from a copy of the package
whose rules move the window into the past and whose PROTOCOL.md registers the test seed, with the sentinel
in prompts, queries, nox-mem results, tool errors, commands, paths, working directories and database chunks;
every written file, the second copy and the exporter output scanned; screens 1 and 2 checked for any
nox-mem text and for exactly one block; stops before and after the reveal; the N2 copy unchanged and without
`-wal`/`-shm`; refusals (terminal, Claude Code, CI, stage 0, a seed other than the registered one); the
exporter's closed format; the suppression audited on random tables. Mutations confirmed to fail them: the
viewer writing screen text to the data directory, screen 2 showing nox-mem calls, the decoy slot ignored.
