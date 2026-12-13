#!/usr/bin/env bash
# Notes-chunking diagnostic, 2026-12-13. Same recipe as the 2026-11-30 D78 gate (run.sh there):
# unchanged harness run-gold-eval-v3.mjs, searchHybrid from the production dist, trackAccess=false,
# one isolated DB copy per run, production search switches copied from the running process.
# Reads GEMINI_API_KEY from the FIFO given as $1 (removed after reading).
set -uo pipefail
W=/root/diag-notas
K=$(cat "$1"); rm -f "$1"
[ -n "$K" ] || { echo "no key"; exit 2; }
DIST=$W/nox-mem/dist
run() { # name k
  local name=$1 k=$2 db=$W/db-$1.db
  [ -f "$db" ] || { echo "missing $db"; exit 3; }
  mkdir -p $W/ws-$name
  python3 -I $W/scripts/table_counts.py "$db" $W/counts-$name-before.json
  echo "== run $name k=$k NOX_DB_PATH=$db start $(date -u +%T)"
  env -i PATH=/usr/local/bin:/usr/bin:/bin HOME=$W/ws-$name OPENCLAW_WORKSPACE=$W/ws-$name \
    NOX_DB_PATH="$db" NOX_DIST=$DIST GEMINI_API_KEY="$K" GOLD_K_EVAL=$k \
    NOX_SALIENCE_MODE=active NOX_SECTION_BOOST_MODE=active NOX_MUTEX_QUERY_ENTITY_THRESHOLD=2 NOX_RERANKER_MODE=off \
    node $W/run-gold-eval-v3.mjs $W/golden-queries-v3.jsonl $W/resolved-map.json $W/out-$name.json \
    > $W/score-$name.log 2>&1
  echo "== run $name exit=$? $(date -u +%T)"
  python3 -I $W/scripts/table_counts.py "$db" $W/counts-$name-after.json
}
run k10 10
run k100 100
echo ALL_DONE
