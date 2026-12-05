# LongMemEval_S study: run book

The order of operations for `PROTOCOL.md` (v2.2) on the research host, inside tmux. API keys come from
the owner's environment (`GEMINI_API_KEY`; M0 also reads `GOOGLE_API_KEY`), never from a file. No
`NOX_*` variable may be set in the shell: the orchestrator and every driver refuse to start.

## 0. Environments

| what | how | used by |
|---|---|---|
| `PKG3113` | `npm install nox-mem@3.11.3` in its own directory (no `--ignore-scripts`: better-sqlite3 needs its binary); `PKG3113=<dir>/node_modules/nox-mem` | N-3.11.3, G2, G7, G8 |
| `PKG3112` | the same with `nox-mem@3.11.2` | N-3.11.2, G2, G8 |
| `M0PY` | a venv from `../rc5/requirements-rc5.txt` (mem0ai 2.0.10, fastembed 0.9.1, qdrant-client 1.20.0, no spaCy); the first use downloads fastembed's `Qdrant/bm25` | M0, M0-off, G7, G8 |
| `NCPY` | a venv with `google-generativeai` and `sqlite-vec` (tested: 0.8.6 and 0.1.9; each process records its `pip freeze`, G1) | N-core |
| data | `longmemeval_s_cleaned.json`, sha256 checked by G0 | all |

Record the npm tarballs' sha256 (`npm pack nox-mem@3.11.3`, `npm pack nox-mem@3.11.2`) with the run.

Before anything paid: `python3 -m pytest -q` in this directory with `LME_NOX_PKG_3113`,
`LME_NOX_PKG_3112`, `LME_M0_PYTHON` and `LME_NCORE_PYTHON` set. Nothing should be skipped.

## 1. Smoke (13 questions, every arm)

```sh
GOPTS="--pkg-3113 $PKG3113 --pkg-3112 $PKG3112 --m0-python $M0PY"   # smoke_gates.py takes no --ncore-python
OPTS="$GOPTS --ncore-python $NCPY"
python3 run_study.py init --data $DATA --manifest input-manifest.json --work $WS      # G0, ledger (US$ 30)
python3 run_study.py run  --work $WS --data $DATA --phase smoke --questions smoke $OPTS
python3 smoke_gates.py g2       --work $WS --data $DATA $GOPTS                       # G2 (one fixture ingest per package)
python3 smoke_gates.py g7-units --work $WS --data $DATA --arms M0 --questions all     # countTokens (free), ~49k turns
python3 smoke_gates.py g7       --work $WS --data $DATA $GOPTS                       # G7 probes + stop rule
python3 smoke_gates.py g8       --work $WS --data $DATA $GOPTS                       # G8 canaries
python3 run_study.py project    --work $WS                                           # G9 projection
```

Exit 2 anywhere is an integrity violation: stop and read the log it names. `run` exit 5 is a pause
(an ingest that failed for another reason): rerun the same command, and it resumes.

## 2. The owner reads the gates

`$WS/gates/`: `G2.json`, `G7.json` (with `G7-units.json`), `G8.json`, `G9-projection.json`. A gate that
did not pass stops the study unless the owner lets it through in `$WS/gates/owner-decisions.json`, one
key per gate (`{"G9": "<who, when, what was decided>"}`). The G9 projection reports two bases: the
smoke cost at list price (`projected_usd`, which `fits` uses) and the reservations (`projected_reserved_usd`).

## 3. Full run (500 questions), stores rebuilt from scratch, same ledger

```sh
python3 run_study.py init --data $DATA --manifest input-manifest.json --work $WF --ledger $WS/ledger
python3 run_study.py run  --work $WF --data $DATA --phase full --questions all --gates $WS/gates $OPTS
python3 smoke_gates.py g7-units --work $WF --data $DATA --arms N-3.11.3,N-core,M0 --questions all   # G7 (Q) report
python3 run_study.py export --work $WF --out $WF/arms
python3 scorer.py --table $WF/input/scorer-table.jsonl $(for a in N-3.11.3 N-3.11.2 M0 M0-off N-core B-sess; do echo --arm $a=$WF/arms/$a.jsonl; done) --out $WF/report.json
```

Then the preservation of §6: two copies of the inputs, every attempt, the ledger, the gates and the
closed stores, with their sha256 in `MANIFESTO-LASTRO.json`.
