#!/usr/bin/env python3
"""Independent check of the nox-mem 3.11.3 search fix on the public synthetic PT-BR corpus.

Why this set: the fix (hybrid FTS leg queried with OR; query expansion off by default) was chosen
by looking at the LoCoMo + LongMemEval queries of the IP&M revision (protocol v2 §11), so a score on
those queries is not an estimate for the fixed release. The synthetic corpus (synthetic-ptbr/, 200
files, 45 fact queries with planted answers, Brazilian Portuguese) took no part in that choice.

RULE (committed before the first run, 2026-11-29): the candidate passes if its mean nDCG@10 under
the latent truth T (gold ideal, synthetic-ptbr/metrics.py) is not below 3.11.2's by more than 0.01.
45 queries can show the absence of a regression of that size, not a gain; the difference and a
paired bootstrap interval (10,000 resamples, seed 42) are reported whatever the outcome. Identity
check: the candidate with NOX_HYBRID_FTS_QUERY=and and NOX_QUERY_EXPANSION=on must give the same
mean as 3.11.2 within the run-to-run noise of the expansion LLM (reported, not a gate).

Arms (each its own workspace and database, the whole corpus ingested by the package's own CLI,
embeddings by Gemini; search = searchHybrid, top 10, trackAccess=false):
  base       nox-mem 3.11.2 from npm
  cand       candidate package directory (3.11.3 build), defaults
  cand-old   candidate with the two rollback switches (identity check)

  GEMINI_API_KEY=... python3 validate_fix_synthetic.py --cand <nox-mem package dir> --out <dir>
"""
from __future__ import annotations

import argparse
import importlib.util
import json
import os
import random
import shutil
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]
SYN = ROOT / "synthetic-ptbr"
_spec = importlib.util.spec_from_file_location("synmetrics", SYN / "metrics.py")
M = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(M)

THRESHOLD = 0.01
SEED, B = 42, 10_000


def sh(cmd, env, cwd=None) -> str:
    r = subprocess.run(cmd, env=env, cwd=cwd, capture_output=True, text=True)
    if r.returncode:
        raise SystemExit(f"{' '.join(map(str, cmd[:4]))} failed: {r.stderr[-2000:]}")
    return r.stdout


def run_arm(name: str, pkg_dir: Path, extra_env: dict, plan: dict, work: Path) -> dict:
    ws, db, home = work / f"ws-{name}", work / f"db-{name}.sqlite", work / "home"
    shutil.rmtree(ws, ignore_errors=True)
    for p in work.glob(f"db-{name}.sqlite*"):
        p.unlink()
    home.mkdir(parents=True, exist_ok=True)
    shutil.copytree(SYN / "corpus", ws)
    env = {"PATH": os.environ["PATH"], "HOME": str(home), "OPENCLAW_WORKSPACE": str(ws),
           "NOX_DB_PATH": str(db), "GEMINI_API_KEY": os.environ["GEMINI_API_KEY"], **extra_env}
    dist = pkg_dir / "dist"
    sh(["node", str(dist / "index.js"), "ingest", *[f["path"] for f in plan["files"]]], env, cwd=ws)
    qfile = work / "queries.json"
    qfile.write_text(json.dumps([{"id": q["id"], "text": q["text"]} for q in plan["queries"]], ensure_ascii=False))
    out = json.loads(sh(["node", str(HERE / "nm_hybrid.mjs"), str(dist), str(qfile)], env, cwd=ws))
    version = json.loads((pkg_dir / "package.json").read_text())["version"]
    return {"version": version, "env": extra_env, "rankings": out["rankings"], "chunks": out["chunks"]}


def score(arm: dict, plan: dict) -> dict[str, float]:
    text = arm["chunks"]
    res = {}
    for q in plan["queries"]:
        if q["kind"] != "fact":
            continue
        fact = next(f for f in plan["facts"] if f["id"] == q["fact"])
        items = {fact["primary"]["id"]: fact["primary"]["text"], **{a["id"]: a["text"] for a in fact["paraphrases"]}}
        T = {cid for cid, t in text.items() if any(items[i] in t for i in q["T"])}
        rank = [str(x) for x in arm["rankings"][q["id"]]]
        s = M.ndcg_gold(rank, {str(c) for c in T})
        if s is not None:
            res[q["id"]] = s
    return res


def boot(a: dict, b: dict) -> dict:
    ids = sorted(set(a) & set(b))
    d = [a[i] - b[i] for i in ids]
    rng = random.Random(SEED)
    draws = sorted(sum(rng.choice(d) for _ in d) / len(d) for _ in range(B))
    return {"n": len(ids), "diff": round(sum(d) / len(d), 4),
            "ci95": [round(draws[int(0.025 * B)], 4), round(draws[int(0.975 * B) - 1], 4)],
            "higher": sum(x > 0 for x in d), "lower": sum(x < 0 for x in d), "equal": sum(x == 0 for x in d)}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--cand", required=True)
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    if not os.environ.get("GEMINI_API_KEY"):
        sys.exit("GEMINI_API_KEY missing")
    work = Path(a.out).resolve()
    work.mkdir(parents=True, exist_ok=True)
    plan = json.loads((SYN / "plan" / "plan.json").read_text())
    base_pkg = work / "pkg-3.11.2"
    if not (base_pkg / "node_modules" / "nox-mem").exists():
        sh(["npm", "install", "--prefix", str(base_pkg), "nox-mem@3.11.2", "--no-audit", "--no-fund",
            "--loglevel=error"], dict(os.environ))
    arms = {
        "base": run_arm("base", base_pkg / "node_modules" / "nox-mem", {}, plan, work),
        "cand": run_arm("cand", Path(a.cand).resolve(), {}, plan, work),
        "cand-old": run_arm("cand-old", Path(a.cand).resolve(),
                            {"NOX_HYBRID_FTS_QUERY": "and", "NOX_QUERY_EXPANSION": "on"}, plan, work),
    }
    sc = {k: score(v, plan) for k, v in arms.items()}
    mean = {k: round(sum(v.values()) / len(v), 4) for k, v in sc.items()}
    cmp_ = boot(sc["cand"], sc["base"])
    report = {"rule": f"cand passes if mean(cand) >= mean(base) - {THRESHOLD}", "means": mean,
              "n_scored": {k: len(v) for k, v in sc.items()}, "cand_minus_base": cmp_,
              "cand_old_minus_base": boot(sc["cand-old"], sc["base"]),
              "pass": mean["cand"] >= mean["base"] - THRESHOLD,
              "versions": {k: v["version"] for k, v in arms.items()}, "per_query": sc}
    (work / "validation-report.json").write_text(json.dumps(report, indent=1))
    (work / "arms.json").write_text(json.dumps(arms))
    print(json.dumps({k: report[k] for k in ("means", "n_scored", "cand_minus_base", "cand_old_minus_base", "pass", "versions")}, indent=1))


if __name__ == "__main__":
    main()
