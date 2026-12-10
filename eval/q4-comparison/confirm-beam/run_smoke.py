"""Operational smoke of the BEAM confirmation study (PROTOCOL.md v2.1 §6). Computes NO score.

  python3 run_smoke.py --root ROOT --pkg P --out DIR [--ledger L] [--fixture] [--workers N]
      ROOT was written by prepare.py (--part smoke). Steps, each a gate that stops the run on failure
      (--ingest-workers stores are ingested in parallel, one process each, as the LME_S U1 ingest):
        preflight   package pin (version; integrity and tarball sha1 given by --pack-sha1/--pack-integrity
                    when not --fixture), disk floor, ledger initialised (cap US$ 35), G0 (a); the redaction
                    gate of §12 Amendment 1, recomputed from the store files and scorer tables with the
                    package's own redact() (any mismatch stops before any ingest or search)
        ingest      every store (B and C), beam_arm.mjs ingest; integrity per store (prepared content vs
                    persisted chunks, one finite vector per chunk, >20-chunk files completed by vectorize())
        map         origin map of every store built from the snapshot and validated against chunk_text
                    (scorer.store_map); coverage: every non-whitespace eligible character is in some chunk;
                    G5: C files in bijection with the canonical messages
        embed       one query embedding per eligible question (beam_arm.mjs embed-query)
        search      every question x the five arms, trace on, plus trace off for parity; at most three
                    attempts per search (gates.run_attempts); G8 leg states; store identity; every returned
                    unit resolves to a chunk with an origin map
      Writes DIR/smoke-report.json: gate outcomes and measurements (characters, calls, retries, ingest and
      search time, chunks per file, disk, ledger total). Nothing in it reveals EC, ER, Hit or nDCG.
"""
from __future__ import annotations

import argparse
import concurrent.futures as cf
import json
import os
import sqlite3
import subprocess
import sys
import time
from pathlib import Path

import beam_core as bc
import gates as gt
import redaction as rd
import scorer as sc
import stores as st

HERE = Path(__file__).resolve().parent
ARMS = {"B": "B", "C-k10": "C", "C-dense": "C", "C-default": "C", "B-k10id": "B"}
ARM_ENV = {"B": {}, "C-k10": {"NOX_RRF_K": "10", "NOX_FUSION_KEY": "id"}, "C-dense": {"NOX_RRF_W_FTS": "0", "NOX_FUSION_KEY": "id"},
           "C-default": {}, "B-k10id": {"NOX_RRF_K": "10", "NOX_FUSION_KEY": "id"}}
DUMMY = "offline-replay-no-network"
FIXTURE_DIM = "8"


class Stop(Exception):
    pass


def base_env(fixture: bool, key: bool) -> dict:
    env = {"PATH": os.environ.get("PATH", "/usr/bin:/bin"), "HOME": os.environ.get("HOME", "/tmp")}
    if fixture:
        env["NOX_EMBEDDING_DIM"] = FIXTURE_DIM
        env["GEMINI_API_KEY"] = DUMMY
    elif key:
        env["GEMINI_API_KEY"] = os.environ["GEMINI_API_KEY"]
    else:
        env["GEMINI_API_KEY"] = DUMMY
    return env


def node(args, env, timeout=None):
    return subprocess.run([os.environ.get("NODE", "node"), str(HERE / "beam_arm.mjs"), *args], env=env, capture_output=True, text=True, timeout=timeout)


def snapshot_chunks(store: Path) -> dict[str, list[tuple[int, str]]]:
    con = sqlite3.connect(f"file:{store / 'snapshot.db'}?mode=ro&immutable=1", uri=True)
    try:
        rows = con.execute("SELECT id, source_file, chunk_text FROM chunks ORDER BY id").fetchall()
    finally:
        con.close()
    out: dict[str, list[tuple[int, str]]] = {}
    for cid, sf, t in rows:
        out.setdefault(sf.removeprefix("corpus/").removesuffix(".md"), []).append((cid, t))
    return out


def check_map(root: Path, sk: str, contents: dict[int, str]) -> dict:
    table = json.loads((root / "scorer" / f"{sk}.json").read_text())
    store = root / "stores" / sk
    # §12 Amendment 1: the map is built on the eligible text (the file layout over the redacted contents),
    # which is what the package persists; the store files hold the unredacted lines.
    texts = {f["key"]: st.eligible_file_text(table, f) for f in table["files"]}
    chunks = snapshot_chunks(store)
    res = {"store_key": sk, "arm_store": table["arm_store"], "files": len(table["files"]), "chunks": sum(len(v) for v in chunks.values())}
    try:
        m = sc.store_map(table, texts, chunks, contents)
    except sc.IntegrityError as e:
        res["integrity"] = str(e)
        return res
    cov = {}
    for ivs in m.values():
        for iv in ivs:
            cov.setdefault(iv.msg, set()).update(range(iv.m_start, iv.m_start + iv.c_end - iv.c_start))
    uncovered = 0
    for pos, text in contents.items():
        got = cov.get(pos, set())
        uncovered += sum(1 for i, ch in enumerate(text) if not ch.isspace() and i not in got)
    res["uncovered_non_ws_chars"] = uncovered
    if table["arm_store"] == "C":
        res["bijection"] = len(table["files"]) == len(table["messages"]) and all(len(f["layout"]) == 1 for f in table["files"]) and \
            sorted(f["layout"][0]["pos"] for f in table["files"]) == list(range(len(table["messages"])))
    res["chunk_ids"] = sorted(m)
    return res


def run(a, rep: dict) -> dict:
    root, out = Path(a.root).resolve(), Path(a.out).resolve()  # the arms check absolute paths (trace file)
    out.mkdir(parents=True, exist_ok=True)
    rep.update({"fixture": a.fixture, "gates": {}, "measure": {}, "started": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())})
    index = json.loads((root / "index.json").read_text())

    # ---- preflight
    ver = json.loads((Path(a.pkg) / "package.json").read_text())["version"]
    pin = {"version": ver == "3.11.6"}
    if not a.fixture:
        pin["sha1"] = a.pack_sha1 == "efa54660e7c4fa1c4ac91e6177f87d8e9ae46867"
        pin["integrity"] = a.pack_integrity == "sha512-r2HJjSPdlpCJfLE13SqtcKxqZS6yrZuPTpi0QksKGwbLEbO9xaZcEso7OB4P0sGB3jqP4TKi6o5/tGSI8sJC3A=="
    ok, free = gt.disk_ok(root, floor=1 if a.fixture else gt.DISK_FLOOR)
    g0a = gt.g0_sanitizer()
    rep["gates"]["preflight"] = {"package_pin": pin, "disk_ok": ok, "disk_free": free, "G0a": g0a["pass"]}
    if not all(pin.values()) or not ok or not g0a["pass"]:
        raise Stop("preflight")
    if not a.fixture and not (a.ledger and (Path(a.ledger) / "total.json").exists()):
        raise Stop("ledger not initialised")
    redactor = rd.PackageRedactor(a.pkg)
    rg = {}
    for ck, e in index.items():
        tables, texts = {}, {}
        for arm, sk in e["stores"].items():
            tables[arm] = json.loads((root / "scorer" / f"{sk}.json").read_text())
            corpus = root / "stores" / sk / "ws" / "corpus"
            texts[arm] = {f["key"]: (corpus / f"{f['key']}.md").read_text(encoding="utf-8") for f in tables[arm]["files"]}
        rg[ck] = rd.gate(tables, texts, redactor)
    rep["gates"]["redaction"] = {"pass": all(g["pass"] for g in rg.values()),
                                 "failures": {ck: g["mismatches"] for ck, g in rg.items() if not g["pass"]},
                                 "counts": {ck: g["counts"] for ck, g in rg.items()}}
    if not rep["gates"]["redaction"]["pass"]:
        raise Stop("redaction gate")

    # ---- ingest: one process per store, stores in parallel (--ingest-workers; files inside a store stay in
    # order, in one process). Largest stores first.
    def ingest_one(sk):
        env = base_env(a.fixture, key=True)
        if a.ledger:
            env["LME_LEDGER"] = str(a.ledger)
            env["LME_PHASE"] = "smoke"
        sdir = root / "stores" / sk
        t0 = time.monotonic()
        how = "ingest"
        if a.resume and (sdir / "ingest-report.json").exists():
            # ingested by an earlier run of this smoke: its identity is recomputed in format 2 from the snapshot
            how = "reused"
            p = node(["reidentify", "--pkg", a.pkg, "--store", str(sdir)], base_env(a.fixture, key=False))
        elif a.resume and (sdir / "nox.db").exists():
            how = "resumed"
            p = node(["ingest", "--resume", "--pkg", a.pkg, "--store", str(sdir)] + (["--fixture"] if a.fixture else []), env)
        else:
            p = node(["ingest", "--pkg", a.pkg, "--store", str(sdir)] + (["--fixture"] if a.fixture else []), env)
        r = json.loads((sdir / "ingest-report.json").read_text()) if (sdir / "ingest-report.json").exists() else {}
        if p.returncode == 0 and (r.get("errors") or r.get("g3")):
            p = subprocess.CompletedProcess(p.args, 3, p.stdout, p.stderr + "\nreport carries errors or g3 failures")
        return sk, {"how": how, "rc": p.returncode, "wall_s": round(time.monotonic() - t0, 3), "stderr": p.stderr[-800:], "chunks": r.get("chunks"),
                    "files": r.get("files"), "measure": r.get("measure"), "inline": r.get("inline"), "vectorize": r.get("vectorize"),
                    "snapshot_bytes": r.get("snapshot_bytes"), "redactions": sum(v.get("redactions", 0) for v in r.get("per_file", {}).values()),
                    "chunks_per_file_hist": _hist(r.get("chunks_per_file", {}))}

    sks = [sk for e in index.values() for sk in e["stores"].values()]
    sks.sort(key=lambda sk: -len(json.loads((root / "stores" / sk / "store.json").read_text())["order"]))
    t0 = time.monotonic()
    with cf.ThreadPoolExecutor(max_workers=a.ingest_workers) as ex:
        ing = dict(ex.map(ingest_one, sks))
    rep["measure"]["ingest"] = ing
    rep["measure"]["ingest_wall_s"] = round(time.monotonic() - t0, 3)
    rep["measure"]["ingest_workers"] = a.ingest_workers
    bad_ing = [sk for sk, v in ing.items() if v["rc"] != 0]
    if bad_ing:
        rep["gates"]["ingest"] = {"pass": False, "stores": bad_ing, "stderr": {sk: ing[sk]["stderr"] for sk in bad_ing}}
        raise Stop("ingest integrity")
    rep["gates"]["ingest"] = {"pass": True, "stores": len(ing)}

    # ---- origin maps, coverage, G5 bijection
    maps = {}
    for ck, e in index.items():
        table = json.loads((root / "scorer" / f"{e['stores']['B']}.json").read_text())
        contents = _contents(root, e["stores"]["B"], table)
        for arm, sk in e["stores"].items():
            maps[sk] = check_map(root, sk, contents)
    bad = [m for m in maps.values() if "integrity" in m or m.get("uncovered_non_ws_chars") or m.get("bijection") is False]
    rep["gates"]["origin_map"] = {"pass": not bad, "stores": len(maps), "failures": [{k: m.get(k) for k in ("store_key", "integrity", "uncovered_non_ws_chars", "bijection")} for m in bad]}
    if bad:
        raise Stop("origin map")

    # ---- query embeddings (one per question)
    vec_dir = out / "vectors"
    vec_dir.mkdir(exist_ok=True)
    emb = {}
    for ck, e in index.items():
        env = base_env(a.fixture, key=True)
        if a.ledger:
            env["LME_LEDGER"] = str(a.ledger)
            env["LME_PHASE"] = "smoke"
        res = gt.run_attempts(lambda n: ([os.environ.get("NODE", "node"), str(HERE / "beam_arm.mjs"), "embed-query", "--pkg", a.pkg,
                                          "--queries", str(root / "queries" / e["queries"]), "--out", str(vec_dir / f"{e['queries']}.{n}")]
                                         + (["--fixture"] if a.fixture else []), env), sleep=_sleep(a))
        if res["state"] != "valid":
            rep["gates"]["embed"] = {"pass": False, "conversation_queries": e["queries"], "attempts": res["attempts"]}
            raise Stop("query embedding")
        data = json.loads((vec_dir / f"{e['queries']}.{res['scored_attempt']}").read_text())
        emb[ck] = data
        for q in data["queries"]:
            (vec_dir / f"{q['qkey']}.json").write_text(json.dumps(q))
    rep["gates"]["embed"] = {"pass": True, "questions": sum(len(d["queries"]) for d in emb.values()),
                             "model_endpoints": sorted({(q["model"], q["endpoint"]) for d in emb.values() for q in d["queries"]}),
                             "dims": sorted({q["dim"] for d in emb.values() for q in d["queries"]})}
    rep["measure"]["embed"] = {ck: d["measure"] for ck, d in emb.items()}

    # ---- searches
    jobs = []
    for ck, e in index.items():
        queries = json.loads((root / "queries" / e["queries"]).read_text())
        for q in queries:
            qf = out / "queries" / f"{q['qkey']}.json"
            qf.parent.mkdir(exist_ok=True)
            qf.write_text(json.dumps(q, ensure_ascii=False))
            for arm, store_arm in ARMS.items():
                for trace in (True, False):
                    jobs.append((ck, e["stores"][store_arm], q["qkey"], arm, trace, qf))
    att_root = out / "attempts"

    def one(job):
        ck, sk, qk, arm, trace, qf = job
        def cmd(n):
            env = base_env(a.fixture, key=False)
            env.update(ARM_ENV[arm])
            d = att_root / f"{qk}.{arm}.{'t' if trace else 'n'}.{n}"
            if trace:
                env["NOX_SEARCH_TRACE"] = str(d / "trace.jsonl")
            argv = [os.environ.get("NODE", "node"), str(HERE / "beam_arm.mjs"), "search", "--pkg", a.pkg, "--store", str(root / "stores" / sk),
                    "--out", str(d), "--arm", arm, "--vector", str(vec_dir / f"{qk}.json"), "--query", str(qf)]
            return argv + (["--fixture"] if a.fixture else []) + ([] if trace else ["--notrace"]), env
        res = gt.run_attempts(cmd, sleep=_sleep(a))
        # the disposable copy of every attempt is removed once the attempt is over (peak disk = workers x store)
        for n in range(1, len(res["attempts"]) + 1):
            for ext in ("", "-wal", "-shm", "-journal"):
                (att_root / f"{qk}.{arm}.{'t' if trace else 'n'}.{n}" / f"nox.db{ext}").unlink(missing_ok=True)
        r = None
        if res["state"] == "valid":
            r = json.loads((att_root / f"{qk}.{arm}.{'t' if trace else 'n'}.{res['scored_attempt']}" / "result.json").read_text())
        return job, res, r

    t0 = time.monotonic()
    results = []
    with cf.ThreadPoolExecutor(max_workers=a.workers) as ex:
        for job, res, r in ex.map(one, jobs):
            results.append((job, res, r))
    search_wall = time.monotonic() - t0
    states = {}
    integrity, parity_bad, chain_bad, legs = [], [], [], {}
    by = {}
    for (ck, sk, qk, arm, trace, _), res, r in results:
        states[res["state"]] = states.get(res["state"], 0) + 1
        if res["state"] == "integrity":
            integrity.append((qk, arm, trace, res["attempts"][-1]["stderr_tail"][-300:]))
        if r:
            by[(qk, arm, trace)] = r
            legs[f"{r['legs']['fts']}/{r['legs']['dense']}"] = legs.get(f"{r['legs']['fts']}/{r['legs']['dense']}", 0) + 1
            ids = set(maps[sk]["chunk_ids"])
            if any(u["id"] not in ids for u in r["units"]):
                chain_bad.append((qk, arm))
    for (qk, arm, trace), r in by.items():
        if trace and (qk, arm, False) in by and [u["id"] for u in r["units"]] != [u["id"] for u in by[(qk, arm, False)]["units"]]:
            parity_bad.append((qk, arm))
    ms = sorted(r["search_ms"] for r in by.values())
    rep["gates"]["search"] = {"pass": not integrity and not parity_bad and not chain_bad and states.get("technical_failure", 0) == 0,
                              "states": states, "integrity": integrity[:10], "trace_parity_failures": parity_bad[:10],
                              "G5_chain_failures": chain_bad[:10], "leg_states": legs, "searches": len(jobs)}
    rep["measure"]["search"] = {"wall_s": round(search_wall, 3), "workers": a.workers, "search_ms_median": ms[len(ms) // 2] if ms else None,
                                "search_ms_p95": ms[int(len(ms) * 0.95)] if ms else None,
                                "attempts_over_one": sum(1 for _, res, _ in results if len(res["attempts"]) > 1)}
    rep["measure"]["disk_bytes"] = _du(root)
    if a.ledger:
        rep["measure"]["ledger_total"] = json.loads((Path(a.ledger) / "total.json").read_text())
    return rep


def _hist(cpf: dict) -> dict:
    h = {}
    for n in cpf.values():
        b = ">20" if n > 20 else str(n)
        h[b] = h.get(b, 0) + 1
    return h


def _contents(root: Path, sk_b: str, table: dict) -> dict[int, str]:
    """Eligible content per message position (redacted, §12 Amendment 1), from the scorer table."""
    return {m["pos"]: m["content"] for m in table["messages"]}


def _du(p: Path) -> int:
    return sum(f.stat().st_size for f in p.rglob("*") if f.is_file())


def _sleep(a):
    return (lambda s: None) if a.fixture else time.sleep


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--root", required=True)
    ap.add_argument("--pkg", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--ledger")
    ap.add_argument("--pack-sha1")
    ap.add_argument("--pack-integrity")
    ap.add_argument("--fixture", action="store_true")
    ap.add_argument("--workers", type=int, default=4, help="parallel search processes")
    ap.add_argument("--ingest-workers", type=int, default=4, help="stores ingested in parallel")
    ap.add_argument("--resume", action="store_true", help="reuse stores ingested by an earlier run (identity recomputed "
                    "from the snapshot); finish a store whose nox.db exists without a snapshot (ingest --resume)")
    a = ap.parse_args()
    rep: dict = {}
    try:
        run(a, rep)
        rep["result"] = "pass" if all(g.get("pass", True) for g in rep["gates"].values() if isinstance(g, dict)) else "fail"
    except Stop as e:
        rep["result"] = f"stopped: {e}"
    Path(a.out, "smoke-report.json").write_text(json.dumps(rep, indent=1, sort_keys=True, default=str) + "\n")
    print(json.dumps({"result": rep["result"]}))
    return 0 if rep["result"] == "pass" else 1


if __name__ == "__main__":
    sys.exit(main())
