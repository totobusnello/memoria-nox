#!/usr/bin/env python3
"""Re-score the saved rankings using only files from the public record. No retrieval is run.

Usage, after extracting rc5-public-bundle.tar.gz into DIR and the code archive inside it:
    rescore-from-public.py DIR CODE_DIR [OUT.json]
CODE_DIR is where code-rc5-4a3d2399.tar.gz was extracted.
The scoring population is rebuilt from the query rows of M0.json (id, dataset, category, gold ids).
"""
import json, subprocess, sys, tempfile
from pathlib import Path

bundle, code = Path(sys.argv[1]), Path(sys.argv[2])
frozen = json.loads(next(bundle.rglob("report-final.json")).read_text())
outputs = {p.name: p for p in bundle.rglob("per-query-outputs/*.json")}


def leaves(o, p=""):
    if isinstance(o, dict):
        for k, v in o.items():
            yield from leaves(v, f"{p}/{k}")
    elif isinstance(o, list):
        for i, v in enumerate(o):
            yield from leaves(v, f"{p}/{i}")
    else:
        yield p, o


with tempfile.TemporaryDirectory() as tmp:
    queries = Path(tmp) / "queries.jsonl"
    rows = json.loads(outputs["M0.json"].read_text())["queries"]
    queries.write_text("".join(json.dumps({k: r[k] for k in ("question_id", "dataset", "category", "gold_chunk_ids")}) + "\n" for r in rows))
    out = Path(sys.argv[3]) if len(sys.argv) > 3 else Path(tmp) / "report.json"
    cmd = [sys.executable, str(code / "eval/q4-comparison/rc5/analyze.py"), "--queries", str(queries), "--out", str(out)]
    for flag, block in (("--arm", frozen["arms"]), ("--scoped-arm", frozen["scoped"]["arms"])):
        for name, rep in block.items():
            cmd += [flag, f"{name}={outputs[Path(rep['source']).name]}"]
    subprocess.run(cmd, check=True, capture_output=True)
    new = dict(leaves(json.loads(out.read_text())))

old = dict(leaves(frozen))
shared = [k for k in old.keys() & new.keys() if not k.endswith("/source")]
differ = sorted(k for k in shared if old[k] != new[k])
missing = sorted(old.keys() - new.keys())
print(f"values in frozen report: {len(old)}; in re-run: {len(new)}")
print(f"compared (source paths left out): {len(shared)}; differ: {len(differ)}")
print(f"only in frozen report: {len(missing)} ({', '.join(sorted({k.rsplit('/', 1)[-1] for k in missing}))})")
print(f"only in re-run: {len(new.keys() - old.keys())}")
for k in differ[:10]:
    print("DIFF", k, old[k], new[k])
sys.exit(1 if differ else 0)
