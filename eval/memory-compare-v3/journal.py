"""Crash-safe append-only JSON lines and the per-request call log. No dataset text goes into either."""
import hashlib
import json
import os
from pathlib import Path

import common

# A request sent and never answered (the process died in flight) may be billed: it is charged at a bound. A token is
# at least one byte of the request body; MN sends no output limit, so the model's documented maximum is used.
MAX_OUTPUT_TOKENS = 128_000  # gpt-5.4-mini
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


def marker(out) -> Path:
    return Path(out).with_suffix(".ok")


def confirmed(out) -> bool:
    """True when the driver saw the adapter that wrote `out` end with rc 0 and the file is still that one."""
    out = Path(out)
    return (out.exists() and marker(out).exists()
            and marker(out).read_text() == hashlib.sha256(out.read_bytes()).hexdigest())


def calls(path) -> list:
    """One record per request: the answered ones as metered; the unanswered ones marked "unconfirmed"."""
    open_, done = {}, []
    for row in read(path):
        cid, phase = row.pop("cid"), row.pop("phase")
        if phase == "start":
            if cid in open_:  # a cid seen again: the earlier request keeps its reservation
                done.append({**open_.pop(cid), "unconfirmed": True})
            open_[cid] = row
        else:
            open_.pop(cid, None)
            done.append(row)
    return done + [{**row, "unconfirmed": True} for row in open_.values()]


def cost(call: dict, chars_per_token: float) -> float:
    if call.get("unconfirmed"):
        size = call["bytes"]
        if call.get("kind") == "embed":
            return size * max(common.PRICE["gemini-embedding-001"], common.PRICE["text-embedding-3-small"])
        return size * common.PRICE["llm_in"] + MAX_OUTPUT_TOKENS * common.PRICE["llm_out"]
    return common.call_cost(call, chars_per_token)
