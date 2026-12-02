#!/bin/bash
# Same-host latency (protocol v2 §12.2). Every arm on the research host, one process at a time, never
# two arms at once (run-search.sh ran arms concurrently unless SEQ was set, so the latencies of the
# scored runs are not comparable). The arm order rotates by one position per block, so each arm
# takes each position once. CPU steal is read from /proc/stat around every process.
# Keys come only from the environment. Usage: run-latency.sh <blocks dir> <out dir>
set -u
B=$1 O=$2
R=/root/rc5/runs
REPO=/root/rc5/memoria-nox/eval/q4-comparison
PKG=$R/noxmem-3.11.2/node_modules/nox-mem
export DATA_ROOT=/root/rc5/data MEM0_REASONING_FLAG=1 RC5_SPEND_DIR=$R/spend RC5_SPEND_CAP_USD=100
export MEM0_TELEMETRY=False ANONYMIZED_TELEMETRY=False
unset OPENROUTER_API_KEY
[ -n "${OPENAI_API_KEY:-}" ] && [ -n "${GEMINI_API_KEY:-}" ] || { echo "keys missing"; exit 2; }
cd $REPO || exit 1
mkdir -p $O
ARMS=(Ncore Nprod Nprod-noexp M0 M1 Mdefault)
steal() { awk '/^cpu /{print $9, $2+$3+$4+$5+$6+$7+$8+$9}' /proc/stat; }
run_arm() {  # arm block-file out-file
  case $1 in
    Ncore)       /root/rc5/venv-ncore/bin/python rc5/ncore_arm.py --db $R/latency/ncore.db --queries $2 --out $3 --scope union ;;
    Nprod)       node rc5/noxprod_arm.mjs search --pkg $PKG --store $R/Nprod --queries $2 --out $3 --fetch 50 ;;
    Nprod-noexp) node rc5/noxprod_arm.mjs search --pkg $PKG --store $R/abl/R1 --queries $2 --out $3 --fetch 50 ;;
    M0|M1)       /root/rc5/venv-rc5/bin/python rc5/mem0_arm.py search --arm $1 --store $R/$1 --queries $2 --out $3 ;;
    Mdefault)    /root/rc5/venv-default/bin/python rc5/mem0_arm.py search --arm Mdefault --store $R/Mdefault --queries $2 --out $3 ;;
  esac
}
echo "commit $(git -C $REPO rev-parse HEAD) start $(date -u +%FT%TZ) host $(hostname) nproc $(nproc)" >> $O/run.log
for b in 0 1 2 3 4 5; do
  for i in 0 1 2 3 4 5; do
    arm=${ARMS[$(( (i + b) % 6 ))]}
    s0=$(steal); t0=$(date -u +%FT%TZ)
    run_arm $arm $B/b$b.jsonl $O/$arm-b$b.json > $O/$arm-b$b.log 2>&1
    rc=$?; s1=$(steal)
    echo "{\"block\":$b,\"pos\":$i,\"arm\":\"$arm\",\"exit\":$rc,\"start\":\"$t0\",\"end\":\"$(date -u +%FT%TZ)\",\"steal0\":\"$s0\",\"steal1\":\"$s1\",\"load\":\"$(cut -d' ' -f1-3 /proc/loadavg)\"}" >> $O/steps.jsonl
  done
done
echo "done $(date -u +%FT%TZ)" >> $O/run.log
