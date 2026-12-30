"""Crash-safe append-only JSON lines and the per-request call log. No dataset text goes into either."""
import json
import os
from pathlib import Path

import common

# Upper bound charged for a request that was sent and never answered (the process died in flight): it may be billed.
UNCONFIRMED_USD = {"llm": 0.01, "embed": 0.001}
BUDGET_EXIT = 3


def append(path, row: dict) -> None:
    with open(path, "a") as f:
        f.write(json.dumps(row, sort_keys=True) + "\n")
        f.flush()
        os.fsync(f.fileno())


def read(path) -> list:
    """Rows of a JSON-lines file. A torn last line (crash mid-write) is cut off so later appends stay parsable."""
    path = Path(path)
    if not path.exists():
        return []
    raw = path.read_bytes()
    whole = raw[: raw.rfind(b"\n") + 1]
    if whole != raw:
        with open(path, "r+b") as f:
            f.truncate(len(whole))
    return [json.loads(line) for line in whole.splitlines() if line.strip()]


def write_atomic(path, text: str) -> None:
    path = Path(path)
    tmp = path.with_name(path.name + ".tmp")
    with open(tmp, "w") as f:
        f.write(text)
        f.flush()
        os.fsync(f.fileno())
    os.replace(tmp, path)


def calls(path) -> list:
    """One record per request: the answered ones as metered; the unanswered ones marked "unconfirmed"."""
    open_, done = {}, []
    for row in read(path):
        cid, phase = row.pop("cid"), row.pop("phase")
        if phase == "start":
            open_[cid] = row
        else:
            open_.pop(cid, None)
            done.append(row)
    return done + [{**row, "unconfirmed": True} for row in open_.values()]


def cost(call: dict, chars_per_token: float) -> float:
    if call.get("unconfirmed"):
        return UNCONFIRMED_USD.get(call.get("kind"), UNCONFIRMED_USD["llm"])
    return common.call_cost(call, chars_per_token)
