"""TEST ONLY. Patches the deprecated `google.generativeai.embed_content` (the SDK the harness adapter
behind N-core uses) with the deterministic 3,072-d vectors of fake_genai, so the N-core driver's paths
can be tested without a paid call. Used through testing/run_fake.py; a real run never imports it.

FAKE_GEMINI: "ok" (default); "query_embed_fail" (raises on the query embedding, i.e. the call whose
text equals FAKE_GEMINI_QUERY); "doc_embed_fail" (raises on every document whose text contains
FAKE_GEMINI_DOC).
"""
import hashlib
import os
import struct

import google.generativeai as genai

DIM = 3072


def vector(text: str) -> list[float]:
    out, seed = [], hashlib.sha256(text.encode()).digest()
    while len(out) < DIM:
        seed = hashlib.sha256(seed).digest()
        out.extend(x / 2**31 for x in struct.unpack(">8i", seed))
    out = out[:DIM]
    n = sum(x * x for x in out) ** 0.5
    return [x / n for x in out]


def fake_embed_content(*, model, content, task_type=None, **kw):
    mode = os.environ.get("FAKE_GEMINI", "ok")
    if mode == "query_embed_fail" and task_type == "RETRIEVAL_QUERY" and content == os.environ.get("FAKE_GEMINI_QUERY"):
        raise RuntimeError("fake: query embedding failed")
    if mode == "doc_embed_fail" and task_type == "RETRIEVAL_DOCUMENT" and os.environ.get("FAKE_GEMINI_DOC", "\0") in content:
        raise RuntimeError("fake: document embedding failed")
    return {"embedding": vector(content)}


genai.embed_content = fake_embed_content
