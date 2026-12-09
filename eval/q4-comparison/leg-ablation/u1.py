#!/usr/bin/env python3
"""U1 (one file per turn) of the leg-ablation study: store writer, ingest runner, gates, smoke projection
(PROTOCOL.md §4 unit arms, §6 G5 / U-unit / U ingest, §7). Runs on the research host.

  prepare --arm-input arm-input.jsonl --out D --store-key K [...]
      Writes D/stores/<K>/: ws/corpus/<turn key>.md (line 1 the session's `[date=…]` line, line 2
      `<role>: <turn text>` with the LME_S one-line rendering), question.json (store key, query, file order,
      session keys) and turn-map.json OUTSIDE ws (turn key -> session key, turn index, role, content sha256).
      The turn key is opaque: the first 12 hex digits of sha256("<store key>:<session key>:<turn index>").
  ingest  --out D --pkg P --ledger L [--workers N] [--store-key K ...]
      `stage_d_arm.mjs ingest-u1` per store, with the provider key from this process's environment (never a
      file), LME_LEDGER=L. A G3 shortfall (exit 3) rebuilds the store once (LME_S §4).
  gates   --out D --arm-input arm-input.jsonl
      U-unit (chunks per turn file 0 / 1 / 2+ per question), G5 (bijection turn files <-> input turns, role
      and content hash, every chunk to exactly one file; the swap fixture must fail), U ingest (G1, G3, G4,
      finite vectors, from the ingest reports).
  project --out D --ledger L --full-turns N --full-questions Q
      Smoke measurements and the projection for the full ingest (money and time).

Chunk text and corpus content stay on the host; the JSON written for the repository carries counts only.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import sqlite3
import subprocess
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "lme-s"))
from build_input import _one_line  # noqa: E402  (the LME_S one-line rendering of a turn)

DRIVER = HERE / "stage_d_arm.mjs"


def turn_key(store_key: str, session_key: str, turn_index: int) -> str:
    return hashlib.sha256(f"{store_key}:{session_key}:{turn_index}".encode()).hexdigest()[:12]


def turn_text(session: dict, turn: dict) -> str:
    """The U1 serialization (§4): line 1 the session's date line, line 2 `<role>: <turn text>`."""
    return f"[date={session['date']}]\n{turn['role']}: {_one_line(turn['content'])}\n"


def expected_turns(rec: dict) -> dict[tuple[str, int], dict]:
    """(session key, turn index) -> role and content sha256, from the blind arm input."""
    out = {}
    for s in rec["sessions"]:
        for i, t in enumerate(s["turns"]):
            out[(s["key"], i)] = {"role": t["role"], "text_sha256": hashlib.sha256(turn_text(s, t).encode()).hexdigest()}
    return out


def write_store(rec: dict, out: Path) -> Path:
    sk = rec["store_key"]
    d = out / "stores" / sk
    corpus = d / "ws" / "corpus"
    if d.exists() and any(d.iterdir()):
        raise SystemExit(f"refusing to write into a non-empty store dir: {d}")
    corpus.mkdir(parents=True)
    order, files = [], {}
    for s in rec["sessions"]:
        for i, t in enumerate(s["turns"]):
            k = turn_key(sk, s["key"], i)
            if k in files:
                raise SystemExit(f"turn key collision in {sk}")
            text = turn_text(s, t)
            (corpus / f"{k}.md").write_text(text, encoding="utf-8")
            files[k] = {"session_key": s["key"], "turn_index": i, "role": t["role"],
                        "text_sha256": hashlib.sha256(text.encode()).hexdigest()}
            order.append(k)
    q = {"store_key": sk, "query": rec["query"], "order": order, "sessions": [s["key"] for s in rec["sessions"]],
         "n_files": len(order)}
    (d / "question.json").write_text(json.dumps(q, sort_keys=True, ensure_ascii=False, indent=1) + "\n")
    (d / "turn-map.json").write_text(json.dumps({"store_key": sk, "files": files}, sort_keys=True, indent=1) + "\n")
    return d


def read_arm_input(path: Path, keys: set[str] | None = None) -> dict[str, dict]:
    out = {}
    with open(path, encoding="utf-8") as f:
        for line in f:
            r = json.loads(line)
            if keys is None or r["store_key"] in keys:
                out[r["store_key"]] = r
    return out


def cmd_prepare(a) -> int:
    recs = read_arm_input(Path(a.arm_input), set(a.store_key))
    missing = set(a.store_key) - set(recs)
    if missing:
        raise SystemExit(f"store keys not in the arm input: {sorted(missing)}")
    for sk in a.store_key:
        write_store(recs[sk], Path(a.out))
    print(json.dumps({"stores": len(a.store_key)}))
    return 0


# --- ingest ----------------------------------------------------------------------------------------------

def ingest_one(out: Path, sk: str, pkg: str, ledger: str, node: str, arm_input: Path) -> dict:
    d = out / "stores" / sk
    log = out / "ingest-state" / f"{sk}.json"
    if log.exists():
        return json.loads(log.read_text())
    env = {"PATH": os.environ.get("PATH", "/usr/bin:/bin"), "HOME": "/root", "LANG": "C.UTF-8",
           "GEMINI_API_KEY": os.environ.get("GEMINI_API_KEY", ""), "LME_LEDGER": ledger, "LME_PHASE": os.environ.get("LME_PHASE", "u1-smoke")}
    attempts = []
    state = "technical_failure"
    for i in (1, 2):
        t0 = time.time()
        r = subprocess.run([node, str(DRIVER), "ingest-u1", "--pkg", pkg, "--store", str(d)], env=env,
                           capture_output=True, text=True, timeout=7200)
        rep = d / "ingest-report.json"
        attempts.append({"attempt": i, "exit": r.returncode, "seconds": round(time.time() - t0, 1),
                         "stderr_tail": r.stderr[-400:] if r.returncode else "",
                         "measure": json.loads(rep.read_text())["measure"] if rep.exists() else None})
        if r.returncode == 0:
            state = "valid"
            break
        if r.returncode != 3 or i == 2:
            state = "integrity" if r.returncode == 2 else "technical_failure"
            break
        # G3 shortfall: rebuild the store once
        keep = d.parent / f"{sk}.g3-attempt{i}"
        d.rename(keep)
        write_store(read_arm_input(arm_input, {sk})[sk], out)
    st = {"store_key": sk, "state": state, "attempts": attempts}
    log.parent.mkdir(parents=True, exist_ok=True)
    log.write_text(json.dumps(st, indent=1) + "\n")
    return st


def cmd_ingest(a) -> int:
    if not os.environ.get("GEMINI_API_KEY"):
        raise SystemExit("GEMINI_API_KEY is not in this process's environment")
    out = Path(a.out).resolve()
    keys = a.store_key or sorted(p.name for p in (out / "stores").iterdir() if p.is_dir() and "." not in p.name)
    t0 = time.time()
    with ThreadPoolExecutor(max_workers=a.workers) as ex:
        res = list(ex.map(lambda sk: ingest_one(out, sk, a.pkg, a.ledger, a.node, Path(a.arm_input)), keys))
    summary = {"stores": len(res), "states": {}, "wall_s": round(time.time() - t0, 1), "workers": a.workers}
    for r in res:
        summary["states"][r["state"]] = summary["states"].get(r["state"], 0) + 1
    (out / "ingest-summary.json").write_text(json.dumps(summary, indent=1) + "\n")
    print(json.dumps(summary))
    return 0 if summary["states"].get("valid", 0) == len(res) else 1


# --- gates -----------------------------------------------------------------------------------------------

def g5_check(turn_map: dict, expected: dict[tuple[str, int], dict], corpus: Path | None,
             chunk_files: list[str] | None) -> list[str]:
    """G5 for U1. Bijection between turn files and the input's (session key, turn index), each checked on
    role and content hash (against the file on disk when `corpus` is given, else against the map); every
    chunk's source_file resolves to exactly one turn file of the map."""
    errs = []
    files = turn_map["files"]
    seen_pairs = {}
    for k, v in files.items():
        pair = (v["session_key"], v["turn_index"])
        if pair in seen_pairs:
            errs.append(f"turn {pair} mapped by two files")
        seen_pairs[pair] = k
        exp = expected.get(pair)
        if exp is None:
            errs.append(f"file {k} maps to a turn outside the input")
            continue
        if v["role"] != exp["role"]:
            errs.append(f"file {k}: role {v['role']} != {exp['role']}")
        sha = hashlib.sha256((corpus / f"{k}.md").read_bytes()).hexdigest() if corpus is not None else v["text_sha256"]
        if sha != exp["text_sha256"]:
            errs.append(f"file {k}: content hash differs from the input turn")
    missing = set(expected) - set(seen_pairs)
    if missing:
        errs.append(f"{len(missing)} input turns without a file")
    if chunk_files is not None:
        for sf in chunk_files:
            name = sf.removeprefix("corpus/").removesuffix(".md")
            if not sf.startswith("corpus/") or name not in files:
                errs.append(f"chunk source {sf} is not a turn file")
    return errs


def swap_fixture(turn_map: dict) -> dict:
    """The map with two sessions swapped (every turn of session A points at session B and vice versa)."""
    sessions = sorted({v["session_key"] for v in turn_map["files"].values()})
    a, b = sessions[0], sessions[1]
    files = {}
    for k, v in turn_map["files"].items():
        w = dict(v)
        if v["session_key"] == a:
            w["session_key"] = b
        elif v["session_key"] == b:
            w["session_key"] = a
        files[k] = w
    return {**turn_map, "files": files}


def cmd_gates(a) -> int:
    out = Path(a.out).resolve()
    stores = sorted(p for p in (out / "stores").iterdir() if p.is_dir() and "." not in p.name)
    recs = read_arm_input(Path(a.arm_input), {p.name for p in stores})
    res = {"questions": len(stores), "per_question": {}, "g5_pass": True, "swap_fixture_detected": True,
           "u_ingest_pass": True}
    agg = {"files": 0, "zero": 0, "one": 0, "two_plus": 0, "chunks": 0}
    conforming = []
    for d in stores:
        sk = d.name
        tm = json.loads((d / "turn-map.json").read_text())
        exp = expected_turns(recs[sk])
        rep_f = d / "ingest-report.json"
        rep = json.loads(rep_f.read_text()) if rep_f.exists() else None
        chunk_files = None
        if (d / "snapshot.db").exists():
            con = sqlite3.connect(f"file:{d / 'snapshot.db'}?mode=ro&immutable=1", uri=True)
            chunk_files = [r[0] for r in con.execute("SELECT source_file FROM chunks")]
            con.close()
        errs = g5_check(tm, exp, d / "ws" / "corpus", chunk_files)
        swap_errs = g5_check(swap_fixture(tm), exp, None, None)
        cpf = (rep or {}).get("chunks_per_file", {})
        counts = {"zero": sum(1 for k in tm["files"] if cpf.get(k, 0) == 0), "one": sum(1 for k in tm["files"] if cpf.get(k) == 1),
                  "two_plus": sum(1 for k in tm["files"] if cpf.get(k, 0) >= 2)}
        uing = []
        if rep is None:
            uing.append("no ingest report")
        else:
            uing += rep.get("errors", []) + rep.get("g3", [])
        res["per_question"][sk] = {"files": len(tm["files"]), "chunks": (rep or {}).get("chunks"), **counts,
                                   "g5_errors": errs[:5], "n_g5_errors": len(errs), "swap_detected": bool(swap_errs),
                                   "u_ingest_errors": uing[:5]}
        res["g5_pass"] &= not errs
        res["swap_fixture_detected"] &= bool(swap_errs)
        res["u_ingest_pass"] &= not uing
        for k in ("zero", "one", "two_plus"):
            agg[k] += counts[k]
        agg["files"] += len(tm["files"])
        agg["chunks"] += (rep or {}).get("chunks") or 0
        if counts["zero"] == 0 and counts["two_plus"] == 0:
            conforming.append(sk)
    res["u_unit"] = {**agg, "questions_one_chunk_per_turn": len(conforming)}
    (out / "gates.json").write_text(json.dumps(res, indent=1, sort_keys=True) + "\n")
    print(json.dumps({k: v for k, v in res.items() if k != "per_question"}))
    return 0 if res["g5_pass"] and res["swap_fixture_detected"] and res["u_ingest_pass"] else 1


# --- projection ------------------------------------------------------------------------------------------

def cmd_project(a) -> int:
    out = Path(a.out).resolve()
    reps = [json.loads((p / "ingest-report.json").read_text()) for p in sorted((out / "stores").iterdir())
            if p.is_dir() and "." not in p.name and (p / "ingest-report.json").exists()]
    states = [json.loads(p.read_text()) for p in sorted((out / "ingest-state").glob("*.json"))]
    led = json.loads((Path(a.ledger) / "total.json").read_text())
    m = {k: sum(r["measure"][k] for r in reps) for k in ("calls", "calls_ok", "calls_429", "calls_5xx", "calls_error",
                                                         "retries", "text_chars", "req_chars", "reserved_nusd", "ingest_ms")}
    # every attempt counts toward money (a rebuilt store paid twice); time per store from the valid attempt
    all_att = [att for s in states for att in s["attempts"] if att.get("measure")]
    paid_nusd = sum(att["measure"]["reserved_nusd"] for att in all_att)
    files = sum(r["files"] for r in reps)
    turns_full = a.full_turns
    per_turn_nusd = paid_nusd / files
    per_turn_chars = m["text_chars"] / files
    per_store_s = [r["measure"]["ingest_ms"] / 1000 for r in reps]
    summ = json.loads((out / "ingest-summary.json").read_text())
    search = json.loads((out / "search-times.json").read_text()) if (out / "search-times.json").exists() else None
    proj = {
        "smoke": {"questions": len(reps), "turn_files": files, "chunks": sum(r["chunks"] for r in reps), **m,
                  "ledger_committed_usd": led["committed_nusd"] / 1e9, "ledger_reservations": led["reservations"],
                  "paid_reserved_usd_all_attempts": paid_nusd / 1e9,
                  "ingest_s_per_store_median": sorted(per_store_s)[len(per_store_s) // 2],
                  "ingest_s_sum": sum(per_store_s), "wall_s": summ["wall_s"], "workers": summ["workers"],
                  "search": search},
        "full": {
            "questions": a.full_questions, "turns": turns_full,
            "reserved_usd": per_turn_nusd * turns_full / 1e9,
            "text_chars": per_turn_chars * turns_full,
            "calls": m["calls"] / files * turns_full,
            "ingest_cpu_s_serial": sum(per_store_s) / files * turns_full,
            "wall_h_at_smoke_parallelism": summ["wall_s"] / files * turns_full / 3600,
            "basis": "per turn file, scaled linearly from the smoke; reservation-based money (4 chars/token, list price, x1.2)",
        },
        "cap_usd": led["cap_nusd"] / 1e9,
    }
    (out / "projection.json").write_text(json.dumps(proj, indent=1, sort_keys=True) + "\n")
    print(json.dumps(proj, indent=1))
    return 0


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("prepare"); p.add_argument("--arm-input", required=True); p.add_argument("--out", required=True)
    p.add_argument("--store-key", action="append", required=True)
    p = sub.add_parser("ingest"); p.add_argument("--out", required=True); p.add_argument("--pkg", required=True)
    p.add_argument("--ledger", required=True); p.add_argument("--workers", type=int, default=4); p.add_argument("--node", default="node")
    p.add_argument("--arm-input", required=True); p.add_argument("--store-key", action="append")
    p = sub.add_parser("gates"); p.add_argument("--out", required=True); p.add_argument("--arm-input", required=True)
    p = sub.add_parser("project"); p.add_argument("--out", required=True); p.add_argument("--ledger", required=True)
    p.add_argument("--full-turns", type=int, required=True); p.add_argument("--full-questions", type=int, required=True)
    a = ap.parse_args(argv)
    return {"prepare": cmd_prepare, "ingest": cmd_ingest, "gates": cmd_gates, "project": cmd_project}[a.cmd](a)


if __name__ == "__main__":
    sys.exit(main())
