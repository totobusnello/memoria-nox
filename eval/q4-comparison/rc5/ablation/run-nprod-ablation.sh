#!/bin/bash
# Exploratory ablation of N-prod (see protocol v2 §11). Six searches over copies of the N-prod union
# store, in parallel, top 10 only. GEMINI_API_KEY from the environment.
# Usage: run-nprod-ablation.sh <clone> <data root> <runs dir>
set -u
REPO=$1 DATA=$2 R=$3
A=$R/abl; PKG0=$R/noxmem-3.11.2/node_modules/nox-mem
Q=$DATA/eval/q4-comparison/cache/queries-rc4-all.jsonl
export DATA_ROOT=$DATA
[ -n "${GEMINI_API_KEY:-}" ] || { echo "GEMINI_API_KEY missing"; exit 2; }
cd $REPO/eval/q4-comparison || exit 1
mkdir -p $A/out
[ -d $A/pkg ] || python3 rc5/ablation/make_ablation_pkg.py $PKG0 $A/pkg > $A/make-pkg.log 2>&1 || exit 1
BOOSTS_OFF="NOX_DISABLE_TYPE_BOOST=1 NOX_DISABLE_SOURCE_TYPE_BOOST=1 NOX_DISABLE_SECTION_BOOST=1 NOX_DISABLE_RECENCY_BOOST=1 NOX_SALIENCE_MODE=off"
DEPTH="NOX_ABL_FTS_DEPTH=30 NOX_ABL_SEM_DEPTH=30"
declare -A ENV=( [R0]="" [R1]="" [R2]="$BOOSTS_OFF" [R3]="NOX_ABL_NO_DEDUPE=1" [R4]="$DEPTH" [R5]="$BOOSTS_OFF NOX_ABL_NO_DEDUPE=1 $DEPTH" )
declare -A NOEXP=( [R0]=0 [R1]=1 [R2]=0 [R3]=0 [R4]=0 [R5]=1 )
for r in R0 R1 R2 R3 R4 R5; do
  mkdir -p $A/$r; cp $R/Nprod/file-map.json $A/$r/
  python3 -c "
import sqlite3; s=sqlite3.connect('file:$R/Nprod/nox.db?mode=ro', uri=True); d=sqlite3.connect('$A/$r/nox.db'); s.backup(d)
if ${NOEXP[$r]}: d.execute(\"INSERT OR REPLACE INTO meta(key,value) VALUES('expansion_enabled','false')\")
d.commit()"
  ( env ${ENV[$r]} node rc5/noxprod_arm.mjs search --pkg $A/pkg --store $A/$r --queries $Q --out $A/out/$r.json --fetch 0 > $A/$r.log 2>&1; echo "exit=$?" >> $A/$r.log ) &
done
wait
echo "ablation done $(date -u +%FT%TZ)" >> $A/done.log
