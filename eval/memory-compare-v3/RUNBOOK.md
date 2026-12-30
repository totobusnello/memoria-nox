# Protocol v3 full run: runbook

Research host only, everything under `/root/v3`. Nothing here touches production.

## Before the first launch (§8)

1. Run, scoring and analysis code merged into `main`.
2. `PROTOCOL.md` deposited. Write `DEPOSIT.json`: `{"doi": "...", "date": "...", "protocol_sha256": "..."}`. The driver
   refuses to start without it, or if the sha256 is not that of the `PROTOCOL.md` next to the code.
3. Credit and quota of both provider accounts checked by the owner (not checked by any script).
4. From a clean checkout of `main`, on the Mac:

```sh
R="$RESEARCH_HOST"   # user@host of the research host; never written in this repository
rsync -a --delete --exclude __pycache__ eval/memory-compare-v3/ $R:/root/v3/run-code/
scp DEPOSIT.json $R:/root/v3/DEPOSIT.json
ssh $R 'cd /root/v3 && venv/bin/python run-code/gate_gold.py --data data && df -h /root | tail -1'
```

The host already holds `data/` (pinned MemBench file), `pkg/` (nox-mem 3.11.6, lockfile of the pilot) and `venv/`
(`requirements-v3.txt`). Stores take about 5 MB per unit of N, M0 and MN (some 10 GB in all; B is negligible). The driver stops if packages, Node, Python or the lockfile differ from the pilot.

## Launch and resume (same command)

Keys go through ssh stdin into the process environment: never in a file, in argv or in a log. Use keys that work (the
two in the host's env file were rejected during the pilot).

```sh
read -rs GEMINI; read -rs OPENAI
printf '%s\n%s\n' "$GEMINI" "$OPENAI" | ssh "$RESEARCH_HOST" 'read -r G; read -r O
  export GEMINI_API_KEY="$G" OPENAI_API_KEY="$O"; cd /root/v3 && { setsid nohup venv/bin/python run-code/run_full.py \
  --data data --pkg pkg/node_modules/nox-mem --work runs/full --deposit DEPOSIT.json \
  >> runs/full.console.log 2>&1 < /dev/null & }'
unset GEMINI OPENAI
```

After a crash or a reboot run it again, unchanged. Finished units are skipped; inside a unit, journaled turns are not
paid again. The turn in flight is redone, and its unanswered request is charged at an upper bound. Nothing restarts by
itself, because the keys are not on the host.

## Follow

```sh
ssh "$RESEARCH_HOST" 'tail -3 /root/v3/runs/full.console.log
  flock -n /root/v3/runs/full/driver.lock true && echo "NOT RUNNING" || echo "running"'
```

One line per finished unit (`units=done/2156 spent_usd=`). The pilot projects about 37 h; a large MN history takes
several minutes, so 30 minutes without a new line is worth a look.

The last line says how the job ended. **No `JOB_FIM` and lock free = the job died** (kill, reboot).

| `JOB_FIM rc` | Meaning | Action |
|---|---|---|
| 0 | complete | score and analyse |
| 1 | unexpected error (type and place in the line) | read it; a driver fix needs `--allow-driver-change` |
| 2 | refused to start | the line says why |
| 3 | spend cap (US$ 130) | owner decides; `--cap` is the only way past |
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
  costs, run history, hash manifests. No dataset text.
- `runs/full/` (stores and dataset text) is not published. Keep two copies (research host and Mac) and check the copy
  against `full-deposit/stores.sha256` before deleting anything.

## Offline tests

`python3 -m pytest -q test_full_run.py test_score.py test_bm25.py test_arms.py test_build_manifest.py` (needs pytest
and rank-bm25 0.2.2).

## Offline smoke

`unshare -n venv/bin/python run-code/smoke_full.py --root runs/NEW_DIR --pkg pkg/node_modules/nox-mem`: real adapters,
synthetic histories, providers answered locally, no network, `kill -9` in the middle and resume. About 3 minutes.
