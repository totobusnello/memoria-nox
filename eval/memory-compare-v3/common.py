"""Shared pieces of the v3 adapters and pilot (PROTOCOL.md §2-§4, §7). No dataset text is written by anything here."""
import hashlib
import json
from pathlib import Path

from build_manifest import SHORT, SHORT_SHA, traverse

HERE = Path(__file__).resolve().parent
TOP_K = 10
RETRIES = 2
ARMS = ("N", "M0", "MN")  # the piloted arms
FULL_ARMS = ARMS + ("B",)  # plus plain BM25, descriptive, full run only
# Development histories of the pilot: excluded from the test as "opened" (manifest.json); two of the shortest,
# three of the longest, five categories.
PILOT_IDS = (350, 259, 107, 516, 404)
# Legs each arm declares and the pilot must see returning a positive score. M0 (infer=False) never links
# entities, so its entity leg is empty by construction and is reported, not declared.
LEGS = {"N": ("dense", "lexical"), "M0": ("dense", "lexical"), "MN": ("dense", "lexical", "entity")}
# List prices, USD per token (LLM: gpt-5.4-mini, standard tier, checked 2026-12-29; embeddings: 2026-11-29).
PRICE = {"llm_in": 0.75e-6, "llm_cached": 0.075e-6, "llm_out": 4.50e-6,
         "text-embedding-3-small": 0.02e-6, "gemini-embedding-001": 0.15e-6}
PLANNED_TURNS = {"N": 92273, "M0": 92273, "MN": 28315}  # recomputed from the manifest by run_pilot
USER_ID = "v3"


def document(turn: dict) -> str:
    """One document per turn, identical for both systems (§2)."""
    return f"User: {turn['user']}\nAgent: {turn['agent']}"


def messages(turn: dict) -> list:
    """MN: the documented two-role form of the same turn."""
    return [{"role": "user", "content": turn["user"]}, {"role": "assistant", "content": turn["agent"]}]


def probe_index(docs: list) -> int:
    """The turn with the most capitalised words (ties: the first): a query with names, for the leg probe."""
    return max(range(len(docs)), key=lambda i: (sum(w[:1].isupper() for w in docs[i].split()), -i))


def check_development(ids, manifest: dict) -> None:
    """Refuse anything that is not a history excluded as opened. Called before any history is read."""
    retained = {r["id"] for r in manifest["retained"]}
    opened = {e["id"] for e in manifest["excluded"] if e["reason"] == "opened"}
    bad = [i for i in ids if i in retained or i not in opened]
    if bad:
        raise SystemExit(f"not development histories: {bad}")


def load_pilot(data_dir: Path, manifest: dict, ids=PILOT_IDS) -> dict:
    """{id: (turns, question)} for development histories only."""
    check_development(ids, manifest)
    raw = (Path(data_dir) / SHORT).read_bytes()
    if hashlib.sha256(raw).hexdigest() != SHORT_SHA:
        raise SystemExit(f"{SHORT}: sha256 differs from the pinned one")
    histories = traverse(json.loads(raw))
    return {i: (histories[i][2]["message_list"], histories[i][2]["QA"]["question"]) for i in ids}


def call_cost(call: dict, chars_per_token: float) -> float:
    """USD of one metered provider call; failed calls are not billed."""
    if not 200 <= (call.get("status") or 0) < 300:
        return 0.0
    if call["kind"] == "llm":
        cached = call.get("cached", 0)
        return ((call.get("in", 0) - cached) * PRICE["llm_in"] + cached * PRICE["llm_cached"]
                + call.get("out", 0) * PRICE["llm_out"])
    # OpenAI embeddings report usage; Gemini embeddings do not, so tokens come from the countTokens ratio
    tokens = call.get("in") or call.get("chars", 0) / chars_per_token
    return tokens * PRICE[call["model"]]


def ranked_turns(results: list) -> list:
    """§4: a result carrying several turn ids is expanded in ascending order; first position wins; cut at 10."""
    out = []
    for r in results:
        out += [t for t in sorted(r["turns"]) if t not in out]
    return out[:TOP_K]
