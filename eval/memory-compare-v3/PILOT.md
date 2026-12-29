# Protocol v3 pilot: arms N and M0 ran, arm MN is blocked

Date: 2026-12-29. Host: research VPS, Python 3.12.16, Node v22.23.2. Data: `pilot/pilot.json` (ids, turn indices,
scores, counts; no dataset text). Development histories only (excluded as "opened"): 350, 259, 107, 516, 404
(110, 110, 177, 172, 172 turns; 741 in all). Scores are exploratory and were not scored against gold.

**The pilot of §8.2 is not complete.** `verify_pilot.py pilot/pilot.json` exits 1 with five failures, all "MN: missing".

## MN is blocked: the default extraction model no longer exists

Mem0 2.2.1 defaults to `gpt-5-mini`. On 2026-12-29 the OpenAI API answered 404 `model_not_found`, "The model
`gpt-5-mini` has been deprecated". In the smoke run (4 synthetic turns) every `add` made the embedding call and then
failed on the LLM call; Mem0 stored nothing, and only its log showed an error (`add` raised `LLMError`, caught and
recorded by the adapter). "Mem0 as documented, with its default extraction model" (§3) cannot be run as written.
Choosing a replacement changes the arm and its cost, so it is left to the owner. The §7 projection (about US$ 90 for
MN) was based on `gpt-5-mini` prices and no longer holds. Nothing about MN's cost, duration or legs is measured.

## Effective configuration (read back from the runs)

| | N | M0 |
|---|---|---|
| System | nox-mem 3.11.6 from npm, clean install | mem0ai 2.2.1, `infer=False` |
| Embedder | gemini-embedding-001, 3072; `task_type` sent | gemini-embedding-001, 3072; no `task_type` |
| Store | one SQLite database per history, one file per turn | one local Qdrant per history, cosine, `bm25` sparse slot |
| Retrieval | `searchHybrid(q, 10)`, RRF k=60, weights 1/1, 20 FTS candidates, 1 query variant, no `NOX_*` switch | `search(top_k=10)`, threshold 0.1 (library default), no rerank |
| Document | `User: …\nAgent: …`, one per turn | same string, one `user` message |

- Package integrity `sha512-r2HJjSPdlpCJfLE13SqtcKxqZS6yrZuPTpi0QksKGwbLEbO9xaZcEso7OB4P0sGB3jqP4TKi6o5/tGSI8sJC3A==`,
  lockfile sha256 `962ec69d45cdb8a47096b65d901d0446ad05669cd7cc72c7b908ba319d0bad8e`.
- Python packages: `requirements-v3.txt` (qdrant-client 1.20.0, spaCy 3.8.18, en_core_web_sm 3.8.0, fastembed 0.9.1,
  google-genai 3.6.1, openai 3.60.0).
- **Mem0 version:** 2.2.1 (latest on PyPI); RC5 used 2.0.10; 2.2.1 was kept when the pilot was resumed.
- **MN, prepared but not proven:** `is_reasoning_model=True` is the only LLM option set, two-role messages.

## Measured

| | N | M0 |
|---|---|---|
| Documents in store / turns | 741 / 741 | 741 / 741 |
| Chunks without vector | 0 | not applicable |
| Write errors, retried turns, failed provider calls | 0, 0, 0 | 0, 0, 0 |
| Embedding calls at ingestion | one per turn | one per turn |
| Cost per turn | US$ 0.0000144 | US$ 0.0000144 |
| Seconds per turn | 0.40 | 0.41 |

- **Legs.** Dense and lexical gave a positive score in every history, on the real question and on the probe (the turn
  with most capitalised words, sent as a query). Every search returned 10 results on the first attempt. M0 had 0
  entity records and entity boost 0 everywhere, as expected with `infer=False`.
- **Meter.** Every HTTP request of each process. Gemini embedding responses carry no usage, so tokens are request
  characters divided by the characters-per-token ratio that `countTokens` gave for each history (2.77 to 2.91). N's
  and M0's costs are therefore list price times estimated tokens, not a billing reading.
- **Spend:** US$ 0.0215 in the pilot, plus two 4-turn smoke runs, not metered in total (well under US$ 0.01).

## Projection over the planned turns (N and M0 only)

| Arm | Turns | Cost | Ingestion, sequential |
|---|---|---|---|
| N | 92,273 | US$ 1.33 | 10.3 h |
| M0 | 92,273 | US$ 1.33 | 10.5 h |

Searches add 652 short query embeddings per arm (negligible). Time is almost all provider latency and will vary.

## Deviations and open points

- Keys: the two keys in the host's env file were rejected (Gemini 400, OpenAI 401). The runs used valid keys passed
  through ssh stdin into the process environment only.
- §3 was amended in this change (entity leg of M0; `task_type`).
- The pilot runner stops if a store is empty. The full run must instead score such a history 0 (§4): the full-run
  driver is not written.
- The ranked turn ids of the pilot are in the JSON; no scorer exists yet (§5, §8.4).

## Reproduce

```
python3 run_pilot.py --data DATA --pkg PKG/node_modules/nox-mem --work NEW_DIR --out pilot.json --arms N M0
python3 verify_pilot.py pilot.json
python3 -m pytest -q test_arms.py test_build_manifest.py
```
