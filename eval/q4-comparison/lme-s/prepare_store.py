#!/usr/bin/env python3
"""Write one question's store input for the session-file arms (nox-mem, N-core, B-sess).

For each requested store key, reads its record from the ARM INPUT (never the scorer table) and
writes, under OUT/<store_key>/:
  ws/corpus/<session key>.md   the session text of build_input.session_text(), one file per session
  question.json                {"store_key", "query", "order": [session keys in arm-input order],
                                "n_sessions", "text_sha256": {key: sha256 of the file text}}
Nothing in these paths or files carries a session id, a question id or gold (PROTOCOL.md §2, G4).

Usage: prepare_store.py --arm-input arm-input.jsonl --out DIR (--store-key K ... | --all)
"""
from __future__ import annotations

import argparse
import hashlib
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from build_input import session_text  # noqa: E402


def write_store(rec: dict, out: Path) -> Path:
    d = out / rec["store_key"]
    corpus = d / "ws" / "corpus"
    if d.exists() and any(d.iterdir()):
        raise SystemExit(f"refusing to write into a non-empty store dir: {d}")
    corpus.mkdir(parents=True)
    shas = {}
    for s in rec["sessions"]:
        text = session_text(s)
        (corpus / f"{s['key']}.md").write_text(text + "\n", encoding="utf-8")
        shas[s["key"]] = hashlib.sha256((text + "\n").encode("utf-8")).hexdigest()
    q = {"store_key": rec["store_key"], "query": rec["query"], "n_sessions": len(rec["sessions"]),
         "order": [s["key"] for s in rec["sessions"]], "text_sha256": shas}
    (d / "question.json").write_text(json.dumps(q, sort_keys=True, ensure_ascii=False, indent=1) + "\n")
    return d


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--arm-input", required=True, type=Path)
    ap.add_argument("--out", required=True, type=Path)
    g = ap.add_mutually_exclusive_group(required=True)
    g.add_argument("--store-key", action="append")
    g.add_argument("--all", action="store_true")
    a = ap.parse_args(argv)
    wanted = set(a.store_key or [])
    found = set()
    with open(a.arm_input, encoding="utf-8") as f:
        for line in f:
            rec = json.loads(line)
            if a.all or rec["store_key"] in wanted:
                write_store(rec, a.out)
                found.add(rec["store_key"])
    if wanted - found:
        print(f"store keys not in the arm input: {sorted(wanted - found)}", file=sys.stderr)
        return 1
    print(f"wrote {len(found)} store(s) under {a.out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
