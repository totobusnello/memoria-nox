#!/bin/bash
# Exploratory ablation, second round (protocol v2 §11): the FTS query form. R6 = the package's own
# OR fallback forced on (NOX_FTS_OR_FALLBACK=on: OR only when the AND query returns nothing);
# R7 = OR query always (NOX_ABL_FTS_OR=1). Everything else as N-prod. Usage as run-nprod-ablation.sh.
set -u
REPO=$1 DATA=$2 R=$3
A=$R/abl2; PKG0=$R/noxmem-3.11.2/node_modules/nox-mem
Q=$DATA/eval/q4-comparison/cache/queries-rc4-all.jsonl
export DATA_ROOT=$DATA
[ -n "${GEMINI_API_KEY:-}" ] || { echo "GEMINI_API_KEY missing"; exit 2; }
cd $REPO/eval/q4-comparison || exit 1
mkdir -p $A/out
[ -d $A/pkg ] || python3 rc5/ablation/make_ablation_pkg.py $PKG0 $A/pkg > $A/make-pkg.log 2>&1 || exit 1
declare -A ENV=( [R6]="NOX_FTS_OR_FALLBACK=on" [R7]="NOX_ABL_FTS_OR=1" )
for r in R6 R7; do
  mkdir -p $A/$r; cp $R/Nprod/file-map.json $A/$r/
  python3 -c "
import sqlite3; s=sqlite3.connect('file:$R/Nprod/nox.db?mode=ro', uri=True); d=sqlite3.connect('$A/$r/nox.db'); s.backup(d); d.commit()"
  ( env ${ENV[$r]} node rc5/noxprod_arm.mjs search --pkg $A/pkg --store $A/$r --queries $Q --out $A/out/$r.json --fetch 0 > $A/$r.log 2>&1; echo "exit=$?" >> $A/$r.log ) &
done
wait
echo "ablation2 done $(date -u +%FT%TZ)" >> $A/done.log
