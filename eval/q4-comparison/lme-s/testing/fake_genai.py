"""TEST ONLY. Patches google-genai's `Models.embed_content` with deterministic 3,072-d vectors so the
M0 driver's paths can be tested without a paid call. Used through testing/run_fake.py; a real run
never imports it.

FAKE_GEMINI: "ok" (default) or "query_embed_fail" (raises on the query embedding, i.e. the call whose
text equals FAKE_GEMINI_QUERY).
"""
import hashlib
import os
import struct
from types import SimpleNamespace

from google.genai import models

DIM = 3072


def vector(text: str) -> list[float]:
    out, seed = [], hashlib.sha256(text.encode()).digest()
    while len(out) < DIM:
        seed = hashlib.sha256(seed).digest()
        out.extend(x / 2**31 for x in struct.unpack(">8i", seed))
    out = out[:DIM]
    n = sum(x * x for x in out) ** 0.5
    return [x / n for x in out]


def fake_embed_content(self, *, model, contents, config=None, **kw):
    text = contents if isinstance(contents, str) else str(contents)
    if os.environ.get("FAKE_GEMINI") == "query_embed_fail" and text == os.environ.get("FAKE_GEMINI_QUERY", "").replace("\n", " "):
        raise RuntimeError("fake: query embedding failed")
    return SimpleNamespace(embeddings=[SimpleNamespace(values=vector(text))])


models.Models.embed_content = fake_embed_content
