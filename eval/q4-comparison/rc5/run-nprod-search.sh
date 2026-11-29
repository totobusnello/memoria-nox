#!/bin/bash
# N-prod searches (protocol v2): the union store over all 2,482 queries, and each per-conversation
# store over its own LoCoMo queries (scoped sensitivity). trackAccess=false; the package's default
# search otherwise (query expansion with gemini-2.5-flash-lite, boosts, diversity filter).
# GEMINI_API_KEY comes from the environment. Usage: run-nprod-search.sh <clone> <data root> <runs dir>
set -u
REPO=$1 DATA=$2 R=$3
PKG=$R/noxmem-3.11.2/node_modules/nox-mem
Q=$DATA/eval/q4-comparison/cache/queries-rc4-all.jsonl
export DATA_ROOT=$DATA
[ -n "${GEMINI_API_KEY:-}" ] || { echo "GEMINI_API_KEY missing"; exit 2; }
cd $REPO/eval/q4-comparison || exit 1
mkdir -p $R/out
node rc5/noxprod_arm.mjs search --pkg $PKG --store $R/Nprod --queries $Q --out $R/out/Nprod.json --fetch 50 > $R/Nprod-search.log 2>&1
echo "exit=$?" >> $R/Nprod-search.log
for d in $R/Nprod-s/conv-*; do c=$(basename $d)
  node rc5/noxprod_arm.mjs search --pkg $PKG --store $d --queries $Q --conv $c --out $R/out/Nprod-s-$c.json --fetch 50 > $R/Nprod-s-search-$c.log 2>&1
  echo "exit=$?" >> $R/Nprod-s-search-$c.log
done
echo "nprod search done $(date -u +%FT%TZ)" >> $R/nprod.log
