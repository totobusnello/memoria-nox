"""Gates and execution states of the BEAM confirmation study (PROTOCOL.md v2.1 §2 G0, §6).

  g0_sanitizer()                 fixture (a): matching, divergent and absent markers, whitespace, counts
  g0_drivers(row)                fixture (b): perturbing every non-ingested field (message ids permuted,
                                 question_type, time_anchor, source_chat_ids, questions, answers, rubrics,
                                 `index` changed together with its marker) leaves both arms' ingest inputs
                                 byte-identical; an id injected into a path, file name, metadata or payload
                                 is detected by leak_scan()
  smoke_draw(kept)               §6: 2 conversations per split, ids sorted numerically,
                                 rng = numpy.random.default_rng(42) reused across splits in split order
  run_attempts(fn)               §6 states: at most three attempts in fresh processes, 120 s timeout each,
                                 10 s before the second and 60 s before the third; first valid scored;
                                 an integrity violation stops the study at once
  disk_ok(path)                  disk floor 20 GB
"""
from __future__ import annotations

import copy
import shutil
import subprocess
import time
from pathlib import Path

import numpy as np

import beam_core as bc
import stores as st

DISK_FLOOR = 20 * 1024 ** 3
TIMEOUT_S = 120
WAITS_S = (10, 60)
MAX_ATTEMPTS = 3
EXIT_INTEGRITY = 2
EXIT_TECHNICAL = 4


# ------------------------------------------------------------------------------------------------------
# G0 (a)

SANITIZER_CASES = [
    # (content, index, expected sanitized, expected kind)
    ("Hello there ->-> 1,1", "1,1", "Hello there", "own"),
    ("Hello there\n  ->->  3,7  \n", "3,7", "Hello there", "own"),
    ("Hello there ->-> 2,5", "1,1", "Hello there", "divergent"),
    ("Hello there ->-> 2,5", None, "Hello there", "divergent"),
    ("Hello there", "1,1", "Hello there", None),
    ("A ->-> 1,1 in the middle stays", "1,1", "A ->-> 1,1 in the middle stays", None),
    ("ends with arrow ->->", "1,1", "ends with arrow ->->", None),
    ("tabs\t->->\t4,4", "4,4", "tabs", "own"),
]


def g0_sanitizer() -> dict:
    fails = []
    for content, index, want, kind in SANITIZER_CASES:
        got, k = bc.sanitize(content, index)
        if got != want or k != kind:
            fails.append({"content": content, "got": got, "kind": k})
    chat = [[{"content": c, "index": i, "role": "user", "id": n, "question_type": None, "time_anchor": None}
             for n, (c, i, _, _) in enumerate(SANITIZER_CASES)]]
    s = bc.canonical_stream(chat)
    want_counts = {"marker_own": sum(1 for x in SANITIZER_CASES if x[3] == "own"),
                   "marker_divergent": sum(1 for x in SANITIZER_CASES if x[3] == "divergent")}
    got_counts = {k: s.counts[k] for k in want_counts}
    if got_counts != want_counts:
        fails.append({"counts": got_counts, "expected": want_counts})
    return {"gate": "G0a", "pass": not fails, "cases": len(SANITIZER_CASES), "fails": fails}


# ------------------------------------------------------------------------------------------------------
# G0 (b)


def _ingest_inputs(row: dict, seed: str, conv_key: str) -> dict[str, bytes]:
    stream = bc.canonical_stream(row["chat"])
    return {a: st.ingest_bytes(st.build_store(stream, a, seed, conv_key)) for a in ("B", "C")}


def perturbations(row: dict) -> dict[str, dict]:
    """Variants of a conversation row that differ only in fields that must not reach the ingest."""
    out = {}
    r = copy.deepcopy(row)
    ids = [m["id"] for b in r["chat"] for m in b]
    perm = ids[1:] + ids[:1]
    k = 0
    for b in r["chat"]:
        for m in b:
            m["id"] = perm[k] + 100000
            k += 1
    out["message_ids_permuted"] = r
    r = copy.deepcopy(row)
    for b in r["chat"]:
        for m in b:
            m["question_type"] = "followup_question" if m.get("question_type") != "followup_question" else "main_question"
    out["question_type"] = r
    r = copy.deepcopy(row)
    for b in r["chat"]:
        for m in b:
            m["time_anchor"] = "January-01-1999" if m.get("time_anchor") is None else None
    out["time_anchor"] = r
    r = copy.deepcopy(row)
    pq = bc.probing(r)
    for qs in pq.values():
        for q in qs:
            q["question"] = "PERTURBED " + q.get("question", "")
            q["answer"] = "PERTURBED"
            q["rubric"] = ["PERTURBED"]
            if "source_chat_ids" in q:
                q["source_chat_ids"] = [0]
    r["probing_questions"] = repr(pq)
    out["questions_answers_rubrics_gold"] = r
    r = copy.deepcopy(row)
    for b in r["chat"]:
        for m in b:
            mm = bc.MARKER.search(m["content"])
            if mm and m.get("index") is not None and f"{mm.group(1)},{mm.group(2)}" == m["index"]:
                m["index"] = "98,99"
                m["content"] = m["content"][: mm.start()] + " ->-> 98,99"
    out["index_and_marker_together"] = r
    return out


def leak_scan(store_dir: Path, tokens: list[str]) -> list[str]:
    """Every path, file name and file byte under a store (and its store.json) scanned for the tokens."""
    hits = []
    for p in sorted(Path(store_dir).rglob("*")):
        rel = str(p.relative_to(store_dir))
        for t in tokens:
            if t in rel:
                hits.append(f"path:{rel}:{t}")
        if p.is_file() and p.suffix in (".md", ".json"):
            data = p.read_text(encoding="utf-8")
            for t in tokens:
                if t in data:
                    hits.append(f"content:{rel}:{t}")
    return hits


def g0_drivers(row: dict, seed: str = "g0-seed", conv_key: str = "fixture:1", workdir: Path | None = None) -> dict:
    base = _ingest_inputs(row, seed, conv_key)
    fails = []
    for name, r in perturbations(row).items():
        got = _ingest_inputs(r, seed, conv_key)
        for a in ("B", "C"):
            if got[a] != base[a]:
                fails.append(f"{name}: {a} ingest input changed")
    res = {"gate": "G0b", "pass": not fails, "fails": fails, "perturbations": sorted(perturbations(row))}
    if workdir is not None:
        # leak detection: sentinel ids must not appear; an injected one must be found
        sentinel = [f"SENTINEL{m['id']}X" for b in row["chat"] for m in b]
        stream = bc.canonical_stream(row["chat"])
        clean = st.write_store(Path(workdir) / "clean", st.build_store(stream, "C", seed, conv_key))
        res["leak_clean"] = leak_scan(clean, sentinel)
        bad = st.build_store(stream, "C", seed, conv_key + ":inj")
        bad["files"][0]["key"] = bad["files"][0]["key"][:4] + sentinel[0]
        bad["files"][1]["text"] = bad["files"][1]["text"] + sentinel[1]
        injected = st.write_store(Path(workdir) / "inj", bad)
        meta = injected / "store.json"
        meta.write_text(meta.read_text().replace('"arm_store"', f'"x_{sentinel[2]}": 1, "arm_store"'))
        hits = leak_scan(injected, sentinel)
        res["leak_injected_found"] = sorted({h.split(":")[0] for h in hits})
        if res["leak_clean"] or set(res["leak_injected_found"]) != {"path", "content"}:
            res["pass"] = False
            fails.append("leak scan")
    return res


# ------------------------------------------------------------------------------------------------------
# smoke draw, attempts, disk


def smoke_draw(kept: dict[str, list[str]], seed: int = 42) -> dict[str, list[str]]:
    rng = np.random.default_rng(seed)
    out = {}
    for s in bc.SPLITS:
        ids = sorted(kept[s], key=int)
        out[s] = [str(x) for x in rng.choice(np.array(ids, dtype=object), 2, replace=False)]
    return out


def run_attempts(cmd_for_attempt, sleep=time.sleep, run=subprocess.run, timeout=TIMEOUT_S) -> dict:
    """cmd_for_attempt(n) -> (argv, env) for attempt n (1-based; a fresh process each). Returns
    {state, attempts: [...], scored_attempt}. Exit 2 = integrity violation: state "integrity" (the caller
    stops the study). A timeout or any other exit is a failed attempt."""
    attempts = []
    for n in range(1, MAX_ATTEMPTS + 1):
        if n > 1:
            sleep(WAITS_S[n - 2])
        argv, env = cmd_for_attempt(n)
        t0 = time.monotonic()
        try:
            p = run(argv, env=env, capture_output=True, text=True, timeout=timeout)
            rc = p.returncode
            err = p.stderr[-2000:] if p.stderr else ""
        except subprocess.TimeoutExpired:
            rc, err = None, "timeout"
        attempts.append({"n": n, "rc": rc, "s": round(time.monotonic() - t0, 3), "stderr_tail": err})
        if rc == 0:
            return {"state": "valid", "attempts": attempts, "scored_attempt": n}
        if rc == EXIT_INTEGRITY:
            return {"state": "integrity", "attempts": attempts, "scored_attempt": None}
    return {"state": "technical_failure", "attempts": attempts, "scored_attempt": None}


def disk_ok(path: Path, floor: int = DISK_FLOOR) -> tuple[bool, int]:
    free = shutil.disk_usage(path).free
    return free >= floor, free
