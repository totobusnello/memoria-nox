#!/usr/bin/env python3
"""Offline smoke of the full run with the REAL adapters (released nox-mem, Mem0) on synthetic histories, providers
answered locally, processes killed with SIGKILL in the middle and resumed. Research host only:

  unshare -n venv/bin/python smoke_full.py --root NEW_DIR --pkg pkg/node_modules/nox-mem

`unshare -n` removes the network, so no request can leave. No key and no dataset text is used."""
import argparse
import collections
import hashlib
import json
import os
import shutil
import signal
import subprocess
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
TURNS = 6

PY_SHIM = '''
import base64, hashlib, json, os, runpy, sys, time
from pathlib import Path
CONTROL = Path(@CONTROL@)
os.environ["HF_HUB_OFFLINE"] = "1"  # the model cache is local; without a network the lookups only retry

def count():
    """Every provider request is counted; one of them, once, never answers."""
    with open(CONTROL / "requests", "a") as f:
        f.write("x")
    hang = CONTROL / "hang"
    if hang.exists() and (CONTROL / "requests").stat().st_size >= int(hang.read_text()):
        hang.unlink()
        (CONTROL / "hung").write_text("1")
        time.sleep(300)

def vector(text, dims):
    seed = hashlib.sha256(text.encode()).digest()
    return [(seed[i % 32] + 64) / 320 for i in range(dims)]  # all positive: cosine above the threshold

def answer(host, path, body):
    if host == "generativelanguage.googleapis.com":
        items = body.get("requests") or [body]
        vs = [{"values": vector(json.dumps(r.get("content")), 3072)} for r in items]
        return {"embeddings": vs} if "batch" in path else {"embedding": vs[0]}
    if path.endswith("/embeddings"):
        inputs = body["input"] if isinstance(body["input"], list) else [body["input"]]
        return {"object": "list", "model": body["model"], "usage": {"prompt_tokens": 5, "total_tokens": 5},
                "data": [{"object": "embedding", "index": i, "embedding": vector(str(t), 1536)}
                         for i, t in enumerate(inputs)]}
    fact = "Fact " + hashlib.sha256(json.dumps(body["messages"]).encode()).hexdigest()[:12]
    return {"id": "x", "object": "chat.completion", "created": 0, "model": body["model"],
            "choices": [{"index": 0, "finish_reason": "stop", "message": {"role": "assistant",
                         "content": json.dumps({"memory": [{"id": "0", "text": fact}]})}}],
            "usage": {"prompt_tokens": 1000, "completion_tokens": 10, "total_tokens": 1010}}

for name in ("httpx", "httpx2"):
    try:
        mod = __import__(name)
    except ImportError:
        continue
    def send(client, request, *a, _mod=mod, **kw):
        if request.url.host not in ("api.openai.com", "generativelanguage.googleapis.com"):
            raise _mod.ConnectError("offline smoke", request=request)
        count()
        return _mod.Response(200, json=answer(request.url.host, request.url.path, json.loads(request.content)),
                             request=request)
    mod.Client.send = send

script = sys.argv[1]
sys.argv = sys.argv[1:]
sys.path.insert(0, os.path.dirname(script))
runpy.run_path(script, run_name="__main__")
'''

NODE_SHIM = '''
import crypto from "node:crypto";
import fs from "node:fs";
const control = @CONTROL@;
const vector = (text) => {
  const seed = crypto.createHash("sha256").update(text).digest();
  return Array.from({ length: 3072 }, (_, i) => (seed[i % 32] + 64) / 320);
};
globalThis.fetch = async (url, init) => {
  const u = new URL(String(url));
  if (u.hostname !== "generativelanguage.googleapis.com") throw new Error("offline smoke");
  fs.appendFileSync(`${control}/requests`, "x");
  if (fs.existsSync(`${control}/hang`)
      && fs.statSync(`${control}/requests`).size >= Number(fs.readFileSync(`${control}/hang`, "utf8"))) {
    fs.unlinkSync(`${control}/hang`);
    fs.writeFileSync(`${control}/hung`, "1");
    await new Promise((r) => setTimeout(r, 300000));
  }
  const body = JSON.parse(init.body);
  const items = body.requests ?? [body];
  const values = items.map((r) => ({ values: vector(JSON.stringify(r.content)) }));
  return new Response(JSON.stringify(body.requests ? { embeddings: values } : { embedding: values[0] }),
    { status: 200, headers: { "content-type": "application/json" } });
};
'''

DRIVER = '''
import sys
import run_full

real = run_full.Run.command
def command(self, arm, step, base, d, cpt):
    cmd, env = real(self, arm, step, base, d, cpt)
    if arm == "N":
        cmd = [cmd[0], "--import", @NODE_SHIM@, *cmd[1:]]
    else:
        cmd = [cmd[0], @PY_SHIM@, *cmd[1:]]
    return cmd, env
run_full.Run.command = command
run_full.Run.preflight = lambda self: None
run_full.Run.count_tokens = lambda self, text: len(text) // 4
a = run_full.parser().parse_args()
sys.exit(run_full.Run(a).main())
'''


def setup(root: Path) -> None:
    """A copy of the code whose manifest.json describes synthetic histories, so the driver runs in real mode."""
    code, data, control = root / "code", root / "data", root / "control"
    shutil.copytree(HERE, code, ignore=shutil.ignore_patterns("__pycache__", ".*"))
    data.mkdir()
    control.mkdir()
    names = ["Alice", "Bruno", "Carla", "Diego", "Elena", "Fabio"]
    items = [{"tid": i, "message_list": [{"user": f"{names[t]} told me about Project {i}{t} in Lisbon.",
                                          "agent": f"Noted, {names[t]} and Project {i}{t}."} for t in range(TURNS)],
              "QA": {"question": f"What did {names[i]} say about Project {i}{i} in Lisbon?", "target_step_id": [i]}}
             for i in range(3)]
    raw = json.dumps({"simple": {"g": items}}).encode()
    (data / "FirstAgentDataLowLevel_multiple_0.json").write_bytes(raw)
    rows = [{"id": i, "tid": i, "category": "simple", "gold": [i], "turns": TURNS} for i in range(3)]
    (code / "manifest.json").write_text(json.dumps(
        {"source_sha256": hashlib.sha256(raw).hexdigest(), "retained": rows, "sample_ids": [0, 1, 2]}))
    sys.path.insert(0, str(code))
    import run_full  # the copy: its hashes are those of the synthetic manifest
    (root / "DEPOSIT.json").write_text(json.dumps(
        {"doi": "10.0000/smoke", "date": "2026-12-30", "protocol_sha256": run_full.sha_file(code / "PROTOCOL.md"),
         "code_sha256": run_full.hashes(run_full.FROZEN)}))
    (code / "py_shim.py").write_text(PY_SHIM.replace("@CONTROL@", repr(str(control))))
    (code / "node_shim.mjs").write_text(NODE_SHIM.replace("@CONTROL@", json.dumps(str(control))))
    (code / "smoke_driver.py").write_text(DRIVER.replace("@NODE_SHIM@", repr(str(code / "node_shim.mjs")))
                                          .replace("@PY_SHIM@", repr(str(code / "py_shim.py"))))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--root", required=True, type=Path)
    ap.add_argument("--pkg", required=True, type=Path)
    # request numbers at which the job is killed: they land in the ingestion of different arms
    ap.add_argument("--kill-at", type=int, nargs="*", default=[3, 11, 22, 40, 61, 75])
    a = ap.parse_args()
    root = a.root.resolve()
    root.mkdir(parents=True)
    setup(root)
    env = {**os.environ, "GEMINI_API_KEY": "smoke-gemini-key", "OPENAI_API_KEY": "smoke-openai-key"}
    cmd = [sys.executable, str(root / "code" / "smoke_driver.py"), "--data", str(root / "data"), "--work",
           str(root / "work"), "--pkg", str(a.pkg.resolve()), "--deposit", str(root / "DEPOSIT.json")]
    control, kills = root / "control", 0
    log = open(root / "console.log", "a")
    for point in [*a.kill_at, None]:
        if point is not None:
            (control / "hang").write_text(str(point))
        (control / "hung").unlink(missing_ok=True)
        proc = subprocess.Popen(cmd, env=env, stdout=log, stderr=subprocess.STDOUT, start_new_session=True)
        end = time.time() + 600
        while proc.poll() is None and not (control / "hung").exists():
            assert time.time() < end, "smoke timed out"
            time.sleep(0.05)
        if proc.poll() is None:
            os.killpg(proc.pid, signal.SIGKILL)
            proc.wait()
            kills += 1
        else:
            break
    assert proc.returncode == 0, f"driver rc={proc.returncode}, see {root}/console.log"
    (control / "hang").unlink(missing_ok=True)

    import analyse, journal, score  # noqa: E401
    score.score(root / "work", root / "code" / "manifest.json", root / "deposit")
    questions, manifest, _ = analyse.load(root / "deposit" / "per_question.jsonl", root / "code" / "manifest.json")
    result = analyse.analyse(questions, manifest)
    units = [json.loads(x) for x in (root / "deposit" / "units.jsonl").read_text().splitlines()]
    problems = []
    for u in units:
        where = f"h{u['id']} {u['arm']}"
        if (u["store"]["records"], u["store"]["turns_with_record"]) != (TURNS, TURNS):
            problems.append(f"{where}: {u['store']}")
        journaled = journal.read(root / "work" / f"h{u['id']}" / u["arm"] / "journal.jsonl")
        if u["arm"] != "B" and sorted(r["turn"] for r in journaled) != list(range(TURNS)):
            problems.append(f"{where}: journal turns {[r['turn'] for r in journaled]}")
    flags = {f"h{q['id']} {q['arm']}": q["flags"] for q in questions if q["flags"]}
    needles = [b"smoke-gemini-key", b"smoke-openai-key"]
    leaked = [str(p) for p in root.joinpath("work").rglob("*") if p.is_file()
              and any(n in p.read_bytes() for n in needles)]
    deposit = b"".join(p.read_bytes() for p in (root / "deposit").rglob("*") if p.is_file())
    calls = [json.loads(x) for x in (root / "deposit" / "calls.jsonl").read_text().splitlines()]
    summary = {"kills": kills, "units": len(units), "flags": flags, "store_problems": problems,
               "key_files": leaked, "text_in_deposit": b"Lisbon" in deposit,
               "calls_by_arm": dict(collections.Counter(c["arm"] for c in calls)),
               "unconfirmed_calls": sum(bool(c.get("unconfirmed")) for c in calls),
               "ndcg10": {f"h{q['id']} {q['arm']}": round(q["ndcg10"], 3) for q in questions},
               "reading": result["confirmatory"]["reading"]}
    print(json.dumps(summary, indent=1))
    ok = not (problems or flags or leaked or summary["text_in_deposit"]) and len(units) == 12 and kills >= 4
    print("SMOKE " + ("passed" if ok else "FAILED"))
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
