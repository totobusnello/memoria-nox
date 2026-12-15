#!/usr/bin/env python3
"""G7 (S) probe of the Mem0 embedder path (PROTOCOL.md §4): embeds each text of --texts with mem0
2.0.10's own Gemini embedder (its preparation included: newlines replaced by spaces), configured as the
M0 arm is, and records per text the text the request actually carried, the vector or the error. Every
provider call reserves in the ledger named by LME_LEDGER first (ledger.py).

  g7_probe_m0.py --texts texts.json --out out.json
"""
from __future__ import annotations

import argparse
import hashlib
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import ledger as L  # noqa: E402
import m0_arm as M  # noqa: E402


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--texts", required=True)
    ap.add_argument("--out", required=True)
    a = ap.parse_args(argv)
    texts = json.loads(Path(a.texts).read_text())
    from mem0.configs.embeddings.base import BaseEmbedderConfig
    from mem0.embeddings.gemini import GoogleGenAIEmbedding

    cfg = M.config(Path("/nonexistent-qdrant"), Path("/nonexistent-history"))["embedder"]["config"]
    emb = GoogleGenAIEmbedding(BaseEmbedderConfig(**cfg))
    ledger, models, sent = L.from_env(), emb.client.models, []
    orig = models.embed_content

    def reserving(*x, **kw):
        contents = kw.get("contents", x[1] if len(x) > 1 else "")
        L.guard_embed(ledger, len(contents) if isinstance(contents, str) else sum(len(str(c)) for c in contents), "embed_content")
        sent.append(contents if isinstance(contents, str) else None)
        return orig(*x, **kw)

    models.embed_content = reserving
    out = []
    for t in texts:
        before = len(sent)
        rec = {"chars": len(t)}
        try:
            rec["vector"] = list(emb.embed(t, "add"))
        except Exception as e:
            rec["error"] = f"{type(e).__name__}: {e}"[:300]
        s = [x for x in sent[before:] if x is not None]
        rec.update(sent_chars=len(s[-1]) if s else None, sent_text=s[-1] if s else None, requests=len(s),
                   sent_sha256=hashlib.sha256(s[-1].encode()).hexdigest() if s else None)
        out.append(rec)
    Path(a.out).write_text(json.dumps({"path": "mem0", "model": cfg.get("model"), "dims": cfg.get("embedding_dims"),
                                       "results": out}))
    return 0


if __name__ == "__main__":
    sys.exit(main())
