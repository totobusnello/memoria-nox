# Protocol v3 full run: runbook

Research host only, everything under `/root/v3`. Nothing here touches production.

## Before the first launch (§8)

1. Run, scoring and analysis code merged into `main`.
2. `PROTOCOL.md` deposited. For the first version, `paper/publication/zenodo-protocol-v3/deposit-draft.py` writes
   `DEPOSIT.json` into its own directory and uploads it with the draft; copy that file, do not regenerate it. By hand, or
   for a later version, from the clean checkout of `main` (the date is that of the deposit):

```sh
cd eval/memory-compare-v3 && python3 -B -c 'import json, run_full as r; print(json.dumps({"doi": "DOI", "date": "YYYY-MM-DD",
  "protocol_sha256": r.sha_file(r.HERE / "PROTOCOL.md"), "code_sha256": r.hashes(r.FROZEN)}, indent=1))' > DEPOSIT.json
```

   The driver refuses to start without it, without a doi of the form `10.xxxx/...` and a date, or if any sha256 differs
   from the files next to the code.

   **A change after that** is a new external version (§8.5): deposit it, then write a new `DEPOSIT.json` with the same
   command plus `"supersedes": "<previous DOI>"` and `"label": "before results"` or `"after results"`. No flag skips it.
3. **After Publish, before any retained history is processed** (`gate_gold.py` reads structure only and may run;
   `run_full.py`, which calls `countTokens`, may not). The reserved DOI and the date in `DEPOSIT.json` prove nothing by
   themselves. The owner publishes, then, in a new empty directory and without a token:

```sh
REC=<record number, the end of the DOI>
curl -sSIL "https://doi.org/10.5281/zenodo.$REC" | grep -i '^location\|^HTTP'        # must reach the public record
curl -sS "https://zenodo.org/api/records/$REC" -o record.json
python3 -I - "$REC" <<'PY'
import datetime, hashlib, json, sys, urllib.request
rec = json.load(open("record.json"))
dep = None
for f in rec["files"]:
    raw = urllib.request.urlopen(f"https://zenodo.org/api/records/{sys.argv[1]}/files/{f['key']}/content").read()
    print(hashlib.sha256(raw).hexdigest(), f["key"])
    if f["key"] == "DEPOSIT.json":
        dep = json.loads(raw)
print("DOI", rec.get("doi"), "| publication_date", rec["metadata"].get("publication_date"), "| created", rec.get("created"))
print("DOI in DEPOSIT.json", dep["doi"])
print("public at (UTC)", datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="seconds"))
PY
```

   Compare each sha256 with `FILES.md` and `DEPOSIT.json`, and save the output (it carries the UTC record) with the
   run's evidence. If publication happens on a day other than 2026-12-30, correct `publication_date` in the draft and
   `date` in `DEPOSIT.json` **before** Publish (rerun the draft script, which rewrites both from the metadata file).
4. Credit and quota of both provider accounts checked by the owner (not checked by any script), and the terms that apply
   to sending the dataset text to the Gemini and OpenAI APIs (PROTOCOL.md §2) read by the owner.
5. From a clean checkout of `main`, on the Mac:

```sh
R="$RESEARCH_HOST"   # user@host of the research host; never written in this repository
rsync -a --delete --exclude __pycache__ eval/memory-compare-v3/ $R:/root/v3/run-code/
scp paper/publication/zenodo-protocol-v3/DEPOSIT.json $R:/root/v3/DEPOSIT.json
ssh $R 'cd /root/v3 && venv/bin/python run-code/gate_gold.py --data data && df -h /root | tail -1'
```

The host already holds `data/` (pinned MemBench file), `pkg/` (nox-mem 3.11.6, lockfile of the pilot) and `venv/`
(`requirements-v3.txt`). Before the first ingestion the driver also reads back the configuration of both Mem0 arms
(`runs/full/configcheck/`) and stops if it differs from the pilot. Stores take about 5 MB per unit of N, M0 and MN (some 10 GB in all; B is negligible). The driver stops if packages, Node, Python or the lockfile differ from the pilot.

## Launch and resume (same command)

`runs/full` is the only confirmatory work directory (PROTOCOL.md §9): do not start a second one over the retained
histories. If one is ever needed, keep the first and list both with the results.

Keys go through ssh stdin into the process environment: never in a file, in argv or in a log. Use keys that work (the
two in the host's env file were rejected during the pilot).

```sh
read -rs GEMINI; read -rs OPENAI
printf '%s\n%s\n' "$GEMINI" "$OPENAI" | ssh "$RESEARCH_HOST" 'read -r G; read -r O
  export GEMINI_API_KEY="$G" OPENAI_API_KEY="$O"; cd /root/v3 && { setsid nohup venv/bin/python run-code/run_full.py \
  --data data --pkg pkg/node_modules/nox-mem --work runs/full --deposit DEPOSIT.json \
  --cap 130 --prior-usd 1.63 \
  >> runs/full.console.log 2>&1 < /dev/null & }'
unset GEMINI OPENAI
```

After a crash or a reboot run it again, unchanged. Finished units are skipped; inside a unit, journaled turns are not
paid again. The turn in flight is redone, and its unanswered request is charged at a bound (up to about US$ 0.60 for an
LLM request). **Each resume in the middle of a step uses one of its three attempts**; a step started three times without
success is not run again and the unit scores 0. So do not stop and restart it without need. Nothing restarts by itself,
because the keys are not on the host.

An attempt that ends with rc 0 but an output that cannot be decoded counts as failed (`unusable output` in the log).

`--cap` (at most 130) and `--prior-usd` are fixed at the first start: pass the same values on every resume, or neither.
The pilot spend counts against the cap (owner, 2026-12-30; PROTOCOL.md §7): `--cap 130 --prior-usd 1.63`, as above.

## Follow

```sh
ssh "$RESEARCH_HOST" 'tail -3 /root/v3/runs/full.console.log
  flock -n /root/v3/runs/full/driver.lock true && echo "NOT RUNNING" || echo "running"'
```

One line per finished unit (`units=done/2147 spent_usd=`). The pilot projects about 37 h; a large MN history takes
several minutes, so 30 minutes without a new line is worth a look.

The last line says how the job ended. **No `JOB_FIM` and lock free = the job died** (kill, reboot).

| `JOB_FIM rc` | Meaning | Action |
|---|---|---|
| 0 | complete | score and analyse |
| 1 | unexpected error (type and place in the line) | read it; a driver fix needs a new external version (see above) |
| 2 | refused to start (deposit, pins, pilot projection above the cap), or effective configuration differs from the pilot | the line says why |
| 3 | spend cap reached | final: the cap cannot be changed on resume; owner decides what to report |
| 4 | provider check failed, or 3 units failed in a row | check keys, quota, credit; units already recorded stay scored 0 |
| 5 | interrupted (signal) | relaunch |

`REFUSED ... holds the lock` (no `JOB_FIM`): a driver, or an adapter it left behind, is still running. Look with
`ps -eo pid,etimes,cmd | grep -E '[r]un_full|[_]arm\.'` before killing anything.

Adapter changes are refused on resume (§9: adapters do not change after the first scored call). Per unit logs are in
`runs/full/h<id>/<arm>/*.log`; they may quote dataset text and are never published.

## Stop

`kill -TERM <pid of the last JOB_INICIO line>`: the adapter is stopped, `JOB_FIM rc=5` is written, and the run can be
resumed.

## After the run

```sh
ssh "$RESEARCH_HOST" 'cd /root/v3 && venv/bin/python run-code/score.py --work runs/full --out runs/full-deposit \
  && venv/bin/python run-code/analyse.py --scores runs/full-deposit/per_question.jsonl --out runs/full-analysis \
  && cd runs/full-deposit && sha256sum -c --quiet SHA256SUMS'
```

- `full-deposit/` is what §9 deposits (with `full-analysis/`): ids, turn indices, scores, flags, configuration, calls,
  costs, run history, hash manifests and, in `code/`, the sources. No dataset text.
- `analyse.py` refuses a run whose last job did not end with rc 0 (`run` in `full-deposit/config.json`): an aborted run
  is scored and kept, never tested.
- `score.py` refuses a manifest or code other than the run's; a corrected scorer or analyser needs a new external version
  and `--amended-deposit NEW_DEPOSIT.json`, with the fields above. `analyse.py` refuses scores that differ from `SHA256SUMS`.
- `runs/full/` (stores and dataset text) is not published. Keep two copies (research host and Mac) and check the copy
  against `full-deposit/stores.sha256` before deleting anything.

## Offline tests

`python3 -m pytest -q test_full_run.py test_hardening.py test_score.py test_bm25.py test_arms.py test_build_manifest.py` (needs pytest
and rank-bm25 0.2.2).

## Offline smoke

`unshare -n venv/bin/python run-code/smoke_full.py --root runs/NEW_DIR --pkg pkg/node_modules/nox-mem`: real adapters,
synthetic histories, providers answered locally, no network, `kill -9` in the middle and resume. About 3 minutes.
