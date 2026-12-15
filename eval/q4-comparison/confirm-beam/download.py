"""Downloader and data manifest of the BEAM confirmation study (PROTOCOL.md §2 "Source").

  python3 download.py --out DIR [--revision SHA]
      Resolves the dataset revision on the Hugging Face API (it must be the pinned commit sha), downloads
      README.md and the 100K, 500K and 1M parquet files of that revision into DIR, and writes
      DIR/data-manifest.json (repo, revision, and per file: path, bytes, sha256) BEFORE any row is parsed.
      An existing file is re-hashed and must match; a second run is therefore a verification.
  python3 download.py --verify DIR
      Re-hashes every file listed in DIR/data-manifest.json; exit 2 on any difference.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import sys
import time
import urllib.request
from pathlib import Path

import beam_core as bc

PINNED_REVISION = "3205395e897e7318c7b094ef4e6047b9b82dbb03"
FILES = ["README.md", *[bc.SPLIT_FILES[s] for s in bc.SPLITS]]


def sha256_file(p: Path) -> str:
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


def api_revision(revision: str) -> str:
    url = f"https://huggingface.co/api/datasets/{bc.REPO}/revision/{revision}"
    with urllib.request.urlopen(url, timeout=60) as r:
        return json.load(r)["sha"]


def fetch(url: str, dest: Path) -> None:
    tmp = dest.with_suffix(dest.suffix + ".part")
    with urllib.request.urlopen(url, timeout=300) as r, open(tmp, "wb") as f:
        while True:
            b = r.read(1 << 20)
            if not b:
                break
            f.write(b)
    tmp.replace(dest)


def build_manifest(out: Path, revision: str, resolved: str, entries: list[dict]) -> dict:
    return {"repo": bc.REPO, "revision_requested": revision, "revision_resolved": resolved,
            "license": "CC BY-SA 4.0", "files": entries, "written_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())}


def verify(out: Path) -> list[str]:
    man = json.loads((out / "data-manifest.json").read_text())
    errs = []
    for e in man["files"]:
        p = out / e["path"]
        if not p.exists():
            errs.append(f"missing {e['path']}")
        elif sha256_file(p) != e["sha256"] or p.stat().st_size != e["bytes"]:
            errs.append(f"differs {e['path']}")
    return errs


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out")
    ap.add_argument("--verify")
    ap.add_argument("--revision", default=PINNED_REVISION)
    a = ap.parse_args()
    if a.verify:
        errs = verify(Path(a.verify))
        print(json.dumps({"verify": "ok" if not errs else "failed", "errors": errs}))
        return 2 if errs else 0
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    resolved = api_revision(a.revision)
    if resolved != a.revision or resolved != PINNED_REVISION:
        print(f"revision resolved to {resolved}, pinned {PINNED_REVISION}", file=sys.stderr)
        return 2
    entries = []
    for rel in FILES:
        dest = out / rel
        dest.parent.mkdir(parents=True, exist_ok=True)
        if not dest.exists():
            fetch(f"https://huggingface.co/datasets/{bc.REPO}/resolve/{resolved}/{rel}", dest)
        entries.append({"path": rel, "bytes": dest.stat().st_size, "sha256": sha256_file(dest)})
    man_path = out / "data-manifest.json"
    man = build_manifest(out, a.revision, resolved, entries)
    if man_path.exists():
        old = json.loads(man_path.read_text())
        if old["files"] != entries or old["revision_resolved"] != resolved:
            print("existing data-manifest.json differs from the files on disk", file=sys.stderr)
            return 2
        man = old
    else:
        man_path.write_text(json.dumps(man, indent=1, sort_keys=True) + "\n")
    print(json.dumps({"revision": resolved, "files": [(e["path"], e["sha256"][:16]) for e in entries]}))
    return 0


if __name__ == "__main__":
    sys.exit(main())
