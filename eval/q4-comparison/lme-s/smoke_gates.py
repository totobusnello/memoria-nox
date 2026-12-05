#!/usr/bin/env python3
"""Smoke-only gates of the LongMemEval_S study (PROTOCOL.md §4: G2, G7, G8 S), run on a smoke work dir
after `run_study.py run --phase smoke`. Each writes W/gates/<gate>.json with "pass"; the full run reads
them (run_study.py --gates).

  g2       (a) the 3.11.3 and 3.11.2 install trees differ only in nox-mem's dist/search.js,
           dist/search-expansion.js, dist/api-server.js, README.md and package.json's version (and npm's
           own node_modules/.package-lock.json only in nox-mem's version/resolved/integrity and the install
           directory's name); (b) the
           first smoke store opened and searched by 3.11.2 (its scored attempt) keeps the snapshot's
           user_version, schema and row counts (search_telemetry and its sqlite_sequence row aside: every
           search appends to it and no ranking reads it, §4 G6); a fixture (the first smoke question's sessions) ingested
           by both packages yields identical chunk texts.
  g7       Per embedder path (nox-mem's embedDocument; Mem0's Gemini embedder), one text over 2,048
           tokens and two sharing their first 2,048 tokens and differing after: *error*, *truncate*
           (identical vectors) or *unknown* (distinct vectors), valid only if the texts that reach the
           provider are distinct and over the limit (checked on the text each request carried). N-core
           is not probed: its own 2,000-character cut makes such texts identical before the call.
  g7-units Every unit an arm sends, measured in characters before and after the client's preparation,
           in UTF-8 bytes, and in tokens with the provider's countTokens for each unit over 2,048 bytes
           (a unit of at most 2,048 bytes cannot exceed 2,048 tokens). Cached per text, resumable.
  g8       M0: a rare term of a smoke store as query with `explain`: BM25 contributes on M0 and not on
           M0-off. nox-mem: three words, each in exactly one session, from three sessions (so their AND
           matches no chunk and their OR does): the original-query FTS leg returns rows in 3.11.3 and none
           in 3.11.2; 3.11.3 makes no expansion provider call, 3.11.2 one.
"""
from __future__ import annotations

import argparse
import concurrent.futures as cf
import hashlib
import json
import os
import re
import shutil
import sqlite3
import subprocess
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import build_input as B  # noqa: E402
import prepare_store as P  # noqa: E402
import run_study as R  # noqa: E402

LIMIT_TOKENS = 2048
ALLOWED_DIFF = {"nox-mem/dist/search.js", "nox-mem/dist/search-expansion.js", "nox-mem/dist/api-server.js",
                "nox-mem/README.md"}
NPM_META = ".package-lock.json"
NOX_ENTRY = "node_modules/nox-mem"
WORD = re.compile(r"[^\W\d_]{6,}")  # alphabetic words of 6+ letters, for the canaries
STOP = {"should", "really", "though", "before", "around", "people", "things", "always", "little", "having"}
EMBED_MODEL = "gemini-embedding-001"


def gates_dir(w: Path) -> Path:
    d = w / "gates"
    d.mkdir(parents=True, exist_ok=True)
    return d


def run_obj(a) -> R.Run:
    ns = argparse.Namespace(work=a.work, data=a.data, phase="smoke", pkg_3113=a.pkg_3113, pkg_3112=getattr(a, "pkg_3112", None),
                            m0_python=getattr(a, "m0_python", None), ncore_python=None, node=a.node,
                            fake=a.fake, wait_scale=1.0)
    return R.Run(ns)


def smoke_keys(r: R.Run) -> list[str]:
    by_id = {t["question_id"]: sk for sk, t in r.table.items()}
    return [by_id[i] for i in sorted(R.SMOKE) if i in by_id] or sorted(r.records)


# --- G2 --------------------------------------------------------------------------------------------

def tree(root: Path) -> dict[str, str]:
    out = {}
    for d, _, files in os.walk(root):
        for f in files:
            p = Path(d) / f
            rel = str(p.relative_to(root))
            out[rel] = "link:" + os.readlink(p) if p.is_symlink() else hashlib.sha256(p.read_bytes()).hexdigest()
    return out


def g2_artifact(nm_a: Path, nm_b: Path) -> dict:
    a, b = tree(nm_a), tree(nm_b)
    only = sorted(set(a) ^ set(b))
    differ = sorted(k for k in set(a) & set(b) if a[k] != b[k])
    bad = list(only)
    for k in differ:
        if k in ALLOWED_DIFF:
            continue
        if k == "nox-mem/package.json":
            ja, jb = (json.loads((r / k).read_text()) for r in (nm_a, nm_b))
            ja.pop("version"), jb.pop("version")
            if ja == jb:
                continue
        if k == NPM_META:
            ja, jb = (json.loads((r / k).read_text()) for r in (nm_a, nm_b))
            for j in (ja, jb):
                j.pop("name", None)  # the install directory's own name, not a package
                for f in ("version", "resolved", "integrity"):
                    j.get("packages", {}).get(NOX_ENTRY, {}).pop(f, None)
            if ja == jb:
                continue
        bad.append(k)
    return {"files": [len(a), len(b)], "differ": differ, "only_one_side": only, "disallowed": bad, "pass": not bad}


def describe(db: Path) -> dict:
    """user_version, schema and row counts. Read from a throwaway copy of the file and any -wal beside
    it (an attempt's database may still hold its WAL), so nothing is written next to the original."""
    tmp = Path(os.environ.get("TMPDIR", "/tmp")) / f"g2-describe-{os.getpid()}-{time.time_ns()}"
    tmp.mkdir()
    shutil.copyfile(db, tmp / "x.db")
    if Path(f"{db}-wal").exists():
        shutil.copyfile(f"{db}-wal", tmp / "x.db-wal")
    con = sqlite3.connect(tmp / "x.db")
    schema = sorted(con.execute("SELECT type, name, coalesce(sql, '') FROM sqlite_master").fetchall())
    counts = {}
    for t, n, _ in schema:
        if t == "table":
            try:
                # search_telemetry is appended by every search and read by no ranking (§4 G6, declared);
                # its AUTOINCREMENT counter in sqlite_sequence moves with it.
                where = " WHERE name != 'search_telemetry'" if n == "sqlite_sequence" else ""
                counts[n] = con.execute(f'SELECT count(*) FROM "{n}"{where}').fetchone()[0]
            except sqlite3.Error as e:  # a vec0 shadow needs the extension; recorded, compared as is
                counts[n] = f"unreadable: {e}"
    out = {"user_version": con.execute("PRAGMA user_version").fetchone()[0],
           "schema_sha256": hashlib.sha256(json.dumps(schema).encode()).hexdigest(), "counts": counts}
    con.close()
    shutil.rmtree(tmp)
    return out


def cmd_g2(a) -> int:
    r = run_obj(a)
    w = r.w
    art = g2_artifact(Path(a.pkg_3113).resolve().parent, Path(a.pkg_3112).resolve().parent)
    sk = smoke_keys(r)[0]
    st = json.loads((w / "state" / "N-3.11.2" / f"{sk}.json").read_text())
    if st["state"] != "valid":
        raise R.Abort(f"G2: the N-3.11.2 smoke search of {sk} is not valid")
    att_db = Path(st["attempts"][st["scored_attempt"] - 1]["dir"]) / "nox.db"
    snap, opened = describe(r.store("nox", sk) / "snapshot.db"), describe(att_db)
    diff_counts = {k: (snap["counts"].get(k), opened["counts"].get(k))
                   for k in set(snap["counts"]) | set(opened["counts"])
                   if snap["counts"].get(k) != opened["counts"].get(k) and k != "search_telemetry"}
    store = {"store_key": sk, "snapshot": snap, "opened_by_3112": opened, "count_diffs": diff_counts,
             "pass": snap["user_version"] == opened["user_version"] and snap["schema_sha256"] == opened["schema_sha256"]
             and not diff_counts}
    # fixture: the same sessions ingested by each package
    fx = {}
    for ver, pkg in (("3.11.3", a.pkg_3113), ("3.11.2", a.pkg_3112)):
        d = w / "gates" / "g2-fixture" / ver
        if d.exists():
            shutil.rmtree(d)
        d.mkdir(parents=True)
        P.write_store(r.records[sk], d)
        cmd = r.driver("nox")[:-1] + [str(HERE / "noxmem_arm.mjs"), "ingest", "--pkg", pkg, "--store", str(d / sk)]
        code, _ = R.call(cmd, r.env("gate:G2", sk), R.INGEST_TIMEOUT_S, d / "ingest.log")
        if code != 0:
            raise R.Abort(f"G2 fixture ingest with {ver} ended with {code}: {R.tail(d / 'ingest.log')}")
        con = R.read_only(d / sk / "snapshot.db")
        fx[ver] = con.execute("SELECT source_file, chunk_type, chunk_text FROM chunks ORDER BY id").fetchall()
        con.close()
    fixture = {"chunks": [len(fx["3.11.3"]), len(fx["3.11.2"])], "pass": fx["3.11.3"] == fx["3.11.2"]}
    res = {"gate": "G2", "artifact": art, "store": store, "fixture": fixture,
           "pass": art["pass"] and store["pass"] and fixture["pass"], "at": R.now()}
    R.write_json(gates_dir(w) / "G2.json", res)
    print(json.dumps({k: (v["pass"] if isinstance(v, dict) else v) for k, v in res.items()}))
    return 0 if res["pass"] else 1


# --- G7 --------------------------------------------------------------------------------------------

def probe_texts() -> list[str]:
    """Single digits separated by spaces: each is at least one token, so 4,750 of them are well over
    2,048 tokens, in 9,499 characters (under nox-mem's 10,000-character cut, so the client sends all)."""
    digits, seed = [], hashlib.sha256(b"lme-s G7").digest()
    while len(digits) < 4750:
        seed = hashlib.sha256(seed).digest()
        digits.extend(str(x % 10) for x in seed)
    prefix = " ".join(digits[:4750])
    return [prefix + " 5", prefix + " 1 1 1", prefix + " 9 9 9"]


def classify(res: list[dict]) -> dict:
    over, a, b = res
    sent_ok = all(r.get("sent_text") for r in res) and res[1]["sent_sha256"] != res[2]["sent_sha256"]
    min_digits = min(sum(ch.isdigit() for ch in (r.get("sent_text") or "")) for r in res) if sent_ok else 0
    valid = sent_ok and min_digits > LIMIT_TOKENS
    if not valid:
        cls = "inconclusive"
    elif any("error" in r for r in res):
        cls = "error"
    else:
        diff = max(abs(x - y) for x, y in zip(a["vector"], b["vector"]))
        cls = "truncate" if diff <= 1e-7 else "unknown"
    out = {"class": cls, "valid": valid, "min_digit_tokens_sent": min_digits,
           "sent_chars": [r.get("sent_chars") for r in res], "errors": [r.get("error") for r in res]}
    if cls in ("truncate", "unknown"):
        va, vb = a["vector"], b["vector"]
        na, nb = sum(x * x for x in va) ** 0.5, sum(x * x for x in vb) ** 0.5
        out["cosine_pair"] = sum(x * y for x, y in zip(va, vb)) / (na * nb)
    return out


def m0_units(rec: dict) -> list[str]:
    """What the M0 path sends per turn: the dated content, newlines replaced by spaces (mem0's embedder)."""
    return [B.m0_turn_content(s, t).replace("\n", " ") for s in rec["sessions"] for t in s["turns"]]


def cmd_g7(a) -> int:
    r = run_obj(a)
    d = gates_dir(r.w) / "g7"
    d.mkdir(exist_ok=True)
    (d / "texts.json").write_text(json.dumps(probe_texts()))
    paths = {}
    for name, cmd in (("nox-mem", r.driver("nox")[:-1] + [str(HERE / "g7_probe.mjs"), "--pkg", a.pkg_3113]),
                      ("mem0", r.driver("m0")[:-1] + [str(HERE / "g7_probe_m0.py")])):
        out = d / f"{name}.json"
        code, _ = R.call(cmd + ["--texts", str(d / "texts.json"), "--out", str(out)], r.env("gate:G7", "probe"),
                         600, d / f"{name}.log")
        if code != 0:
            raise R.Abort(f"G7 probe {name} ended with {code}: {R.tail(d / f'{name}.log')}")
        paths[name] = classify(json.loads(out.read_text())["results"])
    # Stop rule (§4 G7): M0's path *error* or *unknown* while the arm input has M0 turns over the limit
    # -> the owner decides. Over the limit = counted with countTokens over all questions
    # (`g7-units --arms M0 --questions all`, run before this) where available; otherwise every turn
    # over 2,048 bytes is taken as possibly over.
    m0_over_bytes = sum(1 for rec in r.records.values() for u in m0_units(rec) if len(u.encode()) > LIMIT_TOKENS)
    units_f = gates_dir(r.w) / "G7-units.json"
    counted = json.loads(units_f.read_text()) if units_f.exists() else {}
    if counted.get("questions") == "all" and "M0" in counted.get("arms", {}):
        m0 = counted["arms"]["M0"]
        m0_over, basis = m0["over_limit"] + m0["token_count_unknown"], "countTokens (unknown counted as over)"
    else:
        m0_over, basis = m0_over_bytes, "bytes bound (no token count over all questions)"
    owner = paths["mem0"]["class"] in ("error", "unknown") and m0_over > 0
    res = {"gate": "G7", "paths": paths, "n_core": "not probed: its 2,000-character cut is pre-declared",
           "m0_turns_over_2048_bytes": m0_over_bytes, "m0_turns_over_limit": m0_over, "m0_basis": basis,
           "owner_decision_required": owner,
           "pass": all(p["valid"] for p in paths.values()) and not owner, "at": R.now()}
    R.write_json(gates_dir(r.w) / "G7.json", res)
    print(json.dumps({k: res[k] for k in ("paths", "m0_turns_over_limit", "m0_basis", "owner_decision_required", "pass")}))
    return 0 if res["pass"] else 1


def count_tokens_http(text: str) -> int:
    key = os.environ.get("GEMINI_API_KEY") or os.environ.get("GOOGLE_API_KEY")
    body = json.dumps({"contents": [{"parts": [{"text": text}]}]}).encode()
    for attempt in range(6):
        req = urllib.request.Request(f"https://generativelanguage.googleapis.com/v1beta/models/{EMBED_MODEL}:countTokens",
                                     data=body, headers={"Content-Type": "application/json", "x-goog-api-key": key})
        try:
            return json.loads(urllib.request.urlopen(req, timeout=60).read())["totalTokens"]
        except urllib.error.HTTPError as e:
            if e.code not in (429, 500, 503) or attempt == 5:
                raise
        time.sleep(2 ** attempt)
    raise RuntimeError("unreachable")


def unit_texts(r: R.Run, arm: str, sk: str) -> list[tuple[str, str]]:
    """(before, after the client's preparation) for every unit the arm sends for this question."""
    rec = r.records[sk]
    if arm == "M0":
        return [(B.m0_turn_content(s, t), B.m0_turn_content(s, t).replace("\n", " ")) for s in rec["sessions"] for t in s["turns"]]
    if arm == "N-core":
        return [(B.session_text(s), B.session_text(s)[:2000]) for s in rec["sessions"]]
    if arm == "N-3.11.3":
        con = R.read_only(r.store("nox", sk) / "snapshot.db")
        rows = [x[0] for x in con.execute("SELECT chunk_text FROM chunks ORDER BY id")]
        con.close()
        return [(t, t[:10000]) for t in rows]
    raise ValueError(arm)


def cmd_g7_units(a, count_tokens=count_tokens_http) -> int:
    r = run_obj(a)
    d = gates_dir(r.w) / "g7-units"
    d.mkdir(exist_ok=True)
    keys = smoke_keys(r) if a.questions == "smoke" else sorted(r.records)
    summary = {}
    for arm in a.arms.split(","):
        cache_f = d / f"{arm}.tokens.jsonl"
        cache = {}
        if cache_f.exists():
            for line in cache_f.read_text().splitlines():
                x = json.loads(line)
                cache[x["sha256"]] = x["tokens"]
        units = []
        for sk in keys:
            if arm == "N-3.11.3" and not (r.store("nox", sk) / "snapshot.db").exists():
                continue
            for before, after in unit_texts(r, arm, sk):
                units.append({"store_key": sk, "chars_before": len(before), "chars_after": len(after),
                              "bytes": len(after.encode()), "sha256": hashlib.sha256(after.encode()).hexdigest(), "text": after})
        todo = {u["sha256"]: u["text"] for u in units if u["bytes"] > LIMIT_TOKENS and u["sha256"] not in cache}
        errors = 0
        with open(cache_f, "a") as f, cf.ThreadPoolExecutor(a.workers) as ex:
            futs = {ex.submit(count_tokens, t): h for h, t in todo.items()}
            for fut in cf.as_completed(futs):
                h = futs[fut]
                try:
                    cache[h] = fut.result()
                    f.write(json.dumps({"sha256": h, "tokens": cache[h]}) + "\n")
                except Exception:
                    errors += 1
        over, unknown = 0, 0
        for u in units:
            if u["bytes"] <= LIMIT_TOKENS:
                continue
            t = cache.get(u["sha256"])
            if t is None:
                unknown += 1
            elif t > LIMIT_TOKENS:
                over += 1
        summary[arm] = {"units": len(units), "over_2048_bytes": sum(u["bytes"] > LIMIT_TOKENS for u in units),
                        "over_limit": over, "token_count_unknown": unknown, "count_errors": errors,
                        "chars_cut_by_client": sum(u["chars_before"] - u["chars_after"] for u in units)}
    R.write_json(gates_dir(r.w) / "G7-units.json", {"gate": "G7 (Q)", "questions": a.questions, "arms": summary, "at": R.now()})
    print(json.dumps(summary))
    return 0


# --- G8 --------------------------------------------------------------------------------------------

def session_words(rec: dict) -> dict[str, set]:
    """word -> sessions containing it (lower-cased; the FTS tokenizers fold case)."""
    occ: dict[str, set] = {}
    for s in rec["sessions"]:
        for w in set(WORD.findall(B.session_text(s).lower())):
            occ.setdefault(w, set()).add(s["key"])
    return occ


def nox_canary_query(rec: dict) -> str:
    occ = session_words(rec)
    picked, used = [], set()
    for w in sorted(occ):
        (k,) = occ[w] if len(occ[w]) == 1 else (None,)
        # a stem shared with another word would let a stemming or prefix match reach another session
        if k is None or k in used or w in STOP or any(o != w and o.startswith(w[:5]) for o in occ):
            continue
        picked.append(w)
        used.add(k)
        if len(picked) == 3:
            return " ".join(picked)
    raise R.Abort("G8: no three single-session words in the store")


def m0_canary_term(rec: dict) -> str:
    occ: dict[str, int] = {}
    for s in rec["sessions"]:
        for t in s["turns"]:
            for w in set(WORD.findall(t["content"].lower())):
                occ[w] = occ.get(w, 0) + 1
    for w in sorted(occ):
        if occ[w] == 1 and w not in STOP and not any(o != w and o.startswith(w[:5]) for o in occ):
            return w
    raise R.Abort("G8: no rare term in the store")


def cmd_g8(a) -> int:
    r = run_obj(a)
    sk = smoke_keys(r)[0]
    rec = r.records[sk]
    d = gates_dir(r.w) / "g8"
    if d.exists():
        shutil.rmtree(d)
    d.mkdir()
    out = {}
    term = m0_canary_term(rec)
    for arm in ("M0", "M0-off"):
        att = d / arm
        cmd = r.driver("m0") + ["search", "--store", str(r.store("m0", sk)), "--attempt", str(att), "--arm", arm,
                                "--query", term, "--explain"]
        code, _ = R.call(cmd, r.env("gate:G8", sk), R.SEARCH_TIMEOUT_S, d / f"{arm}.log")
        res = json.loads((att / "result.json").read_text()) if (att / "result.json").exists() else {}
        out[arm] = {"exit": code, "bm25_positive": (res.get("canary") or {}).get("bm25_positive"), "returned": res.get("returned")}
    query = nox_canary_query(rec)
    for arm, pkg in (("N-3.11.3", a.pkg_3113), ("N-3.11.2", a.pkg_3112)):
        att = d / arm
        cmd = r.driver("nox") + ["search", "--pkg", pkg, "--store", str(r.store("nox", sk)), "--attempt", str(att),
                                 "--arm", arm, "--query", query]
        code, _ = R.call(cmd, r.env("gate:G8", sk), R.SEARCH_TIMEOUT_S, d / f"{arm}.log")
        res = json.loads((att / "result.json").read_text()) if (att / "result.json").exists() else {}
        out[arm] = {"exit": code, "fts_original_rows": (res.get("canary") or {}).get("fts_original_rows"),
                    "expansion_provider_calls": (res.get("expansion") or {}).get("provider_calls")}
    checks = {
        "m0_bm25_contributes": out["M0"]["exit"] == 0 and (out["M0"]["bm25_positive"] or 0) > 0,
        "m0_off_bm25_absent": out["M0-off"]["exit"] == 0 and out["M0-off"]["bm25_positive"] == 0,
        "or_finds_in_3113": out["N-3.11.3"]["exit"] == 0 and (out["N-3.11.3"]["fts_original_rows"] or 0) > 0,
        "and_finds_none_in_3112": out["N-3.11.2"]["exit"] == 0 and out["N-3.11.2"]["fts_original_rows"] == 0,
        "no_expansion_call_3113": out["N-3.11.3"]["expansion_provider_calls"] == 0,
        "one_expansion_call_3112": out["N-3.11.2"]["expansion_provider_calls"] == 1,
    }
    res = {"gate": "G8 (S)", "store_key": sk, "m0_term": term, "nox_query": query, "runs": out, "checks": checks,
           "pass": all(checks.values()), "at": R.now()}
    R.write_json(gates_dir(r.w) / "G8.json", res)
    print(json.dumps({"checks": checks, "pass": res["pass"]}))
    return 0 if res["pass"] else 1


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    for name in ("g2", "g7", "g7-units", "g8"):
        s = sub.add_parser(name)
        s.add_argument("--work", required=True)
        s.add_argument("--data", required=True)
        s.add_argument("--pkg-3113")
        s.add_argument("--pkg-3112")
        s.add_argument("--m0-python")
        s.add_argument("--node", default="node")
        s.add_argument("--fake", action="store_true", help=argparse.SUPPRESS)  # tests only
        if name == "g7-units":
            s.add_argument("--arms", default="M0,N-core,N-3.11.3")
            s.add_argument("--questions", default="smoke", choices=["smoke", "all"])
            s.add_argument("--workers", type=int, default=8)
    a = ap.parse_args(argv)
    try:
        if a.cmd == "g7-units" and a.fake:  # tests only: no provider call, a stand-in count
            return cmd_g7_units(a, count_tokens=lambda t: len(t) // 3)
        return {"g2": cmd_g2, "g7": cmd_g7, "g7-units": cmd_g7_units, "g8": cmd_g8}[a.cmd](a)
    except R.Abort as e:
        print(f"[smoke_gates] {e}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
