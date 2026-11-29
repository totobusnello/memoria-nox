#!/bin/bash
# Exploratory ablation, third round (protocol v2 §11). With the FTS leg on OR, does the weight of
# the expansion's extra FTS batches explain the LoCoMo loss? R8 = OR query + expansion off;
# R9 = OR query + expansion off + boosts off + dedupe off + depth 30/30. Reuses the abl2 package copy.
set -u
REPO=$1 DATA=$2 R=$3
A=$R/abl3; PKG=$R/abl2/pkg
Q=$DATA/eval/q4-comparison/cache/queries-rc4-all.jsonl
export DATA_ROOT=$DATA
[ -n "${GEMINI_API_KEY:-}" ] || { echo "GEMINI_API_KEY missing"; exit 2; }
[ -f $PKG/ABLATION.json ] || { echo "abl2 package copy missing"; exit 1; }
cd $REPO/eval/q4-comparison || exit 1
mkdir -p $A/out
BOOSTS_OFF="NOX_DISABLE_TYPE_BOOST=1 NOX_DISABLE_SOURCE_TYPE_BOOST=1 NOX_DISABLE_SECTION_BOOST=1 NOX_DISABLE_RECENCY_BOOST=1 NOX_SALIENCE_MODE=off"
declare -A ENV=( [R8]="NOX_ABL_FTS_OR=1" [R9]="NOX_ABL_FTS_OR=1 $BOOSTS_OFF NOX_ABL_NO_DEDUPE=1 NOX_ABL_FTS_DEPTH=30 NOX_ABL_SEM_DEPTH=30" )
for r in R8 R9; do
  mkdir -p $A/$r; cp $R/Nprod/file-map.json $A/$r/
  python3 -c "
import sqlite3; s=sqlite3.connect('file:$R/Nprod/nox.db?mode=ro', uri=True); d=sqlite3.connect('$A/$r/nox.db'); s.backup(d)
d.execute(\"INSERT OR REPLACE INTO meta(key,value) VALUES('expansion_enabled','false')\"); d.commit()"
  ( env ${ENV[$r]} node rc5/noxprod_arm.mjs search --pkg $PKG --store $A/$r --queries $Q --out $A/out/$r.json --fetch 0 > $A/$r.log 2>&1; echo "exit=$?" >> $A/$r.log ) &
done
wait
echo "ablation3 done $(date -u +%FT%TZ)" >> $A/done.log
