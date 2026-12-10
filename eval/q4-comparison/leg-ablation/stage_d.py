#!/usr/bin/env python3
"""Stage D orchestrator of the leg-ablation study (PROTOCOL.md §3, §4, §6). Runs on the research host.

  plan    --restore W --manifest TSV --out D
      Per question of the scorer table: the N-3.11.3 store, its unit count, the preserved snapshot's sha256
      from the restore manifest, and the scored valid attempt of the LME_S N-3.11.3 arm (its result.json
      holds the query vector). Vectors gate, part 1: one scored valid attempt, a finite 3,072-d vector.
  run     --out D --arms A,B --pkg3115 P --pkg3113 P [--workers N] [--questions K,K]
      One driver process per (question, arm), network blocked (`unshare -n`), environment built from
      scratch (PATH, HOME, the offline dummy key, the arm's NOX_*). Up to 3 attempts on a technical failure
      (LME_S §4); an integrity exit (2) is recorded and not retried.
  gates   --out D --restore W [--phase h0|all]
      Vectors (part 2), H0, T; with --phase all also G8, offline parity, NEG (+ store inventory), store
      identity, opportunities. Writes D/gates-<phase>.json; exit 1 if a stopping gate fails.
  export  --out D
      D/arms/<arm>.jsonl in the scorer's record format, for every executed arm and the offline arms.

Nothing written here carries chunk text or corpus content.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import math
import os
import sqlite3
import struct
import subprocess
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

HERE = Path(__file__).resolve().parent
DRIVER = HERE / "stage_d_arm.mjs"
DUMMY_KEY = "offline-replay-no-network"
ATTEMPTS = 3
TIMEOUT_S = 180
NEG_ENV = {"NOX_DISABLE_TYPE_BOOST": "1", "NOX_DISABLE_TIER_BOOST": "1", "NOX_DISABLE_SOURCE_TYPE_BOOST": "1",
           "NOX_DISABLE_SECTION_BOOST": "1", "NOX_DISABLE_RECENCY_BOOST": "1", "NOX_SALIENCE_MODE": "off"}
ARM_ENV = {
    "recon-3.11.3": {}, "A0-notrace": {}, "A0": {},
    "F1": {"NOX_FTS_CANDIDATES": "@n"},
    "D1": {"NOX_DEDUP_SKIP": "L1"}, "D2": {"NOX_DEDUP_SKIP": "L2"}, "D3": {"NOX_DEDUP_SKIP": "L3"},
    "D4": {"NOX_DEDUP_SKIP": "L4"}, "D-all": {"NOX_DEDUP_SKIP": "L1,L2,L3,L4"},
    "F1xD-all": {"NOX_FTS_CANDIDATES": "@n", "NOX_DEDUP_SKIP": "L1,L2,L3,L4"},
    "NEG": dict(NEG_ENV),
    "U1-hyb": {}, "U1-D4": {"NOX_DEDUP_SKIP": "L4"},
}
TRACED = {a for a in ARM_ENV if a not in ("recon-3.11.3", "A0-notrace")}
PACKAGE_ARMS = ("A0", "F1", "D1", "D2", "D3", "D4", "D-all", "F1xD-all", "NEG")
OFFLINE_ARMS = ("L-sem", "L-fts", "L-sem-p", "L-fts-p", "L-raw", "R-w2", "R-k10")
WORK_MARK = "/w-full/"


def vector_sha256(qv: list) -> str:
    """sha256 of the vector as float64 little-endian bytes (same in stage_d_arm.mjs)."""
    return hashlib.sha256(struct.pack(f"<{len(qv)}d", *qv)).hexdigest()


def jdump(path: Path, obj) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_text(json.dumps(obj, sort_keys=True, indent=1) + "\n")
    tmp.replace(path)


def load_jsonl(p: Path) -> list[dict]:
    return [json.loads(x) for x in Path(p).read_text().splitlines() if x.strip()]


def remap(path: str, restore: Path) -> Path:
    i = path.find(WORK_MARK)
    if i < 0:
        raise SystemExit(f"attempt dir outside a w-full tree: {path}")
    return Path(restore) / path[i + len(WORK_MARK):]


# --- plan ------------------------------------------------------------------------------------------------

def cmd_plan(a) -> int:
    restore = Path(a.restore)
    table = load_jsonl(restore / "input" / "scorer-table.jsonl")
    manifest = {}
    for line in Path(a.manifest).read_text().splitlines():
        parts = line.split("\t")
        manifest[parts[2]] = parts[0]
    plan, errors = {}, []
    for t in sorted(table, key=lambda r: r["question_id"]):
        sk = t["store_key"]
        st = json.loads((restore / "state" / "N-3.11.3" / f"{sk}.json").read_text())
        store = restore / "stores" / "nox" / sk
        rep = json.loads((store / "ingest-report.json").read_text())
        snap_rel = f"w-full/stores/nox/{sk}/snapshot.db"
        e = []
        if st["state"] != "valid":
            e.append(f"N-3.11.3 state {st['state']}")
        att = st["attempts"][st["scored_attempt"] - 1] if st["state"] == "valid" else None
        res_path = remap(att["dir"], restore) / "result.json" if att else None
        vec_sha = None
        if res_path:
            r = json.loads(res_path.read_text())
            qv = r.get("query_vector")
            if r.get("state") != "valid" or r.get("canary") is not None:
                e.append("scored attempt not a valid non-canary search")
            if not (isinstance(qv, list) and len(qv) == 3072 and all(isinstance(x, (int, float)) and math.isfinite(x) for x in qv)):
                e.append("query_vector missing, not finite or not 3,072-d")
            else:
                vec_sha = vector_sha256(qv)
            embeds = [c for c in r.get("provider_calls", []) if c.get("kind") == "embed"]
            if len({c.get("req_chars") for c in embeds}) != 1:
                e.append(f"historical embed calls ambiguous: {len(embeds)}")
        if snap_rel not in manifest:
            e.append("snapshot not in the restore manifest")
        plan[sk] = {"store": str(store), "n_units": rep["chunks"], "snapshot_sha256": manifest.get(snap_rel),
                    "scored_attempt": st.get("scored_attempt"), "historical_result": str(res_path) if res_path else None,
                    "query_vector_sha256": vec_sha, "errors": e}
        if e:
            errors.append((sk, e))
    out = Path(a.out).resolve()
    jdump(out / "plan.json", plan)
    res = {"questions": len(plan), "vectors_part1_ok": not errors, "errors": errors[:20]}
    jdump(out / "gate-vectors-part1.json", res)
    print(json.dumps(res))
    return 0 if not errors else 1


# --- run -------------------------------------------------------------------------------------------------

def arm_env(arm: str, att_dir: Path, n_units: int) -> dict:
    env = {"PATH": os.environ.get("PATH", "/usr/bin:/bin"), "HOME": "/root", "LANG": "C.UTF-8", "GEMINI_API_KEY": DUMMY_KEY}
    for k, v in ARM_ENV[arm].items():
        env[k] = str(n_units) if v == "@n" else v
    if arm in TRACED:
        env["NOX_SEARCH_TRACE"] = str(att_dir / "trace.jsonl")
    return env


def run_one(out: Path, arm: str, sk: str, p: dict, pkgs: dict, node: str, recon: Path | None = None) -> dict:
    sdir = out / "state" / arm
    sfile = sdir / f"{sk}.json"
    if sfile.exists():
        st = json.loads(sfile.read_text())
        if st["state"] in ("valid", "technical_failure", "integrity"):
            return st
    attempts = []
    st = {"state": "technical_failure", "attempts": attempts}
    for i in range(1, ATTEMPTS + 1):
        att = out / "attempts" / arm / sk / f"att{i}"
        if att.exists():
            for f in att.iterdir():
                f.unlink()
            att.rmdir()
        cmd = ["unshare", "-n", node, str(DRIVER), "search", "--pkg", pkgs["3.11.3" if arm == "recon-3.11.3" else "3.11.5"],
               "--store", p["store"], "--out", str(att), "--arm", arm, "--vector-from", p["historical_result"],
               "--snapshot-sha256", p["snapshot_sha256"], "--n-units", str(p["n_units"])]
        if arm != "recon-3.11.3":
            rst = json.loads(((recon or out) / "state" / "recon-3.11.3" / f"{sk}.json").read_text())
            if rst["state"] != "valid":
                st = {"state": "not_executed", "reason": "no valid 3.11.3 reconstruction", "attempts": attempts}
                break
            cmd += ["--expect-request", str(Path(rst["dir"]) / "request.json")]
        t0 = time.time()
        try:
            r = subprocess.run(cmd, env=arm_env(arm, att, p["n_units"]), capture_output=True, text=True, timeout=TIMEOUT_S)
            code, err = r.returncode, r.stderr[-600:]
        except subprocess.TimeoutExpired:
            code, err = -9, "timeout"
        attempts.append({"attempt": i, "exit": code, "seconds": round(time.time() - t0, 2), "dir": str(att),
                         "stderr_tail": err if code not in (0,) else ""})
        if code == 0:
            st = {"state": "valid", "scored_attempt": i, "dir": str(att), "attempts": attempts}
            break
        if code == 2:
            st = {"state": "integrity", "dir": str(att), "attempts": attempts}
            break
        time.sleep(1)
    jdump(sfile, st)
    return st


def cmd_run(a) -> int:
    out = Path(a.out).resolve()
    plan = json.loads((Path(a.plan) if a.plan else out / "plan.json").read_text())
    keys = a.questions.split(",") if a.questions else list(plan)
    recon = Path(a.recon_from).resolve() if a.recon_from else None
    pkgs = {"3.11.5": a.pkg3115, "3.11.3": a.pkg3113}
    arms = a.arms.split(",")
    t0 = time.time()
    summary = {}
    for arm in arms:
        if arm not in ARM_ENV:
            raise SystemExit(f"unknown arm {arm}")
        with ThreadPoolExecutor(max_workers=a.workers) as ex:
            res = list(ex.map(lambda sk: run_one(out, arm, sk, plan[sk], pkgs, a.node, recon), keys))
        counts = {}
        for r in res:
            counts[r["state"]] = counts.get(r["state"], 0) + 1
        summary[arm] = counts
        print(json.dumps({"arm": arm, "counts": counts, "elapsed_s": round(time.time() - t0, 1)}), flush=True)
    jdump(out / f"run-summary-{int(time.time())}.json", summary)
    return 0


# --- gates -----------------------------------------------------------------------------------------------

def result_of(out: Path, arm: str, sk: str) -> tuple[dict, dict | None]:
    f = out / "state" / arm / f"{sk}.json"
    if not f.exists():
        return {"state": "not_executed"}, None
    st = json.loads(f.read_text())
    d = st.get("dir")
    res = json.loads((Path(d) / "result.json").read_text()) if d and (Path(d) / "result.json").exists() else None
    return st, res


def unit_key(units: list[dict]) -> list:
    return [[u["unit_id"], u["session_key"], u["score"], u["match_type"]] for u in units]


def store_inventory(snapshot: str) -> dict:
    con = sqlite3.connect(f"file:{snapshot}?mode=ro&immutable=1", uri=True)
    try:
        row = con.execute("""SELECT count(*), sum(chunk_type != 'other'), sum(source_date IS NOT NULL),
                             sum(section IS NOT NULL), sum(section_boost IS NOT NULL), sum(source_type IS NOT NULL)
                             FROM chunks""").fetchone()
    finally:
        con.close()
    return dict(zip(["chunks", "type_not_other", "source_date_set", "section_set", "section_boost_set", "source_type_set"],
                    [int(x or 0) for x in row]))


def cmd_gates(a) -> int:
    out = Path(a.out).resolve()
    plan = json.loads((out / "plan.json").read_text())
    restore = Path(a.restore)
    g: dict = {}
    # Vectors part 2: one request per search, equal to the 3.11.3 reconstruction, req_chars equal to the
    # historical record, KNN parameter equal to the historical one (checked in the driver; exit 2 otherwise).
    vec_fail, h0_fail, t_fail, recon_fail = [], [], [], []
    for sk, p in plan.items():
        hist = json.loads(Path(p["historical_result"]).read_text())
        rst, rres = result_of(out, "recon-3.11.3", sk)
        nst, nres = result_of(out, "A0-notrace", sk)
        tst, tres = result_of(out, "A0", sk)
        for name, st, res in (("recon", rst, rres), ("A0-notrace", nst, nres), ("A0", tst, tres)):
            if st["state"] != "valid" or res is None or res.get("vector_errors"):
                vec_fail.append((sk, name, st["state"]))
            elif res["vectors"]["vector_sha256"] != p["query_vector_sha256"]:
                vec_fail.append((sk, name, "vector sha differs"))
        if rres and rres.get("state") == "valid" and unit_key(rres["units"]) != unit_key(hist["units"]):
            recon_fail.append(sk)
        if not (nres and nres.get("state") == "valid" and unit_key(nres["units"]) == unit_key(hist["units"])):
            h0_fail.append(sk)
        if not (nres and tres and tres.get("state") == "valid" and unit_key(tres["units"]) == unit_key(nres["units"])):
            t_fail.append(sk)
    n = len(plan)
    g["vectors"] = {"pass": not vec_fail, "n": n, "failures": vec_fail[:20], "n_failures": len(vec_fail)}
    g["recon_3113_equals_lme_s"] = {"n_equal": n - len(recon_fail), "n": n, "different": recon_fail[:20]}
    g["H0"] = {"pass": not h0_fail, "n_equal": n - len(h0_fail), "n": n, "different": h0_fail[:20]}
    g["T"] = {"pass": not t_fail, "n_equal": n - len(t_fail), "n": n, "different": t_fail[:20]}
    stop = not (g["vectors"]["pass"] and g["H0"]["pass"] and g["T"]["pass"])
    if a.phase == "all" and not stop:
        g.update(gates_all(out, plan))
        stop = stop or not g["NEG"]["pass"] or not g["store_identity"]["pass"]
    g["stop"] = stop
    jdump(out / f"gates-{a.phase}.json", g)
    print(json.dumps({k: (v.get("pass") if isinstance(v, dict) else v) for k, v in g.items()}))
    return 1 if stop else 0


def gates_all(out: Path, plan: dict) -> dict:
    g = {}
    # G8 / states per package arm
    states = {}
    for arm in PACKAGE_ARMS:
        c = {}
        for sk in plan:
            st, res = result_of(out, arm, sk)
            s = st["state"]
            c[s] = c.get(s, 0) + 1
        states[arm] = c
    g["package_arm_states"] = states
    # store identity: every executed attempt passed the snapshot hash and G6 (an integrity exit otherwise)
    integ = {arm: c.get("integrity", 0) for arm, c in states.items()}
    g["store_identity"] = {"pass": all(v == 0 for v in integ.values()), "integrity_exits": integ}
    # offline parity
    par_fail, offline_states, opp = [], {a: {} for a in OFFLINE_ARMS}, []
    for sk in plan:
        st, res = result_of(out, "A0", sk)
        off = None
        if st["state"] == "valid":
            f = Path(st["dir"]) / "offline.json"
            off = json.loads(f.read_text()) if f.exists() else None
        if off is None or unit_key(off["arms"]["A0-recomputed"]) != unit_key(res["units"]):
            par_fail.append(sk)
        if off:
            opp.append({"store_key": sk, **off["opportunities"]["f1"],
                        "dedupe_drops": {k: len(v) for k, v in off["opportunities"]["dedupe_layer_drops"].items()},
                        "fusion_collisions": off["opportunities"]["fusion_collisions"],
                        "l_raw": off["l_raw"], "l_raw_valid": off["l_raw_valid"]})
    g["offline_parity"] = {"pass": not par_fail, "n_equal": len(plan) - len(par_fail), "n": len(plan), "different": par_fail[:20]}
    # NEG + inventory
    inv_bad, neg_diff = [], []
    for sk, p in plan.items():
        inv = store_inventory(str(Path(p["store"]) / "snapshot.db"))
        if any(inv[k] for k in inv if k != "chunks"):
            inv_bad.append((sk, inv))
        _, a0 = result_of(out, "A0", sk)
        _, ng = result_of(out, "NEG", sk)
        if not (a0 and ng and ng.get("state") == "valid" and unit_key(ng["units"]) == unit_key(a0["units"])):
            neg_diff.append(sk)
    g["NEG"] = {"pass": not inv_bad and not neg_diff, "inventory_ok": not inv_bad, "inventory_failures": inv_bad[:5],
                "n_equal": len(plan) - len(neg_diff), "n": len(plan), "different": neg_diff[:20]}
    # opportunities (reported, not gates)
    f1_opp = sum(1 for o in opp if o.get("opportunity"))
    ties = sum(1 for o in opp if o.get("boundary_tie"))
    drops = {L: {"questions_with_drops": sum(1 for o in opp if o["dedupe_drops"].get(L, 0) > 0),
                 "ids_dropped": sum(o["dedupe_drops"].get(L, 0) for o in opp)} for L in ("L1", "L2", "L3", "L4")}
    lraw_ok = sum(1 for o in opp if o["l_raw_valid"])
    g["opportunities"] = {"n": len(opp), "f1_opportunity": f1_opp, "f1_boundary_tie": ties, "dedupe": drops,
                          "fusion_collisions_questions": sum(1 for o in opp if o["fusion_collisions"] > 0),
                          "l_raw_valid": lraw_ok,
                          "l_raw_max_abs_diff_vs_knn": max((o["l_raw"]["max_abs_diff_vs_knn"] for o in opp), default=None)}
    jdump(out / "opportunities-per-question.json", opp)
    return g


# --- export ----------------------------------------------------------------------------------------------

def cmd_export(a) -> int:
    out = Path(a.out).resolve()
    plan = json.loads((out / "plan.json").read_text())
    arms_dir = out / "arms"
    arms_dir.mkdir(parents=True, exist_ok=True)
    recs: dict[str, list[dict]] = {}
    for arm in ("A0-notrace",) + PACKAGE_ARMS:
        if not (out / "state" / arm).exists():
            continue
        rows = []
        for sk in plan:
            st, res = result_of(out, arm, sk)
            s = st["state"]
            if s == "integrity":
                s = "technical_failure"
            r = {"store_key": sk, "state": s, "units": res["units"] if s == "valid" and res else [],
                 "attempts": len(st.get("attempts", [])), "legs": res.get("legs") if res else None}
            rows.append(r)
        recs[arm] = rows
    # offline arms inherit A0's state (leg state `inherited`, valid only if the source trace is)
    for oa in OFFLINE_ARMS:
        rows = []
        for sk in plan:
            st, res = result_of(out, "A0", sk)
            off = None
            if st["state"] == "valid":
                f = Path(st["dir"]) / "offline.json"
                off = json.loads(f.read_text()) if f.exists() else None
            if off is None:
                rows.append({"store_key": sk, "state": "not_executed" if st["state"] == "not_executed" else "technical_failure", "units": []})
            elif off["arms"].get(oa) is None:
                rows.append({"store_key": sk, "state": "technical_failure", "units": [], "reason": "L-raw coverage"})
            else:
                rows.append({"store_key": sk, "state": "valid", "units": off["arms"][oa], "legs": {"source": "inherited"}})
        recs[oa] = rows
    for arm, rows in recs.items():
        with open(arms_dir / f"{arm}.jsonl", "w") as f:
            for r in rows:
                f.write(json.dumps(r, sort_keys=True) + "\n")
    print(json.dumps({arm: len(r) for arm, r in recs.items()}))
    return 0


def cmd_u1plan(a) -> int:
    """Plan for U1 searches: the U1 store, its unit count and snapshot hash from its own ingest report, the
    same historical attempt (query vector) as N-3.11.3."""
    main_plan = json.loads(Path(a.main_plan).read_text())
    u1 = Path(a.u1).resolve()
    plan = {}
    for st in sorted((u1 / "ingest-state").glob("*.json")):
        s = json.loads(st.read_text())
        if s["state"] != "valid":
            continue
        sk = s["store_key"]
        rep = json.loads((u1 / "stores" / sk / "ingest-report.json").read_text())
        plan[sk] = {**main_plan[sk], "store": str(u1 / "stores" / sk), "n_units": rep["chunks"],
                    "snapshot_sha256": rep["snapshot_sha256"]}
    out = Path(a.out).resolve()
    jdump(out / "plan.json", plan)
    print(json.dumps({"u1_plan_questions": len(plan)}))
    return 0


# --- U1-raw offline (amendment 1b), parity gate, U1 export ------------------------------------------------

def u1raw_one(out: Path, sk: str, p: dict, pkg: str, node: str) -> dict:
    sfile = out / "u1raw" / "state" / f"{sk}.json"
    if sfile.exists():
        st = json.loads(sfile.read_text())
        if st["state"] in ("valid", "technical_failure", "integrity"):
            return st
    attempts, st = [], {"state": "technical_failure", "attempts": []}
    env = {"PATH": os.environ.get("PATH", "/usr/bin:/bin"), "HOME": "/root", "LANG": "C.UTF-8", "GEMINI_API_KEY": DUMMY_KEY}
    for i in range(1, ATTEMPTS + 1):
        att = out / "u1raw" / "attempts" / sk / f"att{i}"
        if att.exists():
            for f in att.iterdir():
                f.unlink()
            att.rmdir()
        cmd = ["unshare", "-n", node, str(DRIVER), "u1-raw", "--pkg", pkg, "--store", p["store"], "--out", str(att),
               "--vector-from", p["historical_result"], "--vector-sha256", p["query_vector_sha256"],
               "--snapshot-sha256", p["snapshot_sha256"], "--n-units", str(p["n_units"])]
        try:
            r = subprocess.run(cmd, env=env, capture_output=True, text=True, timeout=TIMEOUT_S)
            code, err = r.returncode, r.stderr[-600:]
        except subprocess.TimeoutExpired:
            code, err = -9, "timeout"
        attempts.append({"attempt": i, "exit": code, "dir": str(att), "stderr_tail": err if code != 0 else ""})
        if code == 0:
            st = {"state": "valid", "scored_attempt": i, "dir": str(att), "attempts": attempts}
            break
        if code in (2, 4):  # integrity / deterministic scan failure: retrying cannot change it
            st = {"state": "integrity" if code == 2 else "technical_failure", "dir": str(att), "attempts": attempts}
            break
        time.sleep(1)
    else:
        st = {"state": "technical_failure", "attempts": attempts}
    jdump(sfile, st)
    return st


def cmd_u1raw(a) -> int:
    out = Path(a.out).resolve()
    plan = json.loads((out / "plan.json").read_text())
    keys = a.questions.split(",") if a.questions else list(plan)
    with ThreadPoolExecutor(max_workers=a.workers) as ex:
        res = list(ex.map(lambda sk: u1raw_one(out, sk, plan[sk], a.pkg3115, a.node), keys))
    counts: dict = {}
    for r in res:
        counts[r["state"]] = counts.get(r["state"], 0) + 1
    print(json.dumps({"arm": "U1-raw", "counts": counts}))
    return 0


def u1raw_units(out: Path, sk: str) -> list | None:
    f = out / "u1raw" / "state" / f"{sk}.json"
    if not f.exists():
        return None
    st = json.loads(f.read_text())
    if st["state"] != "valid":
        return None
    r = json.loads((Path(st["dir"]) / "u1raw.json").read_text())
    return r["units"] if r.get("valid") else None


def parity_compare(offline_units, raw_units) -> bool:
    """The in-process U1-raw list (offline.json, L-raw of the U1-hyb search) and the offline recomputation must be
    the same JSON: ids, order, sessions, distances to the last digit, match type."""
    return json.dumps(offline_units, sort_keys=True) == json.dumps(raw_units, sort_keys=True)


def cmd_u1parity(a) -> int:
    out = Path(a.out).resolve()
    plan = json.loads((out / "plan.json").read_text())
    compared, identical, diffs, no_offline, raw_states = 0, 0, [], 0, {}
    for sk in plan:
        raw = u1raw_units(out, sk)
        raw_states["valid" if raw is not None else "not_valid"] = raw_states.get("valid" if raw is not None else "not_valid", 0) + 1
        st, _ = result_of(out, "U1-hyb", sk)
        off = None
        if st["state"] == "valid":
            f = Path(st["dir"]) / "offline.json"
            off = json.loads(f.read_text()) if f.exists() else None
        if off is None:
            no_offline += 1
            continue
        compared += 1
        if raw is not None and parity_compare(off["arms"].get("L-raw"), raw):
            identical += 1
        else:
            diffs.append(sk)
    res = {"compared": compared, "identical": identical, "without_offline_json": no_offline, "u1raw_states": raw_states,
           "differences": diffs, "pass": bool(compared) and identical == compared and raw_states.get("not_valid", 0) == 0}
    jdump(out / "u1raw" / "parity.json", res)
    print(json.dumps(res))
    return 0 if res["pass"] else 1


def u1_records(out: Path, plan: dict) -> dict[str, list[dict]]:
    """U1-hyb and U1-D4 as exported by `cmd_export`; U1-sem inherits U1-hyb's state (amendment 1a); U1-raw has its
    own state (amendment 1b)."""
    recs: dict[str, list[dict]] = {}
    for arm in ("U1-hyb", "U1-D4"):
        rows = []
        for sk in plan:
            st, res = result_of(out, arm, sk)
            s = "technical_failure" if st["state"] == "integrity" else st["state"]
            rows.append({"store_key": sk, "state": s, "units": res["units"] if s == "valid" and res else [],
                         "attempts": len(st.get("attempts", [])), "legs": res.get("legs") if res else None})
        recs[arm] = rows
    rows = []
    for sk in plan:
        st, _ = result_of(out, "U1-hyb", sk)
        off = None
        if st["state"] == "valid" and (Path(st["dir"]) / "offline.json").exists():
            off = json.loads((Path(st["dir"]) / "offline.json").read_text())
        if off is None:
            rows.append({"store_key": sk, "state": "not_executed" if st["state"] == "not_executed" else "technical_failure", "units": []})
        else:
            rows.append({"store_key": sk, "state": "valid", "units": off["arms"]["L-sem"], "legs": {"source": "inherited"}})
    recs["U1-sem"] = rows
    rows = []
    for sk in plan:
        u = u1raw_units(out, sk)
        rows.append({"store_key": sk, "state": "valid", "units": u} if u is not None else
                    {"store_key": sk, "state": "technical_failure", "units": []})
    recs["U1-raw"] = rows
    return recs


def cmd_u1export(a) -> int:
    out = Path(a.out).resolve()
    par = json.loads((out / "u1raw" / "parity.json").read_text())
    if not par.get("pass"):
        print("U1-raw parity gate has not passed; nothing exported", file=sys.stderr)
        return 1
    plan = json.loads((out / "plan.json").read_text())
    recs = u1_records(out, plan)
    (out / "arms").mkdir(parents=True, exist_ok=True)
    for arm, rows in recs.items():
        with open(out / "arms" / f"{arm}.jsonl", "w") as f:
            for r in rows:
                f.write(json.dumps(r, sort_keys=True) + "\n")
    print(json.dumps({arm: len(r) for arm, r in recs.items()}))
    return 0


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("plan"); p.add_argument("--restore", required=True); p.add_argument("--manifest", required=True); p.add_argument("--out", required=True)
    p = sub.add_parser("run"); p.add_argument("--out", required=True); p.add_argument("--arms", required=True)
    p.add_argument("--pkg3115", required=True); p.add_argument("--pkg3113", required=True); p.add_argument("--workers", type=int, default=6)
    p.add_argument("--questions"); p.add_argument("--node", default="node")
    p.add_argument("--plan", help="plan file (default <out>/plan.json)"); p.add_argument("--recon-from", help="work dir holding the recon-3.11.3 states")
    p = sub.add_parser("u1plan"); p.add_argument("--out", required=True); p.add_argument("--main-plan", required=True); p.add_argument("--u1", required=True)
    p = sub.add_parser("gates"); p.add_argument("--out", required=True); p.add_argument("--restore", required=True); p.add_argument("--phase", default="h0", choices=["h0", "all"])
    p = sub.add_parser("export"); p.add_argument("--out", required=True)
    p = sub.add_parser("u1raw"); p.add_argument("--out", required=True); p.add_argument("--pkg3115", required=True)
    p.add_argument("--workers", type=int, default=6); p.add_argument("--questions"); p.add_argument("--node", default="node")
    p = sub.add_parser("u1parity"); p.add_argument("--out", required=True)
    p = sub.add_parser("u1export"); p.add_argument("--out", required=True)
    a = ap.parse_args(argv)
    return {"plan": cmd_plan, "run": cmd_run, "gates": cmd_gates, "export": cmd_export, "u1plan": cmd_u1plan,
            "u1raw": cmd_u1raw, "u1parity": cmd_u1parity, "u1export": cmd_u1export}[a.cmd](a)


if __name__ == "__main__":
    sys.exit(main())
