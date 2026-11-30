#!/bin/bash
# N-prod ingest (protocol v2): nox-mem 3.11.2 from npm, one union store and one store per LoCoMo
# conversation (scoped sensitivity). Only embeddings (Gemini) are paid. GEMINI_API_KEY comes from the
# environment of this process. Usage: run-nprod-ingest.sh <memoria-nox clone> <data root> <runs dir>
set -u
REPO=$1 DATA=$2 R=$3
PKGDIR=$R/noxmem-3.11.2
export DATA_ROOT=$DATA
[ -n "${GEMINI_API_KEY:-}" ] || { echo "GEMINI_API_KEY missing"; exit 2; }
[ -d $PKGDIR/node_modules/nox-mem ] || npm install --silent --prefix $PKGDIR nox-mem@3.11.2 || exit 1
PKG=$PKGDIR/node_modules/nox-mem
(cd $PKGDIR && npm ls --all > $R/nprod-npm-ls.txt 2>&1)
cd $REPO/eval/q4-comparison || exit 1
node rc5/noxprod_arm.mjs ingest --pkg $PKG --store $R/Nprod --docs full > $R/Nprod.log 2>&1; echo "exit=$?" >> $R/Nprod.log
for c in $(python3 -c "import json;print(' '.join(sorted({json.loads(l)['conversation_id'] for l in open('$DATA/eval/q4-comparison/cache/locomo.jsonl')})))"); do
  node rc5/noxprod_arm.mjs ingest --pkg $PKG --store $R/Nprod-s/$c --docs full --conv $c > $R/Nprod-s-$c.log 2>&1
  echo "exit=$?" >> $R/Nprod-s-$c.log
done
echo "nprod ingest done $(date -u +%FT%TZ)" >> $R/nprod.log
