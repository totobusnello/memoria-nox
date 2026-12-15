"""Pre-smoke gates on the real data (PROTOCOL.md §2 G0, §6): G0 (a) sanitizer fixture, G0 (b) driver
invariance on every listed BEAM conversation (no provider, no ingest), with the leak scan on a written
C store of each.

  python3 pre_smoke_gates.py --raw DIR --conversations 100K:2,500K:15,... --work DIR --out FILE
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import beam_core as bc
import gates as gt


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--raw", required=True)
    ap.add_argument("--conversations", required=True)
    ap.add_argument("--work", required=True)
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    want = a.conversations.split(",")
    res = {"G0a": gt.g0_sanitizer(), "G0b": {}}
    for s in bc.SPLITS:
        ids = {c.split(":")[1] for c in want if c.startswith(s + ":")}
        if not ids:
            continue
        for r in bc.load_split(Path(a.raw) / bc.SPLIT_FILES[s]):
            if str(r["conversation_id"]) in ids:
                ck = f"{s}:{r['conversation_id']}"
                g = gt.g0_drivers(r, conv_key=ck, workdir=Path(a.work) / ck.replace(":", "_"))
                res["G0b"][ck] = {k: g[k] for k in ("pass", "fails", "perturbations", "leak_clean", "leak_injected_found")}
    res["pass"] = res["G0a"]["pass"] and all(v["pass"] for v in res["G0b"].values())
    Path(a.out).write_text(json.dumps(res, indent=1, sort_keys=True) + "\n")
    print(json.dumps({"pass": res["pass"], "conversations": len(res["G0b"])}))
    return 0 if res["pass"] else 1


if __name__ == "__main__":
    sys.exit(main())
