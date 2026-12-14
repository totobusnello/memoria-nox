# F0 calendar runner: the scheduled extractions of §3, run by launchd on the owner's Mac

Companion of [`PROTOCOL.md`](PROTOCOL.md) v2.3 §3 ("Calendar", "Extension, decided once", "T2 lost again"),
§8 (trace preflight, weekly delta check, storage) and §9.2 (F4-v4). Code: [`f0_calendar.py`](f0_calendar.py);
tests: [`tests/test_f0_calendar.py`](tests/test_f0_calendar.py). It changes no design, threshold, extractor,
schema or rule: it runs the registered chain on the registered dates and reports.

## Calendar (closed table in the code; a test pins it to §3's text)

| UTC date | period | due from | note |
|---|---|---|---|
| 2026-12-20 (Sun) | comparator | 15:00 UTC | the whole comparator again (F4-v4), which completes its horizons |
| 2026-12-20 | transition | 15:00 UTC | counted, never pooled |
| 2026-12-20 | window | 15:00 UTC | first window run |
| 2026-12-27 (Sun) | window | 15:00 UTC | weekly |
| 2027-01-03 (Sun) | window | 15:00 UTC | weekly; the window ends 14:34 UTC |
| 2027-01-04 (Mon) | window | 15:00 UTC | closing run (§3: at or after 14:34); then the extension decision, once |
| 2027-01-10 (Sun) | extension | 15:00 UTC | only if the decision is `extend` |
| 2027-01-17 (Sun) | extension | 15:00 UTC | only if `extend`; the extension ends 14:34 UTC |
| 2027-01-18 (Mon) | extension | 15:00 UTC | closing run, only if `extend` |

The 2026-12-13 (F4-v1) and 2026-12-14 (F4-v4, the main session, 880 records) comparator runs are done and
are not in the table.

## How it runs

- **launchd job** `com.toto.memory-utility.f0-calendar`: `/usr/bin/python3 -I -B` runs the runner hourly at
  minute 5 (`StartCalendarInterval`; launchd runs a slot missed in sleep at wake) and at load; `PATH` is
  `/usr/bin:/bin:/usr/sbin:/sbin`; umask 077; the host comes from `NOX_PREFLIGHT_HOST` in the plist, which
  lives in `~/Library/LaunchAgents`, outside every repository.
- **Frozen package.** `install` copies this directory to `<data>/calendar/pkg/` and writes the sha256 of every
  file (`pkg-manifest.json`) after `RegistrationLockTest` passes in the copy. Each tick re-hashes the copy and
  runs nothing if any file differs, so a checkout of another branch in the main clone cannot change what runs. A
  later registered extractor needs a new `install`.
- **Pinned interpreter.** The chain runs under `/opt/homebrew/opt/python@3.14/bin/python3.14`, the interpreter
  of the 2026-12-14 comparator re-extraction, and each tick checks that it is 3.14. Python 3.9's
  `datetime.fromisoformat` refuses fractional seconds of other than 3 or 6 digits (3.11+ accepts them), so
  `f0_extract.parse_ts` could give `None` under `/usr/bin/python3` where 3.14 gives a time, and the same
  transcript a different record. Another version fails the run with a receipt and a notification; nothing falls
  back. The runner itself needs only 3.9, so it can still report a missing interpreter.
- **Each due period, in the order comparator, transition, window, extension:** `RegistrationLockTest`,
  `stage0_checks.py status --require-pass`, `trace_preflight.py` (read-only on the host, the same-day receipt §8
  requires), `f0_extract.py extract --period P --copy-to …` (whose own gate re-checks both), and
  `stage0_checks.py backup`. The extractor's three output lines are checked against their exact form, and the
  manifest written by this run (release F4-v4, same count and sha256) is located; anything else fails closed.
- **Exactly once.** `runs/extracted-<date>-<period>.json` after the extraction, `runs/done-…` after the backup; a
  retry after a failed backup does not extract again. One extraction serves every due entry of its period.
- **Missed days.** An entry is due from 15:00 UTC of its date until it is done. A tick on a later day runs it and
  marks it `late` in the receipt and in a notification: a missed day is reported, never skipped. A failing step
  is retried every hour.
- **Failures.** Every failed attempt writes a receipt (stage, exit code) and posts a macOS notification of fixed
  text with the date, the period and the stage, at most once per kind, entry and stage per UTC day. A failed
  health check (interpreter, package, host) with nothing due notifies once a day. The child processes' output is
  never stored or printed; receipts carry integers, booleans, enums, UTC times and this study's file names.
- **Close.** When every entry is done or not applicable, the runner writes `runs/closed.json`, unloads its job and
  removes its plist.

## After a window or extension run (declared readings of §3 and §8)

- **§8 weekly delta check:** sessions of the period started in `[max(period start, run − 7 d), run)`, and how many
  have `instruction_deltas` > 0; none flags a possible client change (notification). Both counts are in the
  receipt.
- **§3 "T2 lost again":** whether any eligible session (owner or worker) in the run's records has horizon exposure
  `absent` or `time_varying`; if so the owner is told that day (notification). Only the boolean is kept, in the
  receipt; it is raised at every run where it holds.
- **§3 extension decision, once, after the 2027-01-04 run:** from every F4-v4 window run (the latest must start at
  or after 2027-01-04 14:34 UTC), per session the latest record with a complete horizon, pilot ids out:
  `owner_verified` (owner stratum, horizon exposure verified) and `pop_2026_11_08_verified` (2026-11-08
  population, all strata, horizon exposure verified, **in arm L5 or started before the arm went live only**, as §4
  reads the 2026-11-08 rule). The minimum is met when both reach §3's thresholds (40 and 20); otherwise `extend`.
  The arm is the census's: `census.py` of the frozen package reads `~/memory-utility-data/shim-arm` and
  `limit-arm-deploy.json` (`read_arm_log`, `read_live_at`) and classifies each session with `arm_of` and the
  record's `start_utc`; L10, contaminated, `refused_trace` and `no_log` do not count and are listed apart
  (`pop_2026_11_08_verified_by_arm`); a missing or malformed log or receipt fails the decision, notified, retried
  next hour. *2026-12-14, conformity correction (PROTOCOL §12, the owner's decision of 10:55 BRT): until then the
  runner counted every arm; the change can only lower the count, toward the extension.* Counts and decision go to
  `runs/extension-decision.json` (never rewritten); the notification says only yes or no. After `no_extension` the three extension entries are marked not applicable and the calendar closes.

## Not covered here

The census batches (§5) are the owner's, in his own terminal (`census.py batch … --arm-log
~/memory-utility-data/shim-arm`, [`CENSUS.md`](CENSUS.md)); the reading (2027-01-11, or 2027-01-25 with the
extension), including "horizon incomplete" and lost sessions, is the main session's; a second closing run if a
closing run starts before 14:34 UTC cannot arise here (due from 15:00).

## Files (under `~/memory-utility-data/`, directories 0700, files 0600; `runs/` mirrored to the copy, sha256 recomputed there)

| file | content |
|---|---|
| `runs/receipt-<UTC>.json` | one per tick that ran, failed or marked something: health, interpreter version, per entry: result, stage, exit code, late, records written, records file, the §8 and §3 checks |
| `runs/extracted-<date>-<period>.json`, `runs/done-…`, `runs/not-applicable-…` | the exactly-once markers |
| `runs/extension-decision.json` | schema v2: the two counts (the 2026-11-08 one on L5 or pre-arm, and by arm), the rule, the number of window runs read and the decision |
| `runs/last-tick.json` | the last tick's time, health and interpreter (not mirrored) |
| `calendar/pkg/`, `calendar/pkg-manifest.json`, `calendar/install.json` | the frozen package, its hashes, the install (time, source commit, interpreter) |
| `calendar/launchd/stdout.log`, `stderr.log` | the runner's own lines (counts, results), never a child's output |

## Operate

```sh
cd ~/Claude/Projetos/memoria-nox/eval/memory-utility   # a clean checkout of main
# install (once, and again after a newly registered extractor)
python3 -I f0_calendar.py install --data-dir ~/memory-utility-data \
  --copy-to ~/Backups/memory-utility-data-copy --host "$NOX_PREFLIGHT_HOST"
# what would run at an instant (nothing is run, written or notified)
/usr/bin/python3 -I -B f0_calendar.py dry-run --now 2026-12-20T15:05:00Z --assume on-time
# state of every entry, last receipt, last tick, decision
/usr/bin/python3 -I -B f0_calendar.py status
# stop (data kept)
/usr/bin/python3 -I -B f0_calendar.py uninstall
launchctl list | grep f0-calendar
```
