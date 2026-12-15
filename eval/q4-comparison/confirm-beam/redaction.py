"""Redaction by the package (PROTOCOL.md §12 Amendment 1).

nox-mem 3.11.6 runs `redact()` (src/privacy/filter.ts) on every file before chunking. Amendment 1 makes a
message's eligible content the output of that same function applied to its sanitized, line-normalized
`content`, and adds a gate that runs before any search:

  C file:  redact("<role>: " + content) == "<role>: " + redact(content)
  B file:  redact(file) == the B layout rebuilt from the per-message redacted contents

Any mismatch stops the study for review. The package also applies `sanitizeUtf8` to the file before
`redact()`; a file it would change would persist text that is not the eligible content, so it is checked
here as well (and reported apart).

  PackageRedactor(pkg)    calls redact_batch.mjs on the pinned package (one Node process per batch)
  identity_redactor       no redaction; for tests and for the audit, which reads the unredacted text
  gate(tables, texts, r)  the Amendment 1 gate on one conversation, from what is on disk, plus counts
"""
from __future__ import annotations

import json
import os
import subprocess
from pathlib import Path

HERE = Path(__file__).resolve().parent


class PackageRedactor:
    """`redact()` of the pinned package, in batches. Returns [{text, count, kinds, utf8_changed}]."""

    def __init__(self, pkg: str | Path):
        self.pkg = str(Path(pkg).resolve())
        if not (Path(self.pkg) / "dist" / "privacy" / "filter.js").exists():
            raise FileNotFoundError(f"not a nox-mem package: {self.pkg}")
        self.version = json.loads((Path(self.pkg) / "package.json").read_text())["version"]

    def __call__(self, texts: list[str]) -> list[dict]:
        if not texts:
            return []
        p = subprocess.run([os.environ.get("NODE", "node"), str(HERE / "redact_batch.mjs"), self.pkg],
                           input=json.dumps(texts), capture_output=True, text=True, timeout=600)
        if p.returncode != 0:
            raise RuntimeError(f"redact_batch failed: {p.stderr[-400:]}")
        out = json.loads(p.stdout)
        if len(out) != len(texts):
            raise RuntimeError("redact_batch returned a different number of results")
        return out


def identity_redactor(texts: list[str]) -> list[dict]:
    return [{"text": t, "count": 0, "kinds": [], "utf8_changed": False} for t in texts]


def gate(tables: dict, texts: dict, redactor) -> dict:
    """The Amendment 1 gate on one conversation, from what is on disk.

    tables: {"B": scorer table, "C": scorer table} (stores.scorer_table); texts: {"B"|"C": {file key: the
    store file text the ingest reads}}. Every C file is "<role>: <raw content>\\n"; the gate checks
    redact("<role>: " + raw) == "<role>: " + eligible content (the literal rule), and, for every file of
    both arms, redact(file) == its eligible text (for B the literal rule; for C the same check on the
    whole file, trailing newline included). Returns {pass, mismatches (opaque file keys only), counts}."""
    import stores as st  # noqa: PLC0415

    ct, bt = tables["C"], tables["B"]
    msgs = {m["pos"]: m for m in ct["messages"]}
    c_lines, c_expect = [], []
    for f in ct["files"]:
        t = texts["C"][f["key"]]
        if len(f["layout"]) != 1 or not t.endswith("\n"):
            raise ValueError(f"C file {f['key']} is not one message line")
        m = msgs[f["layout"][0]["pos"]]
        c_lines.append(t[:-1])
        c_expect.append(f"{m['role']}: {m['content']}")
    c_files = [(f["key"], texts["C"][f["key"]], st.eligible_file_text(ct, f)) for f in ct["files"]]
    b_files = [(f["key"], texts["B"][f["key"]], st.eligible_file_text(bt, f)) for f in bt["files"]]
    res = redactor(c_lines + [t for _, t, _ in c_files] + [t for _, t, _ in b_files])
    n, nc = len(c_lines), len(c_files)
    r_line, r_cf, r_bf = res[:n], res[n:n + nc], res[n + nc:]
    mism = {"C_line": [], "C_file": [], "B_file": [], "utf8_changed": []}
    for f, exp, r in zip(ct["files"], c_expect, r_line):
        if r["text"] != exp:
            mism["C_line"].append(f["key"])
    for (k, _, el), r in zip(c_files, r_cf):
        if r["text"] != el:
            mism["C_file"].append(k)
        if r["utf8_changed"]:
            mism["utf8_changed"].append(k)
    for (k, _, el), r in zip(b_files, r_bf):
        if r["text"] != el:
            mism["B_file"].append(k)
        if r["utf8_changed"]:
            mism["utf8_changed"].append(k)
    counts = {
        "messages": len(msgs),
        "redacted_messages": sum(1 for m in msgs.values() if m["redactions"]),
        "markers_in_messages": sum(m["redactions"] for m in msgs.values()),
        "C": {"files": nc, "redacted_files": sum(1 for r in r_cf if r["count"]), "markers": sum(r["count"] for r in r_cf)},
        "B": {"files": len(b_files), "redacted_files": sum(1 for r in r_bf if r["count"]), "markers": sum(r["count"] for r in r_bf)},
        "kinds_C": _kinds(r_cf),
        "kinds_B": _kinds(r_bf),
    }
    return {"pass": not any(mism.values()), "mismatches": mism, "counts": counts}


def _kinds(results) -> dict:
    k: dict[str, int] = {}
    for r in results:
        for x in r["kinds"]:
            k[x] = k.get(x, 0) + 1
    return dict(sorted(k.items()))
