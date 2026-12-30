#!/usr/bin/env python3
"""Test double of the two adapters: same command line, journal and call log, no network. Behaviour comes from the
JSON file in FAKE_PLAN: pay_log, tokens (per paid turn), hang {unit, turn}, faults {"<history>:<arm>": kind}."""
import argparse
import json
import os
import sys
import time
from pathlib import Path

import journal

p = argparse.ArgumentParser()
p.add_argument("step")
for name in ("arm", "store", "out", "calls", "journal", "turns", "docs", "queries"):
    p.add_argument(f"--{name}")
p.add_argument("--budget", type=float)
p.add_argument("--chars-per-token", type=float)
a = p.parse_args()

plan = json.loads(Path(os.environ["FAKE_PLAN"]).read_text())
store = Path(a.store)
hid = int(store.parents[1].name[1:])
unit = f"{hid}:{a.arm}"
fault = plan.get("faults", {}).get(unit)
tokens = plan.get("tokens", 1000)
spent = 0.0


def pay(what, tokens=tokens):
    global spent
    cid = plan.get("fixed_cid") or f"{os.getpid()}-{what}-{time.time_ns()}"
    journal.append(a.calls, {"cid": cid, "phase": "start", "kind": "llm", "bytes": 4000})
    hang = plan.get("hang")
    if hang and [unit, what] == [hang["unit"], hang["turn"]] and not Path(hang["marker"]).exists():
        Path(hang["marker"]).write_text(str(os.getpid()))
        time.sleep(120)  # the request is in flight when the test kills the job
    journal.append(plan["pay_log"], {"unit": unit, "what": what})
    record = {"kind": "llm", "model": "gpt-5.4-mini-2026-03-17", "status": 200, "in": tokens, "cached": 0, "out": 0,
              "ms": 1}
    journal.append(a.calls, {"cid": cid, "phase": "end", **record})
    spent += tokens * 0.75e-6


print("key in use:", os.environ.get("GEMINI_API_KEY"), flush=True)
if fault == "crash":
    print("adapter blew up")
    sys.exit(1)
if a.step == "ingest":
    items = json.loads(Path(a.docs or a.turns).read_text())
    print("first item:", json.dumps(items[0]), flush=True)  # dataset text reaches logs, never the deposit
    done = {r["turn"]: r for r in journal.read(a.journal)}
    store.mkdir(parents=True, exist_ok=True)
    per_turn = []
    for i in range(len(items)):
        if i in done:
            per_turn.append(done[i])
            continue
        if a.budget is not None and spent >= a.budget:
            sys.exit(journal.BUDGET_EXIT)
        pay(i)
        failed = fault == "incomplete" and i == 1
        rec = {"turn": i, "attempts": 3 if failed else 1, "error": "Boom" if failed else None, "failed": failed,
               "events": [] if failed else [{"id": f"m{hid}-{i}", "event": "ADD"}], "ms": 2, "text": items[i]}
        journal.append(a.journal, rec)
        per_turn.append(rec)
    stored = 0 if fault == "empty" else sum(not r["failed"] for r in per_turn)
    (store / "data").write_text(json.dumps(items))
    out = {"arm": a.arm, "turns": len(items), "per_turn": per_turn, "config": {"arm": a.arm}, "leak": items,
           "store": {"records": stored, "turns_with_record": stored, "chunks_without_vector": 0}}
else:
    big = plan.get("big_search", {})
    pay("search", big.get("tokens", tokens) if big.get("unit") == unit else tokens)
    queries = json.loads(Path(a.queries).read_text())
    results = [{"id": f"m{hid}-{i}", "turns": [i], "score": 1.0, "text": queries[0]["query"]} for i in (1, 0, 2)]
    out = {"arm": a.arm, "config": {}, "queries": [{
        "qkey": "question", "attempts": 3 if fault == "search_error" else 1, "query": queries[0]["query"],
        "error": "Timeout" if fault == "search_error" else None,
        "results": [] if fault in ("search_error", "no_results") else results}]}
journal.write_atomic(a.out, json.dumps(out))
bad = plan.get("bad_output", {})  # rc 0 with an output that cannot be used
if [bad.get("unit"), bad.get("step")] == [unit, a.step]:
    seen = Path(bad["counter"])
    n = len(seen.read_text()) if seen.exists() else 0
    if n < bad["times"]:
        seen.write_text("x" * (n + 1))
        Path(a.out).write_text(bad["text"])
if fault == "output_then_fail":
    sys.exit(1)
