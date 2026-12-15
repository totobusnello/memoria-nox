# V-shadow observer: how it runs, what it records, where it departs from §7

Companion of [`PROTOCOL.md`](PROTOCOL.md) §7 (owner decision **F6**: read-only observer of the brief, 14 days, no
change to delivery). Code: [`vshadow_observer.py`](vshadow_observer.py); tests:
[`tests/test_vshadow_observer.py`](tests/test_vshadow_observer.py).

## How it runs

- **From the owner's Mac, not on the production host.** A launchd job (`com.toto.memory-utility.vshadow`, every
  15 minutes, `/usr/bin/python3 -I -B`, `PATH=/usr/bin:/bin:/usr/sbin:/sbin`, umask 077) runs a frozen copy of the observer
  kept beside the data (`vshadow/bin/`, sha256 printed at install). Each tick sends a short read-only Python program
  on the ssh stdin (`nice -n 19 python3 -I -B -`: no bytecode written on the host, even as root). Nothing is installed, written, restarted or checked out on the host:
  the program opens files with `O_RDONLY` only, opens no SQLite database, calls no nox-mem API, MCP or CLI (no access
  count, salience or telemetry moves) and prints integers, booleans, enums and sha256 digests. Brief text, prompts
  and transcripts are read in memory on the host and never cross the link. The ssh time limit is Python's
  `subprocess` timeout plus ssh's own options; no Homebrew `timeout`.
- **Brief observation, every tick:** per agent (`main`, `nox`, `atlas`, `boris`, `cipher`, `forge`, `lex`):
  presence of `brief/MEMORY.md`, bytes, characters, items (`[type|pain p|Nd] … (chk id)` lines), mtime and two
  digests: whole file, and content without the generation time and the item ages. On the Mac each digest becomes
  an HMAC under a local 32-byte key (`vshadow-key.bin`, 0600); change indicators against the previous observation.
- **Runs, once per UTC day from 00:30 of the next day:** every API request of every VPS agent in the three
  transcript roots, deduplicated on the host by run key (agent, session id, request id), which never leaves it.
  Per run: agent, run class, usage tokens (input, cache creation, cache read, output), records and copies; joined on
  the Mac with the observations for presence, brief size at the run's start and the two change indicators against
  the agent's previous run. The day before is read too, only to give the first run its previous version.
- **Window:** 14 days from the first tick (`vshadow/schedule.json`, never overwritten). After the last day is
  collected it writes `vshadow/closed.json`, never reaches the host again, and unloads its own launchd job.

## Files (all under `~/memory-utility-data/vshadow/`, directories 0700, files 0600)

| file | content |
|---|---|
| `brief/<day>.jsonl` | one observation per agent per tick: `t, agent, present, bytes, chars, items, tokens_approx, mtime, hw, hc, changed_whole, changed_content` |
| `runs/<day>.jsonl` | one record per run: `day, agent, run_class, presence, brief_chars, brief_bytes, brief_items, brief_tokens_approx, changed_whole, changed_content, input_tokens, cache_creation_tokens, cache_read_tokens, output_tokens, records, copies`; no run key, no time, no text |
| `runs/<day>.summary.json` | counts: requests, duplicate keys, multi-record runs, files read, unparsable lines, hook and append checks, observations, per class, presence and agent; `expected_runs: null` |
| `receipts/<day>.jsonl` | one line per stage per tick: `t, kind, result, stage, day, count` |

Every record is validated against its closed schema before the write (every string an enum or a pattern); files are
written whole under a temporary 0600 name, fsynced and renamed; each completed day is copied to
`~/Backups/memory-utility-data-copy/vshadow/` and verified by sha256 recomputed there.

## Where it departs from the frozen §7 and §8 (declared, not hidden)

1. **Records live on the Mac, not on the host.** §8 says V-shadow records stay on the host and only aggregates leave
   it. Here the per-run records are on the Mac, but stripped of what §7 marks "host only": no run key, no digest in
   clear (HMACs under a key that never leaves the Mac), no list of items, no time. The host keeps nothing new.
2. **No run can be verified present or absent.** The transcripts do not record the system prompt (2026-12-13: no
   transcript changed in the previous 24 h holds the comment line every brief file starts with), and no per-run
   prompt file persists. Presence is **inferred** (the
   `bootstrap-extra-files` hook lists `brief/MEMORY.md`, the claude-cli backend has `systemPromptWhen: "always"` with
   `--append-system-prompt-file`, both re-read each day, and an observation within 20 minutes of the run start shows
   the file non-empty with a version written at or before the start) or **unknown**. The schema keeps the two
   verified classes; this observer never emits them.
3. **Live sessions.** The claude-cli backend can keep a live session process; such a process appended the brief
   version of its own start. The brief size and change indicators of a run are those of the file version in force
   at the run's start, which a live process may not have received.
4. **Run classes** add two to §7's three: `heartbeat` (system-source wrapper that names HEARTBEAT), `scheduled`
   (`[cron:` prefix), `human` (the channel envelope `[Ddd YYYY-MM-DD HH:MM …]`), `other` (any other prompt) and
   `unclassified` (no prompt before the request in its file). Every run sits in exactly one.
5. **Not covered here:** the expected-run denominator from the gateway's schedule and heartbeat configuration
   (`expected_runs` is `null`), the inventory of delivered items, and the notional cost in US$, which the reading
   computes from `brief_tokens_approx` (characters ÷ 4, F7 = no) and the list price on the reading date.

## Operate

```sh
# install (once): freeze the script, write the plist outside every repository, load it
python3 -I eval/memory-utility/vshadow_observer.py install --data-dir ~/memory-utility-data \
  --copy-dir ~/Backups/memory-utility-data-copy --host "$NOX_VSHADOW_HOST"
# stop before the window ends (the data stays)
python3 -I eval/memory-utility/vshadow_observer.py uninstall
# check
launchctl print gui/$(id -u)/com.toto.memory-utility.vshadow | grep -E 'state|last exit'
```
