#!/usr/bin/env python3
"""Exploratory ablation of N-prod (not pre-specified in protocol v2): copy the installed nox-mem
package and add two env-gated switches to dist/search.js. With no NOX_ABL_* variable set the copy
behaves exactly like the original (the replaced expressions are the defaults). Query expansion and
the boosts need no patch: expansion is turned off by the product's own `meta.expansion_enabled`
setting, the boosts by the package's own NOX_DISABLE_* variables.

  NOX_ABL_NO_DEDUPE=1     final list = top `limit` of the fused list, without search-dedup's filter
  NOX_ABL_FTS_DEPTH=<n>   candidates per FTS batch (default limit*2)
  NOX_ABL_SEM_DEPTH=<n>   candidates of the semantic batch (default limit*4)
  NOX_ABL_FTS_OR=1        the FTS leg always queries the package's own OR expression (buildFtsOrQuery:
                          stopwords removed, terms joined by OR) instead of the sanitized string, whose
                          implicit AND requires every word of the question in the chunk

  python3 make_ablation_pkg.py <installed nox-mem dir> <destination dir>
"""
import hashlib
import json
import shutil
import sys
from pathlib import Path

src, dst = Path(sys.argv[1]).resolve(), Path(sys.argv[2]).resolve()
if dst.exists():
    sys.exit(f"{dst} exists")
shutil.copytree(src, dst, symlinks=True)
# npm may hoist the package's dependencies to the node_modules that contains it; the copy lives
# elsewhere, so it gets a link to that directory (resolution then finds the same dependency files)
if not (dst / "node_modules").exists() and src.parent.name == "node_modules":
    (dst / "node_modules").symlink_to(src.parent)
f = dst / "dist" / "search.js"
s = f.read_text()
before = hashlib.sha256(s.encode()).hexdigest()
EDITS = [
    ("    const perVariantLimit = limit * 2;\n",
     "    const perVariantLimit = process.env.NOX_ABL_FTS_DEPTH ? Number(process.env.NOX_ABL_FTS_DEPTH) : limit * 2;\n"),
    ("    const semPromise = searchSemantic(query.trim(), perVariantLimit * 2, trackAccess, filter);\n",
     "    const semPromise = searchSemantic(query.trim(), process.env.NOX_ABL_SEM_DEPTH ? Number(process.env.NOX_ABL_SEM_DEPTH) : limit * 4, trackAccess, filter);\n"),
    ("        rows = runFts(sanitized);\n",
     "        rows = process.env.NOX_ABL_FTS_OR === \"1\" ? runFts(buildFtsOrQuery(sanitized) || sanitized) : runFts(sanitized);\n"),
    ("    const final = dedupe(preDedup, limit);\n",
     "    const final = process.env.NOX_ABL_NO_DEDUPE === \"1\" ? preDedup.slice(0, limit) : dedupe(preDedup, limit);\n"),
]
for old, new in EDITS:
    if s.count(old) != 1:
        sys.exit(f"anchor not found exactly once: {old.strip()}")
    s = s.replace(old, new)
f.write_text(s)
(dst / "ABLATION.json").write_text(json.dumps({
    "source": str(src), "search_js_sha256_before": before,
    "search_js_sha256_after": hashlib.sha256(s.encode()).hexdigest(),
    "edits": [{"old": o, "new": n} for o, n in EDITS]}, indent=1))
print("ok", before[:12], "->", hashlib.sha256(s.encode()).hexdigest()[:12])
