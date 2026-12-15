#!/bin/bash
# NOTE (2026-12-14): the Mac copy this script verified was removed by the owner's decision on 2026-12-14.
# The evidence now lives as a SINGLE copy on the research host under /var/backups/nox-mem/. This script is kept
# only to document how the copy was verified; it cannot run as-is.
# Second copy of the BEAM confirmation §8 preservation on the Mac, verified by sha256 at the destination.
set -euo pipefail
SRC=${BEAM_PRESERVE_HOST:?set BEAM_PRESERVE_HOST}:/var/backups/nox-mem/confirm-beam-full-2026-12-11/
DST="$HOME/Backups/memoria-nox-confirm-beam-2026-12-11"
if [ ! -d "$DST" ]; then
  echo "ERROR: destination $DST does not exist. The Mac copy was removed by the owner on 2026-12-14; the single copy now lives on the research host under /var/backups/nox-mem/. Verify there, not here." >&2
  exit 1
fi
mkdir -p "$DST/recibos"
rsync -a --partial "$SRC" "$DST/"
cd "$DST"
python3 - <<'EOF'
import hashlib, json, sys, datetime
m = json.load(open("MANIFESTO-LASTRO.json"))
def sha(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(1 << 22), b""): h.update(b)
    return h.hexdigest()
res = {"checked": datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"), "items": {}}
bad = 0
for name, p in m["pieces"].items():
    got = sha(p["archive"]); ok = got == p["archive_sha256"]; bad += not ok
    res["items"][p["archive"]] = {"ok": ok, "sha256": got}
got = sha(m["files_manifest"]); ok = got == m["files_manifest_sha256"]; bad += not ok
res["items"][m["files_manifest"]] = {"ok": ok, "sha256": got}
res["divergent"] = bad
json.dump(res, open(f"recibos/verify-{res['checked']}.json", "w"), indent=1)
print(json.dumps(res, indent=1)); sys.exit(1 if bad else 0)
EOF
