#!/usr/bin/env python3
"""Orchestrator of the LongMemEval_S study (PROTOCOL.md §4: execution states, G0, G3 rebuild, G4, G5,
G9; §6 preservation layout). It never reads gold for a driver: drivers get the arm input, a store key
and a store directory. The scorer table is read here only to select questions by id and to export
the population; it is never passed on.

  init    --data LME_S.json --manifest input-manifest.json --work W [--cap 30]
          G0: rebuilds the arm input and the scorer table into W/input and checks them against the
          committed manifest; creates the spending ledger W/ledger (G9) and W/run-meta.json.
  run     --work W --data LME_S.json --phase smoke|full [--questions smoke|all|ID,...]
          [--arms N-3.11.3,N-3.11.2,M0,M0-off,N-core,B-sess] --pkg-3113 P --pkg-3112 P
          --m0-python X --ncore-python Y [--node node]
          For each question (ascending question_id) and arm: ingest the system's store once (a G3
          shortfall, exit 3, rebuilds it once; a second aborts), G4 scan of the store, then one logical
          search: up to 3 attempts, 10 s and 60 s apart, 120 s each, a fresh process and attempt
          directory each; the first valid attempt is the scored one, reconciled with the store (G5).
          Exit 2 from any driver, a G4 or G5 failure, or a G9 refusal aborts the run (exit 2). An
          ingest that fails otherwise pauses the run (exit 5): rerun the same command to resume; a
          pair already decided is never run again.
  export  --work W --out DIR    one arm-output JSONL per arm for scorer.py; pairs never run are
          `not_executed`.
  project --work W              G9 projection after the smoke: per arm, (smoke cost / smoke haystack
          characters) x all haystack characters x 1.3, against the cap.
"""
from __future__ import annotations

import argparse
import json
import os
import re
import shutil
import signal
import sqlite3
import subprocess
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import build_input as B  # noqa: E402
import ledger as L  # noqa: E402

ARMS = ["N-3.11.3", "N-3.11.2", "M0", "M0-off", "N-core", "B-sess"]
SYSTEM = {"N-3.11.3": "nox", "N-3.11.2": "nox", "M0": "m0", "M0-off": "m0", "N-core": "ncore", "B-sess": "bsess"}
INGEST_ARM = {"nox": "N-3.11.3", "m0": "M0", "ncore": "N-core", "bsess": "B-sess"}  # ledger attribution
SMOKE = ["18bc8abd", "06db6396", "9d25d4e0", "88432d0a", "4388e9dd", "28bcfaac", "afdc33df", "09d032c9",
         "faba32e5", "25e5aa4f", "gpt4_af6db32f", "2ebe6c92", "ec81a493"]
ATTEMPTS, WAITS, SEARCH_TIMEOUT_S, INGEST_TIMEOUT_S = 3, (10, 60), 120, 3600
EXIT_OK, EXIT_INTEGRITY, EXIT_G3, EXIT_TECHNICAL, EXIT_PAUSE = 0, 2, 3, 4, 5
NOX_SOURCE = re.compile(r"^corpus/([0-9a-f]{12})\.md$")
DIGEST = re.compile(r"^(?:[0-9a-f]{32,128}|[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12})$")
CAP_USD = 30.0
PROJECTION_MARGIN = 1.3


class Abort(Exception):
    """Integrity violation: the run stops (exit 2)."""


class Pause(Exception):
    """Not an integrity violation and not a search: the run stops and resumes on the next invocation."""


def now() -> str:
    return time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())


def write_json(path: Path, obj) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_text(json.dumps(obj, indent=1, ensure_ascii=False, default=str) + "\n")
    os.replace(tmp, path)


def read_jsonl(path: Path) -> list[dict]:
    with open(path, encoding="utf-8") as f:
        return [json.loads(x) for x in f]


def du(path: Path) -> int:
    return sum(p.stat().st_size for p in path.rglob("*") if p.is_file()) if path.exists() else 0


def read_only(db: Path) -> sqlite3.Connection:
    """Open a closed snapshot without touching it: `mode=ro` alone still creates -wal/-shm beside a
    WAL-mode file (which the drivers then rightly refuse, G6); `immutable=1` reads the file only."""
    for ext in ("-wal", "-shm", "-journal"):
        if Path(f"{db}{ext}").exists():
            raise Abort(f"G6: {db.name} has a {ext} file beside it")
    return sqlite3.connect(f"file:{db}?mode=ro&immutable=1", uri=True)


# --- processes -------------------------------------------------------------------------------------

def call(cmd: list[str], env: dict, timeout: int, log: Path) -> tuple[int | None, float]:
    """Run one driver process in its own process group; returns (exit code or None on timeout, s)."""
    log.parent.mkdir(parents=True, exist_ok=True)
    t0 = time.monotonic()
    with open(log, "w") as out:
        p = subprocess.Popen(cmd, env=env, stdout=out, stderr=subprocess.STDOUT, start_new_session=True)
        try:
            code = p.wait(timeout=timeout)
        except subprocess.TimeoutExpired:
            os.killpg(p.pid, signal.SIGKILL)
            p.wait()
            code = None
    return code, round(time.monotonic() - t0, 2)


def tail(log: Path, n: int = 600) -> str:
    return log.read_text(errors="replace")[-n:] if log.exists() else ""


class Run:
    def __init__(self, a):
        self.w = Path(a.work).resolve()
        self.input = self.w / "input"
        self.arm_input = self.input / "arm-input.jsonl"
        self.phase = a.phase
        self.a = a
        bad = sorted(k for k in os.environ if k.startswith("NOX_"))
        if bad:
            raise Abort(f"NOX_* variables set in the orchestrator's environment: {bad}")
        meta = self.w / "run-meta.json"
        if not meta.exists():
            raise Abort("work dir not initialised (run `init` first)")
        self.ledger = Path(json.loads(meta.read_text())["ledger"])
        if not (self.ledger / "total.json").exists():
            raise Abort(f"ledger not initialised: {self.ledger}")
        self.records = {r["store_key"]: r for r in read_jsonl(self.arm_input)}
        self.table = {r["store_key"]: r for r in read_jsonl(self.input / "scorer-table.jsonl")}
        self.forbidden = B.forbidden_ids(json.loads(Path(a.data).read_text(encoding="utf-8")))

    # environment of a driver process: the owner's environment (keys), plus the ledger and its tags
    def env(self, arm: str, store_key: str) -> dict:
        e = dict(os.environ)
        e.update({"LME_LEDGER": str(self.ledger), "LME_ARM": arm, "LME_STORE_KEY": store_key,
                  "LME_PHASE": self.phase, "PYTHONWARNINGS": "ignore"})
        return e

    def store(self, system: str, sk: str) -> Path:
        return self.w / "stores" / system / sk

    def driver(self, system: str) -> list[str]:
        a = self.a
        if a.fake:  # tests only (refused in the full run): every driver behind the fake Gemini
            fp = str(HERE / "testing" / "run_fake.py")
            return {"nox": [a.node, "--import", str(HERE / "testing" / "fake_gemini.mjs"), str(HERE / "noxmem_arm.mjs")],
                    "m0": [a.m0_python, fp, str(HERE / "m0_arm.py")],
                    "ncore": [a.ncore_python, fp, str(HERE / "ncore_arm.py")],
                    "bsess": [sys.executable, str(HERE / "bsess_arm.py")]}[system]
        return {"nox": [a.node, str(HERE / "noxmem_arm.mjs")],
                "m0": [a.m0_python, str(HERE / "m0_arm.py")],
                "ncore": [a.ncore_python, str(HERE / "ncore_arm.py")],
                "bsess": [sys.executable, str(HERE / "bsess_arm.py")]}[system]

    # --- ingest ----------------------------------------------------------------------------------

    def ingest_cmd(self, system: str, sk: str) -> list[str]:
        st = self.store(system, sk)
        if system == "nox":
            return self.driver("nox") + ["ingest", "--pkg", self.a.pkg_3113, "--store", str(st)]
        return self.driver(system) + ["ingest", "--arm-input", str(self.arm_input), "--store-key", sk, "--store", str(st)]

    def ingest(self, system: str, sk: str) -> None:
        state_f = self.w / "state" / f"ingest-{system}" / f"{sk}.json"
        if state_f.exists() and json.loads(state_f.read_text())["state"] == "ok":
            return
        tries = []
        for build in (1, 2):
            st = self.store(system, sk)
            if st.exists():
                shutil.rmtree(st)
            if system == "nox":
                code, _ = call([sys.executable, str(HERE / "prepare_store.py"), "--arm-input", str(self.arm_input),
                                "--out", str(st.parent), "--store-key", sk], dict(os.environ), 120,
                               self.w / "logs" / f"prepare-{sk}.log")
                if code != 0:
                    raise Pause(f"prepare_store failed for {sk}: {tail(self.w / 'logs' / f'prepare-{sk}.log')}")
            log = self.w / "logs" / f"ingest-{system}-{sk}-b{build}.log"
            code, secs = call(self.ingest_cmd(system, sk), self.env(INGEST_ARM[system], sk), INGEST_TIMEOUT_S, log)
            tries.append({"build": build, "exit": code, "seconds": secs, "at": now()})
            if code == EXIT_OK:
                leaks = self.g4_scan(system, sk)
                if leaks:
                    raise Abort(f"G4 {system} {sk}: {leaks[:5]}")
                write_json(state_f, {"state": "ok", "tries": tries, "disk_bytes": du(st)})
                return
            if code == EXIT_INTEGRITY:
                raise Abort(f"ingest {system} {sk}: integrity violation: {tail(log)}")
            if code != EXIT_G3:
                write_json(state_f, {"state": "paused", "tries": tries})
                raise Pause(f"ingest {system} {sk} ended with {code}: {tail(log)}")
        raise Abort(f"ingest {system} {sk}: G3 shortfall twice: {tail(log)}")

    # --- G4: the store carries no id outside the allowed text -------------------------------------

    def leaks_in(self, obj, where: str, text_fields: frozenset) -> list[str]:
        out = []
        for leak in B.find_leaks(obj, self.forbidden, text_fields):
            m = re.search(r"forbidden value '(.*)'", leak)
            # A digest or UUID the system generated cannot carry an id, but any 8-hex question id is
            # a substring of some long hex string by chance: only an exact match counts for those.
            if m and DIGEST.match(m.group(1)) and m.group(1) not in self.forbidden:
                continue
            out.append(f"{where}: {leak}")
        return out

    def g4_scan(self, system: str, sk: str) -> list[str]:
        st = self.store(system, sk)
        rec = self.records[sk]
        keys = [s["key"] for s in rec["sessions"]]
        leaks = self.leaks_in([str(p.relative_to(st)) for p in st.rglob("*")], "paths", frozenset())
        q = json.loads((st / "question.json").read_text())
        if q.get("store_key") != sk or q.get("order") != keys or q.get("query") != rec["query"]:
            leaks.append("question.json does not match the arm input")
        for name in ("question.json", "ingest-report.json", "memory-map.json"):
            if (st / name).exists():
                leaks += self.leaks_in(json.loads((st / name).read_text()), name, frozenset({"query"}))
        if system == "nox":
            leaks += self.sql_leaks(st / "snapshot.db", "SELECT * FROM chunks", {"chunk_text", "text", "content"})
        elif system == "ncore":
            leaks += self.sql_leaks(st / "snapshot.db", "SELECT id, dataset, conv_id, day FROM eval_chunks", set())
            leaks += self.sql_leaks(st / "snapshot.db", "SELECT * FROM eval_meta", set())
        elif system == "bsess":
            leaks += self.sql_leaks(st / "snapshot.db", "SELECT key FROM s", set())
        return leaks

    def sql_leaks(self, db: Path, sql: str, text_cols: set) -> list[str]:
        con = read_only(db)
        cur = con.execute(sql)
        cols = [d[0] for d in cur.description]
        rows = [dict(zip(cols, r)) for r in cur.fetchall()]
        con.close()
        return self.leaks_in(rows, f"{db.parent.name}/{db.name}", frozenset(text_cols))

    # --- search ----------------------------------------------------------------------------------

    def search_cmd(self, arm: str, sk: str, att: Path) -> list[str]:
        system, st = SYSTEM[arm], self.store(SYSTEM[arm], sk)
        if system == "nox":
            pkg = self.a.pkg_3113 if arm == "N-3.11.3" else self.a.pkg_3112
            return self.driver("nox") + ["search", "--pkg", pkg, "--store", str(st), "--attempt", str(att), "--arm", arm]
        if system == "m0":
            return self.driver("m0") + ["search", "--store", str(st), "--attempt", str(att), "--arm", arm]
        return self.driver(system) + ["search", "--store", str(st), "--attempt", str(att)]

    def search(self, arm: str, sk: str) -> None:
        state_f = self.w / "state" / arm / f"{sk}.json"
        if state_f.exists():
            return  # decided pairs are never run again
        # Attempts are recorded one by one, so a resumed run continues the count: never more than three.
        progress = state_f.with_name(f"{sk}.progress.json")
        attempts = json.loads(progress.read_text())["attempts"] if progress.exists() else []
        for i in range(len(attempts) + 1, ATTEMPTS + 1):
            if attempts and attempts[-1]["exit"] not in (EXIT_OK, EXIT_INTEGRITY):
                time.sleep(WAITS[min(len(attempts), len(WAITS)) - 1] * self.a.wait_scale)
            att = self.w / "attempts" / arm / sk / f"att{i}"
            if att.exists():  # left by an invocation stopped mid-attempt: kept aside and not counted (the operator, not the system, ended it)
                att.rename(att.with_name(f"att{i}-interrupted-{int(time.time())}"))
            log = att.with_name(f"att{i}.log")
            code, secs = call(self.search_cmd(arm, sk, att), self.env(arm, sk), SEARCH_TIMEOUT_S, log)
            attempts.append({"attempt": i, "exit": code, "seconds": secs, "at": now(), "dir": str(att)})
            write_json(progress, {"attempts": attempts})
            if code == EXIT_INTEGRITY:
                write_json(state_f.with_suffix(".aborted.json"), {"attempts": attempts})
                raise Abort(f"search {arm} {sk} attempt {i}: integrity violation: {tail(log)}")
            if code == EXIT_OK:
                if not (att / "result.json").exists():
                    raise Abort(f"search {arm} {sk}: exit 0 without a result.json")
                res = json.loads((att / "result.json").read_text())
                if res.get("state") != "valid":
                    raise Abort(f"search {arm} {sk}: exit 0 with state {res.get('state')}")
                bad = self.reconcile(arm, sk, res["units"])
                if bad:
                    raise Abort(f"G5 {arm} {sk}: {bad[:3]}")
                write_json(state_f, {"state": "valid", "scored_attempt": i, "attempts": attempts})
                progress.unlink()
                return
        write_json(state_f, {"state": "technical_failure", "scored_attempt": None, "attempts": attempts})
        progress.unlink(missing_ok=True)

    # --- G5: each unit's session, read again from the store's own origin ---------------------------

    def reconcile(self, arm: str, sk: str, units: list[dict]) -> list[str]:
        system, st = SYSTEM[arm], self.store(SYSTEM[arm], sk)
        keys = {s["key"] for s in self.records[sk]["sessions"]}
        bad = []
        if system == "m0":
            mm = json.loads((st / "memory-map.json").read_text())
            origin = {u["unit_id"]: (mm.get(u["unit_id"]) or {}).get("session_key") for u in units}
        else:
            con = read_only(st / "snapshot.db")
            origin = {}
            for u in units:
                if system == "nox":
                    row = con.execute("SELECT source_file FROM chunks WHERE id = ?", (int(u["unit_id"]),)).fetchone()
                    m = NOX_SOURCE.match(row[0]) if row else None
                    origin[u["unit_id"]] = m.group(1) if m else None
                elif system == "ncore":
                    row = con.execute("SELECT id FROM eval_chunks WHERE rowid = ?", (int(u["unit_id"]),)).fetchone()
                    origin[u["unit_id"]] = row[0] if row else None
                else:
                    row = con.execute("SELECT key FROM s WHERE rowid = ?", (int(u["unit_id"]),)).fetchone()
                    origin[u["unit_id"]] = row[0] if row else None
            con.close()
        for u in units:
            o = origin.get(u["unit_id"])
            if o is None or o != u["session_key"] or o not in keys:
                bad.append(f"unit {u['unit_id']}: result says {u['session_key']}, store says {o}")
        return bad

    # --- loop ------------------------------------------------------------------------------------

    def select(self) -> list[str]:
        by_id = {r["question_id"]: sk for sk, r in self.table.items()}
        q = self.a.questions
        ids = SMOKE if q == "smoke" else sorted(by_id) if q == "all" else q.split(",")
        missing = [i for i in ids if i not in by_id]
        if missing:
            raise Abort(f"question ids not in the input: {missing}")
        return [by_id[i] for i in sorted(ids)]

    def check_smoke_gates(self, arms: list[str]) -> None:
        """A failed S gate stops before the full run (§4). The gates are read from the smoke's work dir
        (--gates); gates/owner-decisions.json, written by the owner, may let a named gate through."""
        if not self.a.gates:
            raise Abort("the full run needs --gates <smoke work dir>/gates")
        g = Path(self.a.gates).resolve()
        owner = json.loads((g / "owner-decisions.json").read_text()) if (g / "owner-decisions.json").exists() else {}
        need = [("G7.json", "pass"), ("G8.json", "pass"), ("G9-projection.json", "fits")]
        if "N-3.11.2" in arms:
            need.append(("G2.json", "pass"))
        for name, field in need:
            f = g / name
            ok = f.exists() and json.loads(f.read_text()).get(field) is True
            if not ok and name.split(".")[0].split("-")[0] not in owner:
                raise Abort(f"smoke gate {name} not passed ({f}); the owner decides (owner-decisions.json)")
        write_json(self.w / "smoke-gates.json", {"gates_dir": str(g), "owner_decisions": owner, "checked": now()})

    def go(self) -> int:
        arms = self.a.arms.split(",")
        if any(x not in ARMS for x in arms):
            raise Abort(f"unknown arm in {arms}")
        if self.phase == "full" and (self.a.wait_scale != 1.0 or self.a.fake):
            raise Abort("test-only options (--wait-scale, --fake) are refused in the full run")
        need = {"nox": ["pkg_3113"] + (["pkg_3112"] if "N-3.11.2" in arms else []), "m0": ["m0_python"],
                "ncore": ["ncore_python"], "bsess": []}
        missing = sorted({o for x in arms for o in need[SYSTEM[x]] if not getattr(self.a, o)})
        if missing:
            raise Abort(f"missing options for the arms requested: {missing}")
        if self.phase == "full":
            self.check_smoke_gates(arms)
        with open(self.w / "invocations.jsonl", "a") as f:
            f.write(json.dumps({"at": now(), "argv": sys.argv[1:]}) + "\n")
        for sk in self.select():
            t0 = time.monotonic()
            for arm in [x for x in ARMS if x in arms]:
                self.ingest(SYSTEM[arm], sk)
                self.search(arm, sk)
            q = self.w / "state" / "questions" / f"{sk}.json"
            if not q.exists():
                write_json(q, {"seconds": round(time.monotonic() - t0, 2),
                               "disk_bytes": {s: du(self.store(s, sk)) for s in {SYSTEM[x] for x in arms}}})
        tot = L.read_total(self.ledger)
        print(json.dumps({"done": True, "committed_usd": tot["committed_nusd"] / L.NANO}))
        return 0


# --- commands --------------------------------------------------------------------------------------

def cmd_init(a) -> int:
    w = Path(a.work).resolve()
    code = B.main(["--data", str(a.data), "--out", str(w / "input"), "--check-manifest", str(a.manifest)])
    if code != 0:
        print("G0 failed: the rebuilt input does not match the committed manifest", file=sys.stderr)
        return EXIT_INTEGRITY
    # One ledger from the first smoke call to the end of the full run (§4 G9): the full run's work dir
    # is initialised with --ledger pointing at the smoke's.
    ledger = Path(a.ledger).resolve() if a.ledger else w / "ledger"
    L.init(ledger, a.cap)
    if L.read_total(ledger)["cap_nusd"] != round(a.cap * L.NANO):
        print(f"the ledger {ledger} was created with another cap", file=sys.stderr)
        return EXIT_INTEGRITY
    head = subprocess.run(["git", "-C", str(HERE), "rev-parse", "HEAD"], capture_output=True, text=True).stdout.strip()
    dirty = subprocess.run(["git", "-C", str(HERE), "status", "--porcelain", "--", str(HERE)], capture_output=True, text=True).stdout
    write_json(w / "run-meta.json", {"initialised": now(), "repo_commit": head, "repo_dirty": bool(dirty.strip()),
                                     "cap_usd": a.cap, "ledger": str(ledger), "data_sha256": B.sha256_file(Path(a.data)),
                                     "manifest_sha256": B.sha256_file(Path(a.manifest))})
    print(json.dumps({"G0": "pass", "work": str(w)}))
    return 0


def cmd_export(a) -> int:
    w, out = Path(a.work).resolve(), Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    table = read_jsonl(w / "input" / "scorer-table.jsonl")
    for arm in ARMS:
        recs = []
        for t in sorted(table, key=lambda r: r["question_id"]):
            sk = t["store_key"]
            f = w / "state" / arm / f"{sk}.json"
            if not f.exists():
                recs.append({"store_key": sk, "state": "not_executed", "units": []})
                continue
            st = json.loads(f.read_text())
            r = {"store_key": sk, "state": st["state"], "units": [], "attempts": len(st["attempts"])}
            if st["state"] == "valid":
                res = json.loads((Path(st["attempts"][st["scored_attempt"] - 1]["dir"]) / "result.json").read_text())
                r.update(units=res["units"], legs=res.get("legs"), requested_depth=res.get("requested_depth"),
                         returned=res.get("returned"))
            recs.append(r)
        sha = B.write_jsonl(out / f"{arm}.jsonl", recs)
        print(json.dumps({"arm": arm, "sha256": sha, "states": {s: sum(r["state"] == s for r in recs)
                                                                 for s in ("valid", "technical_failure", "not_executed")}}))
    return 0


def haystack_chars(rec: dict) -> int:
    return sum(len(t["content"]) for s in rec["sessions"] for t in s["turns"])


def cmd_project(a) -> int:
    w = Path(a.work).resolve()
    recs = {r["store_key"]: r for r in read_jsonl(w / "input" / "arm-input.jsonl")}
    ledger = Path(json.loads((w / "run-meta.json").read_text())["ledger"])
    # "Smoke cost" is the provider cost: a reconciled call counts its reported usage; an embedding call
    # (the provider reports none) counts its 4-characters-per-token estimate at list price, i.e. its
    # reservation without the 1.2 reservation margin. The reserved basis is reported beside it.
    lines = read_jsonl(ledger / "ledger.jsonl")
    actual = {x["ref"]: x["nusd"] for x in lines if x["op"] == "reconcile"}
    cost: dict[str, float] = {}
    reserved: dict[str, int] = {}
    stores: dict[str, set] = {}
    for line in lines:
        if line.get("phase") != "smoke" or line["op"] != "reserve":
            continue
        arm = line.get("arm")
        cost[arm] = cost.get(arm, 0) + actual.get(line["id"], line["nusd"] / L.MARGIN)
        reserved[arm] = reserved.get(arm, 0) + actual.get(line["id"], line["nusd"])
        stores.setdefault(arm, set()).add(line.get("store_key"))
    total_chars = sum(haystack_chars(r) for r in recs.values())
    out, sum_usd, sum_res = {}, 0.0, 0.0
    for arm in ARMS:
        if arm not in cost:
            out[arm] = {"smoke_usd": 0.0, "projected_usd": 0.0, "projected_reserved_usd": 0.0}
            continue
        smoke_chars = sum(haystack_chars(recs[sk]) for sk in stores[arm] if sk in recs)
        scale = total_chars / smoke_chars * PROJECTION_MARGIN / L.NANO
        out[arm] = {"smoke_usd": round(cost[arm] / L.NANO, 6), "smoke_reserved_usd": round(reserved[arm] / L.NANO, 6),
                    "smoke_chars": smoke_chars, "projected_usd": round(cost[arm] * scale, 4),
                    "projected_reserved_usd": round(reserved[arm] * scale, 4)}
        sum_usd += cost[arm] * scale
        sum_res += reserved[arm] * scale
    tot = L.read_total(ledger)
    cap = tot["cap_nusd"] / L.NANO
    plan = {"basis": "smoke cost at list price (reconciled usage, else 4 characters per token)", "arms": out,
            "projected_total_usd": round(sum_usd, 4), "projected_total_reserved_usd": round(sum_res, 4),
            "committed_so_far_usd": tot["committed_nusd"] / L.NANO, "cap_usd": cap, "fits": sum_usd <= cap,
            "fits_with_committed": sum_usd + tot["committed_nusd"] / L.NANO <= cap}
    if not plan["fits"]:  # drop order of §4 G9: N-core first (cancels Q4), then M0-off (cancels Q3)
        left = sum_usd
        plan["drop"] = []
        for arm in ("N-core", "M0-off"):
            if left > cap:
                plan["drop"].append(arm)
                left -= out[arm]["projected_usd"]
        plan["after_drop_usd"] = round(left, 4)
        plan["fits_after_drop"] = left <= cap
        plan["note"] = "over the cap: stop and ask the owner"
    write_json(w / "gates" / "G9-projection.json", plan)
    print(json.dumps(plan, indent=1))
    return 0 if plan["fits"] else 1


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    i = sub.add_parser("init")
    i.add_argument("--data", required=True)
    i.add_argument("--manifest", required=True)
    i.add_argument("--work", required=True)
    i.add_argument("--cap", type=float, default=CAP_USD)
    i.add_argument("--ledger", help="an existing ledger to continue (the smoke's, for the full run)")
    r = sub.add_parser("run")
    r.add_argument("--work", required=True)
    r.add_argument("--data", required=True)
    r.add_argument("--phase", required=True, choices=["smoke", "full"])
    r.add_argument("--questions", default="smoke")
    r.add_argument("--arms", default=",".join(ARMS))
    r.add_argument("--pkg-3113")
    r.add_argument("--pkg-3112")
    r.add_argument("--m0-python")
    r.add_argument("--ncore-python")
    r.add_argument("--node", default="node")
    r.add_argument("--gates", help="the smoke work dir's gates/ (required in the full run)")
    r.add_argument("--wait-scale", type=float, default=1.0, help=argparse.SUPPRESS)  # tests only
    r.add_argument("--fake", action="store_true", help=argparse.SUPPRESS)  # tests only
    e = sub.add_parser("export")
    e.add_argument("--work", required=True)
    e.add_argument("--out", required=True)
    p = sub.add_parser("project")
    p.add_argument("--work", required=True)
    a = ap.parse_args(argv)
    if a.cmd == "init":
        return cmd_init(a)
    if a.cmd == "export":
        return cmd_export(a)
    if a.cmd == "project":
        return cmd_project(a)
    try:
        return Run(a).go()
    except Abort as e:
        print(f"[run_study] ABORT (integrity): {e}", file=sys.stderr)
        return EXIT_INTEGRITY
    except Pause as e:
        print(f"[run_study] PAUSED: {e}", file=sys.stderr)
        return EXIT_PAUSE


if __name__ == "__main__":
    sys.exit(main())
