#!/usr/bin/env bash
# Run feasibility_counts.py on a frozen copy, proving the copy is unchanged (sha256 before == after).
# Usage (research host): run_feasibility.sh <frozen-copy.db> <out.json>
set -euo pipefail
db="$1"; out="$2"
before=$(sha256sum "$db" | cut -d' ' -f1)
python3 "$(dirname "$0")/feasibility_counts.py" "$db" > "$out.tmp"
rc=$?
after=$(sha256sum "$db" | cut -d' ' -f1)
[ "$before" = "$after" ] || { echo "FROZEN COPY CHANGED: $before -> $after" >&2; exit 3; }
python3 - "$out.tmp" "$before" "$out" <<'PY'
import json, sys
d = json.load(open(sys.argv[1])); d["frozen_copy_sha256"] = sys.argv[2]
json.dump(d, open(sys.argv[3], "w"), indent=1, sort_keys=True)
PY
rm -f "$out.tmp"
echo "exit=$rc sha256=$before unchanged"
