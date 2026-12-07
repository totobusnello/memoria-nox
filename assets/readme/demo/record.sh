#!/usr/bin/env bash
# Records assets/readme/demo.gif from demo.tape against a published nox-mem version.
# Usage: GEMINI_API_KEY=... assets/readme/demo/record.sh [version]   (default: 3.11.3, the version the
# notes were checked against; re-check demo/notes/ before recording another one)
# Needs vhs >= 0.11, jq, lsof, node 20+. The recorded shell is started clean (env -i, no rc files)
# with a throwaway HOME; vhs itself keeps the real HOME for its browser cache.
set -euo pipefail
: "${GEMINI_API_KEY:?set GEMINI_API_KEY (vectorize and answer need it)}"
HERE="$(cd "$(dirname "$0")" && pwd)"
VERSION="${1:-3.11.3}"

# Refuse before touching anything if the demo port is taken: the tape starts its own server there.
if lsof -iTCP:18802 -sTCP:LISTEN >/dev/null 2>&1; then
  echo "port 18802 is in use; stop that server first" >&2; exit 1
fi

WORK="$(mktemp -d)"
# Only processes started from this run's own package are stopped, never another server.
trap 'pkill -f -- "$WORK/pkg/node_modules" 2>/dev/null || true; rm -rf "$WORK"' EXIT

npm install --silent --prefix "$WORK/pkg" "nox-mem@$VERSION" >/dev/null
export PATH="$WORK/pkg/node_modules/.bin:$PATH"
# The recorded shell gets only the package, node, jq and the system tools.
export DEMO_PATH="$WORK/pkg/node_modules/.bin:$(dirname "$(command -v node)"):$(dirname "$(command -v jq)"):/usr/bin:/bin"
export DEMO_HOME="$WORK/home"
mkdir -p "$DEMO_HOME/notes"
cp "$HERE"/notes/*.md "$DEMO_HOME/notes/"

got="$(nox-mem --version)"
[ "$got" = "$VERSION" ] || { echo "installed $got, asked for $VERSION" >&2; exit 1; }

# Ingest and vectorize in the same clean environment the recorded shell will have.
env -i HOME="$DEMO_HOME" PATH="$DEMO_PATH" GEMINI_API_KEY="$GEMINI_API_KEY" bash --norc --noprofile -euo pipefail -c '
  for f in "$HOME"/notes/*.md; do nox-mem ingest "$f" >/dev/null; done
  nox-mem vectorize >/dev/null
  nox-mem search "salience formula" --limit 1 | grep "notes/salience.md" >/dev/null
'
echo "recording with nox-mem $got"

cd "$WORK"
vhs "$HERE/demo.tape"
[ -s "$WORK/demo.gif" ] || { echo "vhs wrote no gif" >&2; exit 1; }
cp "$WORK/demo.gif" "$HERE/../demo.gif"
echo "wrote $HERE/../demo.gif"
