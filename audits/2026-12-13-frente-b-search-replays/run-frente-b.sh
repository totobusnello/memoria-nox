#!/usr/bin/env bash
# Front B, 2026-12-13. Research host only, everything under /root/frente-b; production is never opened.
# Reuses the diagnostic's snapshot, ruler, resolver, production dist and helper scripts under /root/diag-notas.
# Usage: run-frente-b.sh <step>   steps: resolve | counts <tag> | embed (key on stdin) | run | salience | mech | prodsal | census | analyze | sha
set -uo pipefail
W=/root/frente-b
D=/root/diag-notas
S=$W/scripts
PROD_DIST=$D/nox-mem/dist
NM_DIST=$W/nm3116/node_modules/nox-mem/dist
RULER=$D/golden-queries-v3.jsonl
ENVC=(PATH=/usr/local/bin:/usr/bin:/bin NOX_SALIENCE_MODE=active NOX_SECTION_BOOST_MODE=active
      NOX_MUTEX_QUERY_ENTITY_THRESHOLD=2 NOX_RERANKER_MODE=off)

engine_env() { # name -> env -i prefix for that engine's copy
  local n=$1
  mkdir -p "$W/ws-$n"
  echo env -i "${ENVC[@]}" HOME=$W/ws-$n OPENCLAW_WORKSPACE=$W/ws-$n NOX_DB_PATH=$W/db-$n.db
}

case "${1:-}" in
  resolve)
    # before any engine opens db-3116 (3.11.6 migrates meta.schema_version on open)
    GOLD_DB=$W/db-3116.db python3 -I $D/resolve-gold-anchors.py $RULER $W/resolve.json --selftest > $W/resolve.log 2>&1
    echo "resolve exit=$?"
    python3 -I $D/scripts/build_map.py $RULER $W/resolve.json $W/resolved-map.json
    python3 -I -c "import json,sys; a=json.load(open(sys.argv[1])); b=json.load(open(sys.argv[2])); print('resolved map equal to the diagnostic:', a==b)" \
      $W/resolved-map.json $D/resolved-map.json ;;
  counts)
    for n in prod 3116; do python3 -I $D/scripts/table_counts.py $W/db-$n.db $W/counts-$n-$2.json; done ;;
  embed)
    K=$(cat); [ -n "$K" ] || { echo "no key"; exit 2; }
    for n in 3116 prod; do
      dist=$NM_DIST; [ $n = prod ] && dist=$PROD_DIST
      $(engine_env $n) GEMINI_API_KEY="$K" node $S/fb_embed.mjs $dist $RULER $W/emb-$n.json
      echo "embed $n exit=$?"
    done ;;
  run)
    python3 -I $S/make_plans.py $W/plan-3116.json $W/plan-prod.json
    echo "== prod start $(date -u +%T) NOX_DB_PATH=$W/db-prod.db"
    # both engines get the SAME frozen vectors (the 3.11.6 set): the provider is not bit-deterministic
    $(engine_env prod) node $S/fb_run.mjs $PROD_DIST $RULER $W/emb-3116.json $W/plan-prod.json $W/out-prod.json
    echo "== prod exit=$? $(date -u +%T)"
    echo "== 3116 start $(date -u +%T) NOX_DB_PATH=$W/db-3116.db"
    $(engine_env 3116) FB_TRACE=$W/trace-3116.jsonl node $S/fb_run.mjs $NM_DIST $RULER $W/emb-3116.json $W/plan-3116.json $W/out-3116.json
    echo "== 3116 exit=$? $(date -u +%T)"
    ls $W/trace-3116.jsonl 2>/dev/null && echo "TRACE FILE LEFT BEHIND" || echo "trace file removed" ;;
  salience)
    # add-on arm (requested after the main run): salience active (production) vs shadow, same 3.11.6 copy, trackAccess=false
    python3 -I $S/make_plans.py $W/plan-3116.json $W/plan-prod.json $W/plan-salience.json
    echo "== salience start $(date -u +%T) NOX_DB_PATH=$W/db-3116.db"
    $(engine_env 3116) FB_TRACE=$W/trace-sal.jsonl node $S/fb_run.mjs $NM_DIST $RULER $W/emb-3116.json $W/plan-salience.json $W/out-salience.json
    echo "== salience exit=$? $(date -u +%T)"
    ls $W/trace-sal.jsonl 2>/dev/null && echo "TRACE FILE LEFT BEHIND" || echo "trace file removed" ;;
  census)
    python3 -I $S/fb_key_census.py $D/snap.db $D/census-chunks.tsv $W/key-census.json ;;
  analyze)
    python3 -I $S/fb_analyze.py $D/snap.db $RULER $W/resolve.json $W/out-3116.json $W/out-prod.json $D/out-k10.json \
      $W/emb-3116.json $W/emb-prod.json $W/key-census.json $W/private-per-query.json $W/agg.json \
      $W/out-salience.json $W/out-prod-sal.json $W/out-mech.json ;;
  mech)
    python3 -I $S/make_plans.py $W/plan-3116.json $W/plan-prod.json $W/plan-salience.json $W/plan-mech.json
    echo "== mech start $(date -u +%T) NOX_DB_PATH=$W/db-3116.db"
    $(engine_env 3116) FB_TRACE=$W/trace-mech.jsonl node $S/fb_run.mjs $NM_DIST $RULER $W/emb-3116.json $W/plan-mech.json $W/out-mech.json
    echo "== mech exit=$? $(date -u +%T)"
    ls $W/trace-mech.jsonl 2>/dev/null && echo "TRACE FILE LEFT BEHIND" || echo "trace file removed" ;;
  prodsal)
    # parity diagnosis: the production engine with salience shadow (same frozen vectors), compared with 3.11.6's shadow
    python3 -I -c "import json,sys; json.dump([{'name':'S60','limit':10,'env':{'NOX_SALIENCE_MODE':'shadow'}},{'name':'S60_L5','limit':5,'env':{'NOX_SALIENCE_MODE':'shadow'}}], open(sys.argv[1],'w'), indent=1)" $W/plan-prod-sal.json
    $(engine_env prod) node $S/fb_run.mjs $PROD_DIST $RULER $W/emb-3116.json $W/plan-prod-sal.json $W/out-prod-sal.json
    echo "== prod salience-shadow exit=$? $(date -u +%T)" ;;
  sha)
    sha256sum $D/snap.db; cat $D/snap.db.sha256 ;;
  *) echo "unknown step"; exit 2 ;;
esac
