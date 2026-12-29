#!/usr/bin/env python3
"""Pilot of protocol v3 (§8.2) on development histories. Arms run one after the other, in rotating order.

usage: run_pilot.py --data DIR --pkg DIR --work DIR --out pilot.json [--budget USD]
Needs GEMINI_API_KEY and OPENAI_API_KEY in the environment. --work holds dataset text and stores; --out does not."""
import argparse
import hashlib
import json
import os
import platform
import subprocess
import sys
import time
from pathlib import Path

import common

HERE = common.HERE


def child_env(work: Path, keys) -> dict:
    env = {"PATH": os.environ["PATH"], "HOME": str(work / "home"), "MEM0_DIR": str(work / "mem0"),
           "MEM0_TELEMETRY": "False", "ANONYMIZED_TELEMETRY": "False",
           "FASTEMBED_CACHE_PATH": str(work.parent / "cache"), "HF_HOME": str(work.parent / "cache" / "hf")}
    env.update({k: os.environ[k] for k in keys})
    return env


def step(cmd, env, log: Path, out: Path) -> dict:
    t = time.time()
    with open(log, "w") as f:
        rc = subprocess.run(cmd, env=env, stdout=f, stderr=subprocess.STDOUT).returncode
    if rc:
        raise SystemExit(f"{cmd[1:4]} failed rc={rc}, see {log}")
    return {**json.loads(out.read_text()), "wall_s": round(time.time() - t, 2)}


def chars_per_token(docs: list) -> float:
    from google import genai
    client = genai.Client(api_key=os.environ["GEMINI_API_KEY"])
    text = "\n".join(docs)
    return len(text) / client.models.count_tokens(model="gemini-embedding-001", contents=text).total_tokens


def calls_of(run: dict) -> list:
    items = run.get("per_turn", []) + run.get("completion", []) + run.get("queries", [])
    return [c for x in items for c in x["calls"]]


def summarise(arm: str, ingest: dict, search: dict, cpt: float) -> dict:
    ic, sc = calls_of(ingest), calls_of(search)
    bad = lambda cs: sum(not 200 <= (c["status"] or 0) < 300 for c in cs)
    tally = lambda cs, kind: sum(c["kind"] == kind for c in cs)
    total = lambda cs, key: sum(c.get(key, 0) for c in cs)
    queries = {}
    for q in search["queries"]:
        queries[q["qkey"]] = {
            "ranked_turns": q["ranked_turns"], "scores": [r["score"] for r in q["results"]],
            "max_leg_score": {leg: max((r["legs"].get(leg, 0) for r in q["results"]), default=0)
                              for leg in ("dense", "lexical", "entity") if arm != "N" or leg != "entity"},
            "leg_states": q.get("leg_states"), "attempts": q["attempts"], "error": q["error"], "ms": q["ms"]}
    turns_ms = [t["ms"] for t in ingest["per_turn"]]
    return {
        "turns": ingest["turns"], "turns_processed": len(turns_ms), "store": ingest["store"],
        "write_errors": sum(bool(t["error"]) for t in ingest["per_turn"]),
        "turns_retried": sum(t.get("attempts", 1) > 1 for t in ingest["per_turn"]),
        "ingest": {"calls": len(ic), "llm_calls": tally(ic, "llm"), "embed_calls": tally(ic, "embed"),
                   "failed_calls": bad(ic), "llm_tokens_in": total([c for c in ic if c["kind"] == "llm"], "in"),
                   "llm_tokens_cached": total(ic, "cached"), "llm_tokens_out": total(ic, "out"),
                   "usd": round(sum(common.call_cost(c, cpt) for c in ic), 6),
                   "seconds": round(sum(turns_ms) / 1000 + sum(c["ms"] for c in ingest.get("completion", [])) / 1000, 2),
                   "provider_seconds": round(total(ic, "ms") / 1000, 2), "process_wall_s": ingest["wall_s"],
                   "warnings": ingest.get("warnings", {}), "other_hosts": ingest.get("other_hosts", {})},
        "search": {"calls": len(sc), "failed_calls": bad(sc),
                   "usd": round(sum(common.call_cost(c, cpt) for c in sc), 6), "queries": queries},
        "config": {**ingest["config"], **search["config"]},
    }


def project(histories: dict, planned: dict, ran=common.ARMS) -> dict:
    out = {}
    for arm in ran:
        rows = [h["arms"][arm] for h in histories.values()]
        n = sum(r["turns_processed"] for r in rows)
        usd = sum(r["ingest"]["usd"] for r in rows) / n
        sec = sum(r["ingest"]["seconds"] for r in rows) / n
        out[arm] = {"planned_turns": planned[arm], "usd_per_turn": usd, "seconds_per_turn": round(sec, 3),
                    "projected_usd": round(usd * planned[arm], 2),
                    "projected_hours_sequential": round(sec * planned[arm] / 3600, 1)}
    out["total_usd"] = round(sum(out[a]["projected_usd"] for a in ran), 2)
    out["arms_in_total"] = list(ran)
    out["total_hours_sequential"] = round(sum(out[a]["projected_hours_sequential"] for a in ran), 1)
    return out


def main():
    ap = argparse.ArgumentParser()
    for name in ("data", "pkg", "work", "out"):
        ap.add_argument(f"--{name}", required=True, type=Path)
    ap.add_argument("--budget", type=float, default=4.0)
    ap.add_argument("--ids", type=int, nargs="*", default=list(common.PILOT_IDS))
    ap.add_argument("--arms", nargs="*", choices=common.ARMS, default=list(common.ARMS))
    a = ap.parse_args()
    manifest = json.loads((HERE / "manifest.json").read_text())
    pilot = common.load_pilot(a.data, manifest, a.ids)
    work = a.work.resolve()
    work.mkdir(parents=True)  # a new directory per run: nothing is re-ingested
    (work / "home").mkdir()
    env_n = child_env(work, ["GEMINI_API_KEY"])
    env_m = child_env(work, ["GEMINI_API_KEY", "OPENAI_API_KEY"])
    spent, histories = 0.0, {}
    for k, (hid, (turns, question)) in enumerate(pilot.items()):
        base = work / f"h{hid}"
        base.mkdir()
        docs = [common.document(t) for t in turns]
        probe = common.probe_index(docs)
        (base / "turns.json").write_text(json.dumps(turns))
        (base / "docs.json").write_text(json.dumps(docs))
        (base / "queries.json").write_text(json.dumps([{"qkey": "question", "query": question},
                                                        {"qkey": "probe", "query": docs[probe]}]))
        cpt = chars_per_token(docs)
        order = [x for x in (common.ARMS[(k + j) % 3] for j in range(3)) if x in a.arms]
        arms = {}
        for arm in order:
            left = a.budget - spent
            if left <= 0:
                raise SystemExit(f"budget reached: {spent:.2f} USD")
            runs = []
            for cmd in ("ingest", "search"):
                out = base / f"{arm}-{cmd}.json"
                if arm == "N":
                    args = ["node", str(HERE / "nox_arm.mjs"), cmd, "--pkg", str(a.pkg)]
                    args += ["--docs", str(base / "docs.json")] if cmd == "ingest" else ["--queries", str(base / "queries.json")]
                    env = env_n
                else:
                    args = [sys.executable, str(HERE / "mem0_arm.py"), cmd, "--arm", arm]
                    args += (["--turns", str(base / "turns.json"), "--budget", str(left), "--chars-per-token", str(cpt)]
                             if cmd == "ingest" else ["--queries", str(base / "queries.json")])
                    env = env_m
                args += ["--store", str(base / f"store-{arm}"), "--out", str(out)]
                runs.append(step(args, env, base / f"{arm}-{cmd}.log", out))
            arms[arm] = summarise(arm, runs[0], runs[1], cpt)
            spent += arms[arm]["ingest"]["usd"] + arms[arm]["search"]["usd"]
            print(f"h{hid} {arm}: turns={len(turns)} store={arms[arm]['store']} usd={arms[arm]['ingest']['usd']:.4f} "
                  f"total={spent:.3f}", flush=True)
        histories[str(hid)] = {"turns": len(turns), "arm_order": order, "probe_turn": probe,
                               "chars_per_token": round(cpt, 3), "arms": arms}
    retained = {r["id"]: r["turns"] for r in manifest["retained"]}
    total = sum(retained.values())
    planned = {"N": total, "M0": total, "MN": sum(retained[i] for i in manifest["sample_ids"])}
    lock = a.pkg.resolve().parents[1] / "package-lock.json"
    package = json.loads(lock.read_text())["packages"]["node_modules/nox-mem"]
    result = {
        "study": "v3 pilot (development histories; scores exploratory)",
        "finished_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "code_sha256": {p: hashlib.sha256((HERE / p).read_bytes()).hexdigest()
                        for p in ("common.py", "meter.py", "mem0_arm.py", "nox_arm.mjs", "run_pilot.py")},
        "environment": {"python": platform.python_version(),
                        "node": subprocess.run(["node", "-v"], capture_output=True, text=True).stdout.strip(),
                        "nox_mem": {"version": package["version"], "integrity": package["integrity"],
                                    "lockfile_sha256": hashlib.sha256(lock.read_bytes()).hexdigest()}},
        "price_usd_per_token": common.PRICE,
        "spent_usd": round(spent, 4), "histories": histories, "projection": project(histories, planned, [x for x in common.ARMS if x in a.arms]),
    }
    a.out.write_text(json.dumps(result, indent=1, sort_keys=True) + "\n")
    print(json.dumps(result["projection"], indent=1))


if __name__ == "__main__":
    main()
