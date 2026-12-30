"""Meters every HTTP request of this process (httpx and httpx2, used by the OpenAI and Gemini SDKs),
retries included. Records sizes, status, usage and time; never text or headers."""
import json
import time
import uuid

import journal

PROVIDERS = {"api.openai.com": "openai", "generativelanguage.googleapis.com": "gemini"}


def describe(host: str, path: str, body: bytes, response: bytes) -> dict:
    """One record from a provider request and its response body."""
    req = json.loads(body or b"{}")
    try:
        res = json.loads(response or b"{}")
    except ValueError:
        res = {}
    provider = PROVIDERS[host]
    if provider == "gemini":
        model, _, method = path.rsplit("/", 1)[-1].partition(":")
        items = req.get("requests") or [req]
        parts = [p for r in items for p in (r.get("content") or {}).get("parts", [])]
        return {"kind": "embed" if "embed" in method.lower() else "other", "model": model,
                "chars": sum(len(p.get("text", "")) for p in parts)}
    usage = res.get("usage") or {}
    if path.endswith("/embeddings"):
        return {"kind": "embed", "model": req.get("model"), "in": usage.get("prompt_tokens", 0)}
    return {"kind": "llm", "model": res.get("model") or req.get("model"), "in": usage.get("prompt_tokens", 0),
            "cached": (usage.get("prompt_tokens_details") or {}).get("cached_tokens", 0),
            "out": usage.get("completion_tokens", 0)}


class Meter:
    def __init__(self, log=None):
        """log: optional JSON-lines file; each provider request is written there before it is sent and after."""
        self.calls, self.other_hosts, self.log = [], {}, log

    def install(self):
        import importlib
        for name in ("httpx", "httpx2"):
            try:
                mod = importlib.import_module(name)
            except ImportError:
                continue
            mod.Client.send = self._wrap(mod.Client.send)
        return self

    def _wrap(self, send):
        def metered(client, request, *a, **kw):
            host = request.url.host
            if host not in PROVIDERS:
                self.other_hosts[host] = self.other_hosts.get(host, 0) + 1
                return send(client, request, *a, **kw)
            t = time.time()
            rec = {"status": None}
            cid = uuid.uuid4().hex
            if self.log:
                kind = "embed" if "embed" in request.url.path.lower() else "llm"
                journal.append(self.log, {"cid": cid, "phase": "start", "kind": kind,
                                          "bytes": len(request.content)})
            try:
                response = send(client, request, *a, **kw)
                response.read()
                rec["status"] = response.status_code
                rec.update(describe(host, request.url.path, request.content, response.content))
                return response
            except Exception as e:
                rec["error"] = type(e).__name__
                raise
            finally:
                rec.setdefault("kind", "failed")
                rec["ms"] = round((time.time() - t) * 1000, 1)
                self.calls.append(rec)
                if self.log:
                    journal.append(self.log, {"cid": cid, "phase": "end", **rec})
        return metered

    def take(self) -> list:
        out, self.calls = self.calls, []
        return out
