#!/usr/bin/env bash
# Records assets/readme/demo.gif from demo.tape against a published nox-mem version.
# Usage: GEMINI_API_KEY=... assets/readme/demo/record.sh [version]   (default: latest on npm)
# Needs vhs, jq, node 20+. The recorded shell runs in a throwaway HOME (vhs itself keeps the real
# one for its browser cache), so no real path or store shows up.
set -euo pipefail
: "${GEMINI_API_KEY:?set GEMINI_API_KEY (vectorize and answer need it)}"
HERE="$(cd "$(dirname "$0")" && pwd)"
VERSION="${1:-latest}"
WORK="$(mktemp -d)"
trap 'kill "$(lsof -tiTCP:18802 -sTCP:LISTEN 2>/dev/null)" 2>/dev/null || true; rm -rf "$WORK"' EXIT

if lsof -iTCP:18802 -sTCP:LISTEN >/dev/null 2>&1; then
  echo "port 18802 is in use; stop that server first" >&2; exit 1
fi

npm install --silent --prefix "$WORK/pkg" "nox-mem@$VERSION" >/dev/null
export PATH="$WORK/pkg/node_modules/.bin:$PATH"
export DEMO_HOME="$WORK/home"
unset NOX_DB_PATH OPENCLAW_WORKSPACE NOX_SALIENCE_MODE NOX_QUERY_EXPANSION
mkdir -p "$DEMO_HOME/notes"
cp "$HERE"/notes/*.md "$DEMO_HOME/notes/"

# ingest and vectorize as the recorded shell will see it (HOME = DEMO_HOME)
HOME="$DEMO_HOME" bash -c 'for f in "$HOME"/notes/*.md; do nox-mem ingest "$f" >/dev/null; done; nox-mem vectorize >/dev/null'
echo "recording with nox-mem $(nox-mem --version)"

cd "$WORK"
vhs "$HERE/demo.tape"
cp "$WORK/demo.gif" "$HERE/../demo.gif"
echo "wrote $HERE/../demo.gif"
