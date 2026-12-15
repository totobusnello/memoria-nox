"""Spending cap of the LongMemEval_S study (PROTOCOL.md §4 G9): every billable call reserves an upper
bound atomically before it is sent; a reservation that would take the committed total over the cap is
refused, and the refusal is an integrity violation (the caller exits 2).

The ledger is a directory shared by every driver process of a run (Python here, Node in
noxmem_arm.mjs, same format):
  total.json    {"cap_nusd": int, "committed_nusd": int, "reservations": int}, rewritten atomically
  ledger.jsonl  one line per reservation or reconciliation, append-only
  lock/         held while total.json is read and rewritten (mkdir is atomic)
Amounts are integer nano-dollars, so the sum never drifts. A reservation stays committed until it is
reconciled with the usage the provider reports; a call that timed out, and an embedding call (the
provider reports no usage), keep their reservation.

Prices (list, USD per million tokens): embedding US$ 0.15 (protocol §4 G9); `gemini-2.5-flash-lite`
input US$ 0.10, output US$ 0.40. Tokens before the call: 4 characters per token, rounded up; × 1.2.
"""
from __future__ import annotations

import json
import math
import os
import sys
import time
from pathlib import Path

NANO = 1_000_000_000
EMBED_PER_TOKEN_NUSD = 150  # US$ 0.15 / 1e6 tokens = 150 nano-USD per token
GEN_IN_PER_TOKEN_NUSD = 100
GEN_OUT_PER_TOKEN_NUSD = 400
MARGIN = 1.2
GEN_MAX_OUTPUT_DEFAULT = 65536  # the model's own ceiling when the request sets none
LOCK_TIMEOUT_S = 30


class CapExceeded(Exception):
    pass


class LedgerError(Exception):
    pass


def tokens_from_chars(chars: int) -> int:
    return math.ceil(chars / 4)


def embed_reservation(chars: int) -> int:
    return math.ceil(tokens_from_chars(chars) * EMBED_PER_TOKEN_NUSD * MARGIN)


def generate_reservation(in_chars: int, max_out_tokens: int | None) -> int:
    out = GEN_MAX_OUTPUT_DEFAULT if max_out_tokens is None else max_out_tokens
    return math.ceil((tokens_from_chars(in_chars) * GEN_IN_PER_TOKEN_NUSD + out * GEN_OUT_PER_TOKEN_NUSD) * MARGIN)


def generate_actual(usage: dict) -> int:
    out = (usage.get("candidatesTokenCount") or 0) + (usage.get("thoughtsTokenCount") or 0)
    return (usage.get("promptTokenCount") or 0) * GEN_IN_PER_TOKEN_NUSD + out * GEN_OUT_PER_TOKEN_NUSD


def init(path: Path, cap_usd: float) -> None:
    path.mkdir(parents=True, exist_ok=True)
    if (path / "total.json").exists():
        return
    (path / "total.json").write_text(json.dumps({"cap_nusd": round(cap_usd * NANO), "committed_nusd": 0, "reservations": 0}) + "\n")
    (path / "ledger.jsonl").touch()


def read_total(path: Path) -> dict:
    return json.loads((path / "total.json").read_text())


class Ledger:
    def __init__(self, path: Path, tag: dict | None = None):
        self.path = Path(path)
        if not (self.path / "total.json").exists():
            raise LedgerError(f"ledger not initialised: {self.path}")
        self.tag = tag or {}

    def _locked(self, fn):
        lock = self.path / "lock"
        t0 = time.monotonic()
        while True:
            try:
                lock.mkdir()
                break
            except FileExistsError:
                if time.monotonic() - t0 > LOCK_TIMEOUT_S:
                    raise LedgerError(f"ledger lock held for over {LOCK_TIMEOUT_S} s: {lock}")
                time.sleep(0.002)
        try:
            return fn()
        finally:
            lock.rmdir()

    def _commit(self, delta: int, line: dict, refuse_over_cap: bool):
        def op():
            tot = read_total(self.path)
            new = tot["committed_nusd"] + delta
            if refuse_over_cap and new > tot["cap_nusd"]:
                raise CapExceeded(f"G9: reserving {delta / NANO:.6f} USD would take the total to "
                                  f"{new / NANO:.6f} USD, over the cap of {tot['cap_nusd'] / NANO:.2f}")
            tot["committed_nusd"] = new
            if line["op"] == "reserve":
                tot["reservations"] += 1
                line["id"] = tot["reservations"]
            with open(self.path / "ledger.jsonl", "a", encoding="utf-8") as f:
                f.write(json.dumps(line, sort_keys=True) + "\n")
            tmp = self.path / f"total.json.{os.getpid()}"
            tmp.write_text(json.dumps(tot) + "\n")
            os.replace(tmp, self.path / "total.json")
            return line.get("id")
        return self._locked(op)

    def reserve(self, nusd: int, kind: str, **meta) -> int:
        line = {"op": "reserve", "kind": kind, "nusd": nusd, "t": round(time.time(), 3), "pid": os.getpid(),
                **self.tag, **meta}
        return self._commit(nusd, line, refuse_over_cap=True)

    def reconcile(self, rid: int, reserved_nusd: int, actual_nusd: int) -> None:
        line = {"op": "reconcile", "ref": rid, "nusd": actual_nusd, "delta": actual_nusd - reserved_nusd,
                "t": round(time.time(), 3), **self.tag}
        self._commit(actual_nusd - reserved_nusd, line, refuse_over_cap=False)


def from_env() -> Ledger | None:
    """The ledger named by LME_LEDGER, tagged with the arm and store of this process; None when unset
    (unit tests against the fake). The orchestrator always sets it."""
    p = os.environ.get("LME_LEDGER")
    if not p:
        return None
    return Ledger(Path(p), {"arm": os.environ.get("LME_ARM"), "store_key": os.environ.get("LME_STORE_KEY"),
                            "phase": os.environ.get("LME_PHASE")})


def guard_embed(ledger: Ledger | None, chars: int, kind: str) -> None:
    """Reserve one embedding call, or end the process with exit 2: the packages catch exceptions
    raised from inside their embedding calls, so a refusal must not be an exception they can swallow."""
    if ledger is None:
        return
    try:
        ledger.reserve(embed_reservation(chars), kind, chars=chars)
    except (CapExceeded, LedgerError) as e:
        print(f"[ledger] integrity: {e}", flush=True, file=sys.stderr)
        os._exit(2)
