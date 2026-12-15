"""Full run of the BEAM confirmation study (PROTOCOL.md v2.1 §3, §6, §7, §12 Amendment 1). Computes NO score.

  python3 run_full.py --root ROOT --pkg P --out DIR --manifest PRIMARY.json --ledger L [--carry-ledger SMOKE_L]
                      [--raw RAW] [--pack-sha1 S --pack-integrity I] [--ingest-workers 4] [--workers 6]
                      [--resume] [--fixture]

ROOT was written by `prepare.py --part primary` (83 conversations, 1,443 eligible questions). Steps, each a gate
that stops the run on failure (an integrity violation stops it at once: no new process starts and the running
ones are killed; everything left is `not_executed`, never imputed):

  preflight  package pin (version; tarball sha1 and registry integrity unless --fixture), disk floor (20 GB), G0 (a),
             primary manifest (ROOT/index.json holds exactly the primary conversations of PRIMARY.json, every
             eligible question and nothing else; 83 / 1,443 unless --fixture), G0 (b) driver invariance on every
             conversation (--raw), switch fixtures (k = 10, fusion key, W_FTS = 0 / C-dense planted case, trace
             parity; offline), the redaction gate of §12 Amendment 1 recomputed from the files on disk, and the
             ledger: one reserving ledger, cap US$ 35, which starts from the smoke's committed total (§7: the two
             parts are counted once each, against one cap). The first run creates L from --carry-ledger (the
             smoke ledger, left untouched): L/ledger.jsonl opens with a `carry` line (smoke total, reservation
             count, sha256 of the smoke ledger.jsonl) and L/total.json starts at the smoke total. Every provider
             call is reserved in L by beam_arm.mjs before it is sent; the reservation that would cross the cap is
             refused (exit 2) and the run stops.
  embed      one query embedding per eligible question (beam_arm.mjs embed-query, one process per conversation,
             attempt policy of §6); the vector is replayed to the five arms.
  ingest     every store (B and C), one process per store, --ingest-workers in parallel, largest first; ingest
             integrity per store (prepared content vs persisted chunks, one finite vector per chunk, >20-chunk files
             completed by vectorize()); then, in the same worker, the origin map of the store built on the eligible
             text and validated against chunk_text, coverage of every non-whitespace eligible character, and G5
             (C files in bijection with the canonical messages). A failed ingest process (exit other than 0 and 2)
             is retried as the search attempts are (at most three, waits 10 s and 60 s): the partial store is first
             finished by `ingest --resume` when the package's ingest had completed (no provider call), otherwise
             moved aside to STORE/discarded-<n>/ and ingested again (its calls stay in the ledger). Exit 2
             (integrity or ledger refusal) stops the run.
  search     every question x the five arms, trace on (scored) and trace off (parity), --workers in parallel; at
             most three attempts per search in fresh processes (120 s timeout, waits 10 s and 60 s; gates.
             run_attempts); G8 leg states (in the arm: fallback or SQL error = technical failure); store identity
             before/after (in the arm); trace on = off for every pair with both valid; every returned unit resolves
             to a mapped chunk (G5 chain). A trace-parity or chain failure is an integrity violation.

Every finished search appends one line to DIR/search-states.jsonl; every finished store and embedding batch to
DIR/ingest.jsonl and DIR/embed.jsonl. --resume reuses them: a store with a snapshot and a report is reused; a
search with a line is not run again (a technical failure is final: three attempts were spent); attempt
directories of searches interrupted without a line are moved to DIR/interrupted/ and the search runs again from its
first attempt. A heartbeat writes DIR/progress.json and one log line every 60 s (phase, counts, ledger total and
reservation rate). Writes DIR/full-report.json: gates, measurements and the state counts of every (question, arm),
including `not_executed`. Nothing in it reveals EC, ER, Hit or nDCG; scoring is score_full.py.

Launch sequence on the research host (the Gemini key only in the process environment; never written):
  download.py --verify RAW; parse_gold.py (compare with the pre-smoke parse); prepare.py --part primary --manifest
  results/ (this directory's committed manifests) --seed-file <the smoke's seed file>; then this script.
"""
from __future__ import annotations

import argparse
import concurrent.futures as cf
import hashlib
import json
import os
import shutil
import signal
import subprocess
import sys
import threading
import time
from pathlib import Path

import beam_core as bc
import gates as gt
import redaction as rd
import run_smoke as rs

HERE = Path(__file__).resolve().parent
ARMS = rs.ARMS
ARM_ENV = rs.ARM_ENV
PRIMARY_ARMS = ("B", "C-k10")
CAP_NUSD = 35_000_000_000  # US$ 35 (owner), integer nano-USD as ../lme-s/ledger.mjs
SMOKE_NUSD = 1_505_114_820  # the smoke ledger after run 3 (SMOKE.md §7: US$ 1.5051)
PRIMARY_CONVERSATIONS = 83
PRIMARY_QUESTIONS = 1443
PIN_SHA1 = "efa54660e7c4fa1c4ac91e6177f87d8e9ae46867"
PIN_INTEGRITY = "sha512-r2HJjSPdlpCJfLE13SqtcKxqZS6yrZuPTpi0QksKGwbLEbO9xaZcEso7OB4P0sGB3jqP4TKi6o5/tGSI8sJC3A=="


class Stop(Exception):
    pass


def now() -> str:
    return time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())


def log(msg: str) -> None:
    print(f"[{now()}] {msg}", flush=True)


# ------------------------------------------------------------------------------------------------------
# ledger: one reserving ledger, cap US$ 35, starting from the smoke's committed total


def init_ledger(ledger: Path, carry: Path | None, expect_carry_nusd: int = SMOKE_NUSD) -> dict:
    """Creates LEDGER from the smoke ledger CARRY (left untouched) or, when it exists, checks it. Returns its
    total. The carry line records the smoke total, its reservation count and the sha256 of its ledger.jsonl."""
    ledger = Path(ledger)
    if (ledger / "total.json").exists():
        tot = json.loads((ledger / "total.json").read_text())
        first = json.loads((ledger / "ledger.jsonl").read_text().splitlines()[0])
        if tot["cap_nusd"] != CAP_NUSD:
            raise Stop(f"ledger cap {tot['cap_nusd']} is not US$ 35")
        if first.get("op") != "carry" or first.get("nusd") != expect_carry_nusd:
            raise Stop("ledger does not open with the smoke carry")
        if tot["committed_nusd"] < expect_carry_nusd:
            raise Stop("ledger total below the smoke carry")
        return tot
    if carry is None:
        raise Stop("new ledger needs --carry-ledger (the smoke ledger)")
    carry = Path(carry)
    ct = json.loads((carry / "total.json").read_text())
    if ct["cap_nusd"] != CAP_NUSD:
        raise Stop(f"smoke ledger cap {ct['cap_nusd']} is not US$ 35")
    if ct["committed_nusd"] != expect_carry_nusd:
        raise Stop(f"smoke ledger total {ct['committed_nusd']} differs from the smoke's {expect_carry_nusd}")
    lines = (carry / "ledger.jsonl").read_bytes()
    reserved = sum(json.loads(l)["nusd"] for l in lines.splitlines() if l.strip() and json.loads(l).get("op") == "reserve")
    deltas = sum(json.loads(l).get("delta", 0) for l in lines.splitlines() if l.strip() and json.loads(l).get("op") == "reconcile")
    carried = sum(json.loads(l)["nusd"] for l in lines.splitlines() if l.strip() and json.loads(l).get("op") == "carry")
    if reserved + deltas + carried != ct["committed_nusd"]:
        raise Stop("smoke ledger.jsonl does not add up to its total.json")
    ledger.mkdir(parents=True, exist_ok=False)
    line = {"op": "carry", "nusd": ct["committed_nusd"], "reservations": ct["reservations"], "from": "smoke",
            "ledger_jsonl_sha256": hashlib.sha256(lines).hexdigest(), "t": time.time()}
    (ledger / "ledger.jsonl").write_text(json.dumps(line, sort_keys=True) + "\n")
    tot = {"cap_nusd": CAP_NUSD, "committed_nusd": ct["committed_nusd"], "reservations": 0}
    (ledger / "total.json").write_text(json.dumps(tot) + "\n")
    return tot


def ledger_total(ledger: Path | None) -> dict | None:
    if not ledger or not (Path(ledger) / "total.json").exists():
        return None
    for _ in range(5):
        try:
            return json.loads((Path(ledger) / "total.json").read_text())
        except (json.JSONDecodeError, FileNotFoundError):
            time.sleep(0.05)  # rewritten atomically by rename; a reader can still race the rename on some FS
    return None


# ------------------------------------------------------------------------------------------------------
# primary manifest


def check_manifest(index: dict, manifest: dict, root: Path, fixture: bool) -> dict:
    """ROOT/index.json must hold exactly the primary conversations of the manifest and, per conversation, its
    eligible questions (by qid in the scorer tables, by qkey in the query file)."""
    rows = [r for r in manifest["rows"] if r["part"] == "primary"]
    want_convs = {r["conversation"] for r in rows}
    want_q = {r["qid"] for r in rows if r["status"] == "eligible"}
    got_q, fails = set(), []
    if set(index) != want_convs:
        fails.append(f"conversations differ: extra {sorted(set(index) - want_convs)[:5]}, missing {sorted(want_convs - set(index))[:5]}")
    for ck, e in index.items():
        if e.get("part") != "primary":
            fails.append(f"{ck}: part {e.get('part')}")
        tabs = {arm: json.loads((root / "scorer" / f"{sk}.json").read_text()) for arm, sk in e["stores"].items()}
        qids = {q["qid"] for q in tabs["B"]["questions"]}
        if qids != {q["qid"] for q in tabs["C"]["questions"]}:
            fails.append(f"{ck}: B and C tables hold different questions")
        qkeys = [q["qkey"] for q in json.loads((root / "queries" / e["queries"]).read_text())]
        if sorted(qkeys) != sorted(q["qkey"] for q in tabs["B"]["questions"]) or len(qkeys) != e["questions"]:
            fails.append(f"{ck}: query file and scorer table differ")
        got_q |= qids
    if got_q != want_q:
        fails.append(f"eligible questions differ: extra {len(got_q - want_q)}, missing {len(want_q - got_q)}")
    res = {"conversations": len(index), "questions": len(got_q), "fails": fails}
    if not fixture and (len(index) != PRIMARY_CONVERSATIONS or len(got_q) != PRIMARY_QUESTIONS):
        fails.append(f"expected {PRIMARY_CONVERSATIONS} conversations / {PRIMARY_QUESTIONS} questions")
    res["pass"] = not fails
    return res


# ------------------------------------------------------------------------------------------------------
# process registry: an integrity stop kills every running child


class Procs:
    def __init__(self):
        self.lock = threading.Lock()
        self.live: set[subprocess.Popen] = set()
        self.stopping = threading.Event()

    def run(self, argv, env=None, capture_output=True, text=True, timeout=None, cwd=None):
        if self.stopping.is_set():
            raise Stop("stopping")
        p = subprocess.Popen(argv, env=env, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, cwd=cwd,
                             start_new_session=True)
        with self.lock:
            self.live.add(p)
        try:
            out, err = p.communicate(timeout=timeout)
        except subprocess.TimeoutExpired:
            self._kill(p)
            p.communicate()
            raise
        finally:
            with self.lock:
                self.live.discard(p)
        return subprocess.CompletedProcess(argv, p.returncode, out, err)

    @staticmethod
    def _kill(p):
        try:
            os.killpg(p.pid, signal.SIGKILL)
        except (ProcessLookupError, PermissionError):
            pass

    def kill_all(self):
        self.stopping.set()
        with self.lock:
            for p in list(self.live):
                self._kill(p)


def missing_vectors_only(report: dict) -> bool:
    """An ingest report whose only failures are chunks without a vector after vectorize()."""
    g3 = report.get("g3") or []
    return not report.get("errors") and bool(g3) and all("has no vector" in x for x in g3)


def node_argv(*args) -> list[str]:
    return [os.environ.get("NODE", "node"), str(HERE / "beam_arm.mjs"), *args]


# ------------------------------------------------------------------------------------------------------
# journal files (append-only, one JSON object per line)


def read_jsonl(p: Path) -> list[dict]:
    if not p.exists():
        return []
    out = []
    for ln in p.read_text().splitlines():
        if ln.strip():
            try:
                out.append(json.loads(ln))
            except json.JSONDecodeError:
                pass  # a line cut by a kill: the job has no line and runs again
    return out


class Journal:
    def __init__(self, path: Path):
        self.path = path
        self.lock = threading.Lock()

    def append(self, obj: dict) -> None:
        with self.lock, self.path.open("a") as f:
            f.write(json.dumps(obj, sort_keys=True, default=str) + "\n")
            f.flush()
            os.fsync(f.fileno())


def job_key(qk: str, arm: str, trace: bool) -> str:
    return f"{qk}.{arm}.{'t' if trace else 'n'}"


def pending_jobs(jobs: list[tuple], done: set[str]) -> list[tuple]:
    """jobs: (ck, sk, qk, arm, trace, qf). A job with a line in search-states.jsonl is final."""
    return [j for j in jobs if job_key(j[2], j[3], j[4]) not in done]


def search_jobs(root: Path, index: dict, out: Path) -> list[tuple]:
    jobs = []
    for ck, e in sorted(index.items()):
        for q in json.loads((root / "queries" / e["queries"]).read_text()):
            qf = out / "queries" / f"{q['qkey']}.json"
            if not qf.exists():
                qf.parent.mkdir(parents=True, exist_ok=True)
                qf.write_text(json.dumps(q, ensure_ascii=False))
            for arm, store_arm in ARMS.items():
                for trace in (True, False):
                    jobs.append((ck, e["stores"][store_arm], q["qkey"], arm, trace, qf))
    return jobs


def state_counts(index: dict, root: Path, states: dict[str, dict]) -> dict:
    """Per arm (trace on, the scored run) and for trace off: valid / technical_failure / not_executed."""
    out = {"scored": {}, "trace_off": {}, "primary_pairs": {"executed": 0, "not_executed": 0}}
    for ck, e in index.items():
        for q in json.loads((root / "queries" / e["queries"]).read_text()):
            pair_exec = True
            for arm in ARMS:
                for trace, bucket in ((True, "scored"), (False, "trace_off")):
                    s = states.get(job_key(q["qkey"], arm, trace), {}).get("state", "not_executed")
                    out[bucket].setdefault(arm, {}).setdefault(s, 0)
                    out[bucket][arm][s] += 1
                    if trace and arm in PRIMARY_ARMS and s not in ("valid", "technical_failure"):
                        pair_exec = False
            out["primary_pairs"]["executed" if pair_exec else "not_executed"] += 1
    return out


# ------------------------------------------------------------------------------------------------------


class Heartbeat(threading.Thread):
    def __init__(self, out: Path, ledger: Path | None, status: dict, every: float = 60.0):
        super().__init__(daemon=True)
        self.out, self.ledger, self.status, self.every = out, ledger, status, every
        self.halt = threading.Event()
        self.prev = None

    def beat(self):
        tot = ledger_total(self.ledger)
        t = time.monotonic()
        rate = None
        if tot and self.prev:
            dt = t - self.prev[0]
            rate = round((tot["reservations"] - self.prev[1]) / dt, 2) if dt > 0 else None
        if tot:
            self.prev = (t, tot["reservations"])
        snap = dict(self.status)
        snap.update({"t": now(), "ledger_usd": round(tot["committed_nusd"] / 1e9, 4) if tot else None,
                     "reservations_full": tot["reservations"] if tot else None, "reservations_per_s": rate})
        tmp = self.out / "progress.json.tmp"
        tmp.write_text(json.dumps(snap, indent=1, sort_keys=True) + "\n")
        tmp.replace(self.out / "progress.json")
        log("heartbeat " + json.dumps({k: snap.get(k) for k in ("phase", "stores_done", "stores_total", "searches_done",
                                                                   "searches_total", "ledger_usd", "reservations_per_s")}))

    def run(self):
        while not self.halt.wait(self.every):
            try:
                self.beat()
            except Exception as e:  # noqa: BLE001 - the heartbeat never stops the run
                log(f"heartbeat error {e!r}")


def run(a, rep: dict, procs: Procs, status: dict) -> dict:
    root, out = Path(a.root).resolve(), Path(a.out).resolve()
    out.mkdir(parents=True, exist_ok=True)
    ledger = Path(a.ledger).resolve() if a.ledger else None
    rep.update({"fixture": a.fixture, "gates": {}, "measure": {}, "started": now(), "resume": a.resume})
    index = json.loads((root / "index.json").read_text())
    sleep = (lambda s: None) if a.fixture else time.sleep

    # ---- preflight
    status["phase"] = "preflight"
    ver = json.loads((Path(a.pkg) / "package.json").read_text())["version"]
    pin = {"version": ver == "3.11.6"}
    if not a.fixture:
        pin["sha1"] = a.pack_sha1 == PIN_SHA1
        pin["integrity"] = a.pack_integrity == PIN_INTEGRITY
    ok, free = gt.disk_ok(root, floor=1 if a.fixture else gt.DISK_FLOOR)
    g0a = gt.g0_sanitizer()
    man = check_manifest(index, json.loads(Path(a.manifest).read_text()), root, a.fixture)
    rep["gates"]["preflight"] = {"package_pin": pin, "disk_ok": ok, "disk_free": free, "G0a": g0a["pass"], "manifest": man}
    if not all(pin.values()) or not ok or not g0a["pass"] or not man["pass"]:
        raise Stop("preflight")
    log(f"preflight: pin {pin}, disk free {free / 1e9:.1f} GB, G0a pass, manifest {man['conversations']} conversations / {man['questions']} questions")

    if a.raw:
        g0b = {}
        rows = {}
        for s in bc.SPLITS:
            ids = {ck.split(":")[1] for ck in index if ck.startswith(s + ":")}
            if ids:
                for r in bc.load_split(Path(a.raw) / bc.SPLIT_FILES[s]):
                    if str(r["conversation_id"]) in ids:
                        rows[f"{s}:{r['conversation_id']}"] = r
        work = out / "g0b"
        for ck in sorted(index):
            if ck not in rows:
                g0b[ck] = {"pass": False, "fails": ["conversation not in the raw data"]}
                continue
            g = gt.g0_drivers(rows[ck], conv_key=ck, workdir=work / ck.replace(":", "_"))
            g0b[ck] = {k: g[k] for k in ("pass", "fails", "leak_clean", "leak_injected_found")}
        shutil.rmtree(work, ignore_errors=True)
        rep["gates"]["G0b"] = {"pass": all(v["pass"] for v in g0b.values()), "conversations": len(g0b),
                               "failures": {ck: v["fails"] for ck, v in g0b.items() if not v["pass"]}}
        if not rep["gates"]["G0b"]["pass"]:
            raise Stop("G0 (b)")
        log(f"G0 (b): pass on {len(g0b)} conversations")
    elif not a.fixture:
        raise Stop("--raw is required outside --fixture (G0 (b) on every conversation)")

    sw_root = out / "switch-fixtures"
    shutil.rmtree(sw_root, ignore_errors=True)
    p = procs.run([os.environ.get("NODE", "node"), str(HERE / "switch_fixtures.mjs"), "run", "--pkg", str(a.pkg), "--root", str(sw_root)],
                  env=rs.base_env(True, key=False), timeout=600)
    rep["gates"]["switch_fixtures"] = {"pass": p.returncode == 0, "stdout_tail": p.stdout[-1500:], "stderr_tail": p.stderr[-800:]}
    if p.returncode != 0:
        raise Stop("switch fixtures")
    shutil.rmtree(sw_root, ignore_errors=True)
    log("switch fixtures: pass")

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
                                 "redacted_messages": sum(g["counts"]["redacted_messages"] for g in rg.values())}
    if not rep["gates"]["redaction"]["pass"]:
        raise Stop("redaction gate")
    log(f"redaction gate: pass ({rep['gates']['redaction']['redacted_messages']} redacted messages)")

    if not a.fixture:
        tot = init_ledger(ledger, Path(a.carry_ledger) if a.carry_ledger else None) if ledger else None
        if not tot:
            raise Stop("ledger not initialised")
        rep["gates"]["ledger"] = {"pass": True, "cap_usd": tot["cap_nusd"] / 1e9, "carry_usd": SMOKE_NUSD / 1e9,
                                  "at_start_usd": tot["committed_nusd"] / 1e9}
        log(f"ledger: cap US$ {tot['cap_nusd'] / 1e9:.2f}, at start US$ {tot['committed_nusd'] / 1e9:.4f} (smoke carry US$ {SMOKE_NUSD / 1e9:.4f})")

    if not a.resume:
        used = [sk for e in index.values() for sk in e["stores"].values()
                if any((root / "stores" / sk / f).exists() for f in ("nox.db", "snapshot.db", "ingest-report.json"))]
        if used or read_jsonl(out / "search-states.jsonl") or read_jsonl(out / "embed.jsonl"):
            raise Stop(f"root or output already used ({len(used)} stores touched): use --resume")

    def env_with_key():
        env = rs.base_env(a.fixture, key=True)
        if ledger:
            env["LME_LEDGER"] = str(ledger)
            env["LME_PHASE"] = "full"
        return env

    # ---- query embeddings, one per question
    status["phase"] = "embed"
    vec_dir = out / "vectors"
    vec_dir.mkdir(exist_ok=True)
    ej = Journal(out / "embed.jsonl")
    done_embed = {r["conversation"] for r in read_jsonl(out / "embed.jsonl") if r.get("state") == "valid"} if a.resume else set()
    emb_meas = {}
    emb_fail = []

    def embed_one(ck):
        e = index[ck]
        queries = json.loads((root / "queries" / e["queries"]).read_text())
        if ck in done_embed and all((vec_dir / f"{q['qkey']}.json").exists() for q in queries):
            return
        if emb_fail or procs.stopping.is_set():
            return
        if not gt.disk_ok(root, floor=1 if a.fixture else gt.DISK_FLOOR)[0]:
            emb_fail.append((ck, "disk floor"))
            return
        try:
            res = gt.run_attempts(lambda n: (node_argv("embed-query", "--pkg", str(a.pkg), "--queries", str(root / "queries" / e["queries"]),
                                                       "--out", str(vec_dir / f"{e['queries']}.{n}")) + (["--fixture"] if a.fixture else []),
                                             env_with_key()), sleep=sleep, run=procs.run)
        except Stop:
            return
        ej.append({"conversation": ck, "state": res["state"], "attempts": [{k: v for k, v in x.items() if k != "stderr_tail"} for x in res["attempts"]],
                   "scored_attempt": res["scored_attempt"], "t": now()})
        if res["state"] != "valid":
            emb_fail.append((ck, res["attempts"]))
            return
        data = json.loads((vec_dir / f"{e['queries']}.{res['scored_attempt']}").read_text())
        emb_meas[ck] = data["measure"]
        for q in data["queries"]:
            (vec_dir / f"{q['qkey']}.json").write_text(json.dumps(q))

    with cf.ThreadPoolExecutor(max_workers=a.ingest_workers) as ex:
        list(ex.map(embed_one, sorted(index)))
    if emb_fail:
        rep["gates"]["embed"] = {"pass": False, "failures": emb_fail[:5]}
        raise Stop("query embedding")
    n_q = sum(e["questions"] for e in index.values())
    vecs = [json.loads((vec_dir / f"{q['qkey']}.json").read_text()) for e in index.values()
            for q in json.loads((root / "queries" / e["queries"]).read_text())]
    rep["gates"]["embed"] = {"pass": len(vecs) == n_q and all(v["ok"] for v in vecs), "questions": len(vecs),
                             "model_endpoints": sorted({(v["model"], v["endpoint"]) for v in vecs}), "dims": sorted({v["dim"] for v in vecs})}
    rep["measure"]["embed"] = emb_meas
    if not rep["gates"]["embed"]["pass"]:
        raise Stop("query embedding")
    log(f"embed: {len(vecs)} query vectors ({len(emb_meas)} conversations embedded in this run)")

    # ---- ingest + origin map + G5, per store
    status["phase"] = "ingest"
    ij = Journal(out / "ingest.jsonl")
    contents_of = {}
    for ck, e in index.items():
        t = json.loads((root / "scorer" / f"{e['stores']['B']}.json").read_text())
        contents_of[ck] = rs._contents(root, e["stores"]["B"], t)
    sk_conv = {sk: ck for ck, e in index.items() for sk in e["stores"].values()}
    sks = sorted(sk_conv, key=lambda sk: (-len(json.loads((root / "stores" / sk / "store.json").read_text())["order"]), sk))
    maps_dir = out / "maps"
    maps_dir.mkdir(exist_ok=True)
    status.update({"stores_total": len(sks), "stores_done": 0})
    stop_reason: list[str] = []
    cnt_lock = threading.Lock()

    def set_aside(sdir: Path, note: str) -> Path:
        k = 1
        while (sdir / f"discarded-{k}").exists():
            k += 1
        dd = sdir / f"discarded-{k}"
        dd.mkdir()
        for f in sdir.iterdir():
            if f.is_file() and f.name != "store.json":
                f.rename(dd / f.name)
        (dd / "note.txt").write_text(note[-4000:])
        return dd

    def ingest_attempt(sk, n):
        """One attempt on store SK. Returns (how, process or None)."""
        sdir = root / "stores" / sk
        fx = ["--fixture"] if a.fixture else []
        resume = node_argv("ingest", "--resume", "--pkg", str(a.pkg), "--store", str(sdir), *fx)
        if (sdir / "snapshot.db").exists() and (sdir / "ingest-report.json").exists():
            r = json.loads((sdir / "ingest-report.json").read_text())
            if not r.get("errors") and not r.get("g3"):
                return "reused", None
            if missing_vectors_only(r):
                # an earlier attempt ended with chunks still without a vector (a provider failure inside
                # vectorize()): its database goes back to nox.db and `ingest --resume` completes the missing
                # vectors through the package's vectorize() (reserved), then reruns every check
                (sdir / "ingest-report.json").rename(sdir / f"ingest-report.missing-vectors.{n}.json")
                (sdir / "snapshot.db").rename(sdir / "nox.db")
                return "resumed-vectorize", procs.run(resume, env=env_with_key())
            raise Stop(f"store {sk} carries an integrity failure in its report")
        if (sdir / "nox.db").exists():
            # an earlier process ended inside this store: finish it without a provider call when the package's
            # ingest had completed; otherwise set the partial store aside and ingest again (its calls stay in the
            # ledger)
            p = procs.run(resume, env=env_with_key())
            if p.returncode == 0:
                return "resumed", p
            set_aside(sdir, f"ingest --resume exit {p.returncode}\n{p.stderr}")
        return "ingest", procs.run(node_argv("ingest", "--pkg", str(a.pkg), "--store", str(sdir), *fx), env=env_with_key())

    def ingest_one(sk):
        if procs.stopping.is_set():
            return sk, None
        sdir = root / "stores" / sk
        t0 = time.monotonic()
        attempts = []
        how, p = None, None
        for n in range(1, gt.MAX_ATTEMPTS + 1):
            if n > 1:
                sleep(gt.WAITS_S[n - 2])
            if procs.stopping.is_set():
                return sk, None
            if not gt.disk_ok(root, floor=1 if a.fixture else gt.DISK_FLOOR)[0]:
                stop_reason.append("disk floor")
                procs.kill_all()
                return sk, None
            try:
                how, p = ingest_attempt(sk, n)
            except Stop as e:
                if str(e) != "stopping":
                    attempts.append({"n": n, "how": "refused", "rc": gt.EXIT_INTEGRITY, "stderr_tail": str(e)})
                    break
                return sk, None
            if p is None:
                break
            r = json.loads((sdir / "ingest-report.json").read_text()) if (sdir / "ingest-report.json").exists() else {}
            rc = p.returncode
            if rc == 0 and (r.get("errors") or r.get("g3")):
                rc = gt.EXIT_INTEGRITY
            # chunks left without a vector after vectorize() are a provider failure, not a data violation: retried
            technical = rc == gt.EXIT_INTEGRITY and missing_vectors_only(r)
            attempts.append({"n": n, "how": how, "rc": rc, "missing_vectors_only": technical, "stderr_tail": p.stderr[-800:]})
            if rc == 0:
                break
            if (rc == gt.EXIT_INTEGRITY and not technical) or procs.stopping.is_set():
                break
        rec = {"store_key": sk, "conversation": sk_conv[sk], "how": how, "attempts": attempts, "wall_s": round(time.monotonic() - t0, 3), "t": now()}
        ok_ingest = how == "reused" or (attempts and attempts[-1]["rc"] == 0)
        if not ok_ingest:
            last = attempts[-1] if attempts else {}
            rec["state"] = "integrity" if last.get("rc") == gt.EXIT_INTEGRITY and not last.get("missing_vectors_only") else "technical_failure"
            ij.append(rec)
            if not procs.stopping.is_set():
                stop_reason.append(f"ingest {rec['state']} on store {sk}")
                procs.kill_all()
            return sk, rec
        r = json.loads((sdir / "ingest-report.json").read_text())
        rec.update({"chunks": r.get("chunks"), "files": r.get("files"), "measure": r.get("measure"), "inline": r.get("inline"),
                    "vectorize": r.get("vectorize"), "snapshot_bytes": r.get("snapshot_bytes"),
                    "chunks_per_file_hist": rs._hist(r.get("chunks_per_file", {}))})
        mp = maps_dir / f"{sk}.json"
        if how == "reused" and mp.exists():
            m = json.loads(mp.read_text())
        else:
            m = rs.check_map(root, sk, contents_of[sk_conv[sk]])
            mp.write_text(json.dumps(m))
        bad = "integrity" in m or m.get("uncovered_non_ws_chars") or m.get("bijection") is False
        rec["origin_map"] = {k: m.get(k) for k in ("integrity", "uncovered_non_ws_chars", "bijection", "chunks", "files")}
        rec["state"] = "integrity" if bad else "valid"
        ij.append(rec)
        if bad and not procs.stopping.is_set():
            stop_reason.append(f"origin map on store {sk}")
            procs.kill_all()
        with cnt_lock:
            status["stores_done"] = status.get("stores_done", 0) + 1
            nd = status["stores_done"]
        log(f"store {nd}/{len(sks)} {sk} ({rec['conversation']}, {json.loads((sdir / 'store.json').read_text())['arm_store']}): "
            f"{how}, {rec.get('chunks')} chunks, {rec['wall_s']} s, map {'ok' if not bad else 'FAIL'}")
        return sk, rec

    t0 = time.monotonic()
    ing = {}
    ex = cf.ThreadPoolExecutor(max_workers=a.ingest_workers)
    try:
        futs = [ex.submit(ingest_one, sk) for sk in sks]
        for f in cf.as_completed(futs):
            sk, rec = f.result()
            if rec is not None:
                ing[sk] = rec
    finally:
        ex.shutdown(wait=True, cancel_futures=True)
    rep["measure"]["ingest"] = ing
    rep["measure"]["ingest_wall_s"] = round(time.monotonic() - t0, 3)
    rep["measure"]["ingest_workers"] = a.ingest_workers
    bad_ing = {sk: v.get("state") for sk, v in ing.items() if v.get("state") != "valid"}
    rep["gates"]["ingest"] = {"pass": not bad_ing and len(ing) == len(sks), "stores": len(ing), "of": len(sks), "failures": bad_ing}
    rep["gates"]["origin_map"] = {"pass": all(v.get("origin_map") and v["state"] == "valid" for v in ing.values()) and len(ing) == len(sks),
                                  "stores": sum(1 for v in ing.values() if v.get("origin_map"))}
    if stop_reason or not rep["gates"]["ingest"]["pass"]:
        raise Stop(stop_reason[0] if stop_reason else "ingest")
    log(f"ingest: {len(ing)} stores valid, wall {rep['measure']['ingest_wall_s']} s")

    # ---- searches
    status["phase"] = "search"
    chunk_ids = {sk: set(json.loads((maps_dir / f"{sk}.json").read_text())["chunk_ids"]) for sk in sks}
    jobs = search_jobs(root, index, out)
    sj = Journal(out / "search-states.jsonl")
    prior = {job_key(r["qkey"], r["arm"], r["trace"]): r for r in read_jsonl(out / "search-states.jsonl")} if a.resume else {}
    att_root = out / "attempts"
    att_root.mkdir(exist_ok=True)
    todo = pending_jobs(jobs, set(prior))
    # attempt directories of searches interrupted without a line: moved aside, the search runs again from attempt 1
    todo_keys = {job_key(j[2], j[3], j[4]) for j in todo}
    moved = 0
    for d in list(att_root.iterdir()):
        if d.name.rsplit(".", 1)[0] in todo_keys:
            dest = out / "interrupted" / f"{d.name}.{int(time.time())}"
            dest.parent.mkdir(exist_ok=True)
            d.rename(dest)
            moved += 1
    rep["measure"]["interrupted_attempt_dirs_moved"] = moved
    status.update({"searches_total": len(jobs), "searches_done": len(jobs) - len(todo)})
    log(f"search: {len(jobs)} searches, {len(jobs) - len(todo)} already final, {len(todo)} to run, {moved} interrupted attempt dirs moved")
    states = dict(prior)
    st_lock = threading.Lock()

    def one(job):
        ck, sk, qk, arm, trace, qf = job
        if procs.stopping.is_set():
            return job, None
        if not gt.disk_ok(root, floor=1 if a.fixture else gt.DISK_FLOOR)[0]:
            stop_reason.append("disk floor")
            procs.kill_all()
            return job, None
        jk = job_key(qk, arm, trace)

        def cmd(n):
            env = rs.base_env(a.fixture, key=False)
            env.update(ARM_ENV[arm])
            d = att_root / f"{jk}.{n}"
            if trace:
                env["NOX_SEARCH_TRACE"] = str(d / "trace.jsonl")
            argv = node_argv("search", "--pkg", str(a.pkg), "--store", str(root / "stores" / sk), "--out", str(d), "--arm", arm,
                             "--vector", str(vec_dir / f"{qk}.json"), "--query", str(qf))
            return argv + (["--fixture"] if a.fixture else []) + ([] if trace else ["--notrace"]), env
        try:
            res = gt.run_attempts(cmd, sleep=sleep, run=procs.run)
        except Stop:
            return job, None
        for n in range(1, len(res["attempts"]) + 1):
            for ext in ("", "-wal", "-shm", "-journal"):
                (att_root / f"{jk}.{n}" / f"nox.db{ext}").unlink(missing_ok=True)
        if procs.stopping.is_set() and res["state"] != "valid":
            return job, None  # killed by the stop: not a technical failure, the search stays not_executed
        line = {"qkey": qk, "arm": arm, "trace": trace, "conversation": ck, "store_key": sk, "state": res["state"],
                "scored_attempt": res["scored_attempt"], "attempts": [{k: v for k, v in x.items() if k != "stderr_tail"} for x in res["attempts"]],
                "t": now()}
        if res["state"] == "valid":
            r = json.loads((att_root / f"{jk}.{res['scored_attempt']}" / "result.json").read_text())
            line.update({"legs": r["legs"], "returned": r["returned"], "search_ms": r["search_ms"], "unit_ids": [u["id"] for u in r["units"]],
                         "vector_sha256": r["vector_sha256"]})
            if any(u not in chunk_ids[sk] for u in line["unit_ids"]):
                line["state"] = "integrity"
                line["integrity"] = "G5 chain: a returned unit has no origin map"
        else:
            line["stderr_tail"] = res["attempts"][-1]["stderr_tail"][-400:]
        with st_lock:
            other = states.get(job_key(qk, arm, not trace))
            if line["state"] == "valid" and other and other.get("state") == "valid" and other["unit_ids"] != line["unit_ids"]:
                line["state"] = "integrity"
                line["integrity"] = "trace on != trace off"
            states[jk] = line
            status["searches_done"] = status.get("searches_done", 0) + 1
        sj.append(line)
        if line["state"] == "integrity" and not procs.stopping.is_set():
            stop_reason.append(f"search integrity: {jk}: {line.get('integrity') or line.get('stderr_tail', '')[-200:]}")
            procs.kill_all()
        return job, line

    t0 = time.monotonic()
    ex = cf.ThreadPoolExecutor(max_workers=a.workers)
    try:
        futs = [ex.submit(one, j) for j in todo]
        for f in cf.as_completed(futs):
            f.result()
    finally:
        ex.shutdown(wait=True, cancel_futures=True)
    search_wall = time.monotonic() - t0
    counts = state_counts(index, root, states)
    vals = [s for s in states.values() if s.get("state") == "valid"]
    ms = sorted(s["search_ms"] for s in vals)
    legs = {}
    for s in vals:
        k = f"{s['legs']['fts']}/{s['legs']['dense']}"
        legs[k] = legs.get(k, 0) + 1
    rep["gates"]["search"] = {"pass": not stop_reason and counts["primary_pairs"]["not_executed"] == 0
                              and not any(s.get("state") == "integrity" for s in states.values()),
                              "states": counts, "leg_states": legs, "searches": len(jobs),
                              "integrity": [k for k, s in states.items() if s.get("state") == "integrity"][:10]}
    rep["measure"]["search"] = {"wall_s": round(search_wall, 3), "workers": a.workers, "search_ms_median": ms[len(ms) // 2] if ms else None,
                                "search_ms_p95": ms[int(len(ms) * 0.95)] if ms else None,
                                "attempts_over_one": sum(1 for s in states.values() if len(s.get("attempts", [])) > 1)}
    if stop_reason:
        raise Stop(stop_reason[0])
    log(f"search: done, primary pairs {counts['primary_pairs']}, wall {round(search_wall)} s")
    return rep


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--root", required=True)
    ap.add_argument("--pkg", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--manifest", required=True, help="results/primary-manifest.json")
    ap.add_argument("--ledger")
    ap.add_argument("--carry-ledger", help="the smoke ledger (read only) that starts a new ledger")
    ap.add_argument("--raw", help="pinned BEAM parquet directory (G0 (b) on every conversation)")
    ap.add_argument("--pack-sha1")
    ap.add_argument("--pack-integrity")
    ap.add_argument("--fixture", action="store_true")
    ap.add_argument("--workers", type=int, default=6, help="parallel search processes")
    ap.add_argument("--ingest-workers", type=int, default=4, help="stores ingested in parallel")
    ap.add_argument("--resume", action="store_true")
    ap.add_argument("--heartbeat-s", type=float, default=60.0)
    a = ap.parse_args()
    a.pkg = str(Path(a.pkg).resolve())
    out = Path(a.out).resolve()
    out.mkdir(parents=True, exist_ok=True)
    rep: dict = {}
    status: dict = {"phase": "start"}
    procs = Procs()
    hb = Heartbeat(out, Path(a.ledger).resolve() if a.ledger else None, status, a.heartbeat_s)
    hb.start()

    def on_term(signum, _frame):
        procs.kill_all()
        raise Stop(f"signal {signum} (external interruption)")
    signal.signal(signal.SIGTERM, on_term)
    signal.signal(signal.SIGHUP, on_term)
    try:
        run(a, rep, procs, status)
        rep["result"] = "pass" if all(g.get("pass", True) for g in rep["gates"].values() if isinstance(g, dict)) else "fail"
    except Stop as e:
        rep["result"] = f"stopped: {e}"
    except KeyboardInterrupt:
        procs.kill_all()
        rep["result"] = "stopped: interrupted"
    finally:
        hb.halt.set()
        status["phase"] = "end"
        rep["finished"] = now()
        tot = ledger_total(Path(a.ledger).resolve() if a.ledger else None)
        if tot:
            rep["measure"]["ledger_total"] = tot
        try:
            hb.beat()
        except Exception:  # noqa: BLE001
            pass
        (out / "full-report.json").write_text(json.dumps(rep, indent=1, sort_keys=True, default=str) + "\n")
    log(f"result: {rep['result']}")
    print(json.dumps({"result": rep["result"]}), flush=True)
    return 0 if rep["result"] == "pass" else 1


if __name__ == "__main__":
    sys.exit(main())
