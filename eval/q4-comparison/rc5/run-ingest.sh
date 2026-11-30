#!/bin/bash
# rc5 full ingest (protocol v2, amendment A3). Keys come only from the environment of this process.
set -u
cd /root/rc5/memoria-nox/eval/q4-comparison || exit 1
export DATA_ROOT=/root/rc5/data MEM0_REASONING_FLAG=1 RC5_SPEND_DIR=/root/rc5/runs/spend RC5_SPEND_CAP_USD=100
export MEM0_TELEMETRY=False ANONYMIZED_TELEMETRY=False
unset OPENROUTER_API_KEY
R=/root/rc5/runs; mkdir -p $R
[ -n "${OPENAI_API_KEY:-}" ] && [ -n "${GEMINI_API_KEY:-}" ] || { echo "keys missing"; exit 2; }
echo "commit $(git rev-parse HEAD) start $(date -u +%FT%TZ)" > $R/launcher.log
/root/rc5/venv-rc5/bin/python -c "from fastembed import SparseTextEmbedding as S; S(model_name=\"Qdrant/bm25\")" >> $R/launcher.log 2>&1
/root/rc5/venv-default/bin/python -c "from fastembed import SparseTextEmbedding as S; S(model_name=\"Qdrant/bm25\")" >> $R/launcher.log 2>&1
run() {
  arm=$1; venv=$2
  for attempt in 1 2 3 4 5; do
    resume=""; [ -s $R/$arm/ingest.jsonl ] && resume=--resume
    /root/rc5/$venv/bin/python rc5/mem0_arm.py ingest --arm $arm --store $R/$arm --docs full $resume >> $R/$arm.log 2>&1
    rc=$?; echo "[$(date -u +%FT%TZ)] attempt $attempt exit=$rc" >> $R/$arm.log
    [ $rc -eq 0 ] || [ $rc -eq 3 ] && break
    sleep 60
  done
}
run M0 venv-rc5 &
run M1 venv-rc5 &
run M1s venv-rc5 &
run Mdefault venv-default &
wait
echo "all done $(date -u +%FT%TZ)" >> $R/launcher.log
