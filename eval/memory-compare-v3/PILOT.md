# Protocol v3 pilot: the three arms ran on the five development histories

Date: 2026-12-29. Host: research VPS, Python 3.12.16, Node v22.23.2. Data: `pilot/pilot.json` (ids, turn indices,
scores, counts; no dataset text). Development histories only (excluded as "opened"): 350, 259, 107, 516, 404
(110, 110, 177, 172, 172 turns; 741 in all). Scores are exploratory and were not scored against gold.

`verify_pilot.py pilot/pilot.json` exits 0. It checks that the arms work, not how well they retrieve.

## Extraction model of MN

Mem0 2.2.1 defaults to `gpt-5-mini`. OpenAI's deprecations page lists its shutdown on 2026-12-11 (notice 2026-06-11)
with `gpt-6.1-terra` as replacement; on 2026-12-29 the API answered 404 `model_not_found`. A first pilot run therefore
had N and M0 only. The owner then chose `gpt-5.4-mini` (not the listed replacement), pinned as
`gpt-5.4-mini-2026-03-17`. All three arms were rerun together, in rotating order; this file and `pilot.json` report
that run.

## Effective configuration (read back from the runs)

| | N | M0 | MN |
|---|---|---|---|
| System | nox-mem 3.11.6 from npm, clean install | mem0ai 2.2.1, `infer=False` | mem0ai 2.2.1, `infer=True` |
| LLM | none | none | gpt-5.4-mini-2026-03-17, `is_reasoning_model=True` |
| Embedder | gemini-embedding-001, 3072; `task_type` sent | gemini-embedding-001, 3072; no `task_type` | text-embedding-3-small, 1536 |
| Store | one SQLite database per history, one file per turn | one local Qdrant per history, cosine, `bm25` sparse slot | same as M0 |
| Retrieval | `searchHybrid(q, 10)`, RRF k=60, weights 1/1, 20 FTS candidates, 1 query variant, no `NOX_*` switch | `search(top_k=10)`, threshold 0.1 (library default), no rerank | same as M0 |
| Input per turn | `User: …\nAgent: …` | same string, one `user` message | one `add` with `user` and `assistant` messages |

- Package integrity `sha512-r2HJjSPdlpCJfLE13SqtcKxqZS6yrZuPTpi0QksKGwbLEbO9xaZcEso7OB4P0sGB3jqP4TKi6o5/tGSI8sJC3A==`,
  lockfile sha256 `962ec69d45cdb8a47096b65d901d0446ad05669cd7cc72c7b908ba319d0bad8e`.
- Python packages: `requirements-v3.txt` (qdrant-client 1.20.0, spaCy 3.8.18, en_core_web_sm 3.8.0, fastembed 0.9.1,
  google-genai 3.6.1, openai 3.60.0).
- **Mem0 version:** 2.2.1 (latest on PyPI); RC5 used 2.0.10; 2.2.1 was kept when the pilot was resumed.

## Measured

| | N | M0 | MN |
|---|---|---|---|
| Records in store / turns | 741 / 741 | 741 / 741 | 799 memories / 741 |
| Turns with at least one record | 741 | 741 | 705 |
| Write errors, retried turns, failed provider calls | 0, 0, 0 | 0, 0, 0 | 0, 0, 0 |
| Calls at ingestion | 1 embedding per turn | 1 embedding per turn | 1 LLM per turn, 2,136 embedding |
| Cost per turn | US$ 0.0000144 | US$ 0.0000144 | US$ 0.00212 |
| Seconds per turn | 0.40 | 0.40 | 2.16 |

- **MN tokens:** 6,319,992 input (5,020,160 cached, 79%), 48,594 output. Cost per turn was 0.0021 in every history.
- **MN coverage:** the final store contained records tagged with 705 of the 741 turn IDs.
- **Legs.** Every declared leg (dense and lexical; entity too for MN) gave a positive score in every history, on the
  real question or on the probe (the turn with most capitalised words, sent as a query). The entity boost of MN was 0
  on the real question in three histories and positive on the probe in all five. No search needed a second attempt. M0
  had 0 entity records, as expected with `infer=False`; MN had 97 to 197 per history.
- **Meter.** Every HTTP request of each process. Gemini embedding responses carry no usage, so their tokens are request
  characters divided by the characters-per-token ratio that `countTokens` gave for each history. OpenAI usage is read
  from the responses. Costs are list price times those tokens, not a billing reading.
- **Spend:** US$ 1.593 in this run, about US$ 0.010 in a 4-turn MN smoke run before it; US$ 0.0215 in the earlier N and
  M0 run.

## Projection and MN sample

| Arm | Turns | Cost | Ingestion, sequential |
|---|---|---|---|
| N | 92,273 | US$ 1.33 | 10.2 h |
| M0 | 92,273 | US$ 1.33 | 10.2 h |
| MN, sample of 200 | 28,315 | US$ 60.06 | 17.0 h |
| Total | | US$ 62.72 | 37.4 h |

Rule: the largest multiple of 10, up to 200, with total projection at most US$ 120. It gives 200.
`build_manifest.py` rerun on the pinned files reproduces `manifest.json` byte for byte (652 retained, 200 sampled).
Searches add 652 short query embeddings per arm (negligible). Time is almost all provider latency and will vary.
Sequential ingestion is under 72 h, so no parallel run is proposed.

**Cache risk.** Without prompt caching MN would cost about US$ 190; the total passes US$ 120 below roughly 44% cached.
The full-run driver has to meter the spend and stop at the cap.

## Update of 2026-12-30 (after this pilot)

The sections above are the record of 2026-12-29 and keep its numbers. On 2026-12-30 three retained histories whose
question text equals that of an opened item were excluded (PROTOCOL.md §2): 649 retained, 91,772 turns, MN sample of
200 with 28,271 turns. The same per-turn costs give US$ 62.61 and 37.3 h (PROTOCOL.md §7). `pilot.json` is unchanged.
Later on 2026-12-30 two entries about other datasets, which the manifest builder never read, were removed from
`dev-inspected.json`; `manifest.json` was rebuilt and only its hash of that file changed.

## Deviations and open points

- Keys: the two keys in the host's env file were rejected (Gemini 400, OpenAI 401). The runs used valid keys passed
  through ssh stdin into the process environment only.
- §3 was amended in this change (entity leg of M0; `task_type`; extraction model of MN).
- The pilot runner stops if a store is empty. The full run must instead score such a history 0 (§4): the full-run
  driver (`run_full.py`, `RUNBOOK.md`) was written after the pilot and does that.
- The ranked turn ids of the pilot are in the JSON; they were not scored. After the pilot the adapters gained a resume
  journal, a call log and retries of a failed `ingestFile`, with the configuration unchanged; `pilot.json` records the
  hashes of the code that ran.

## Reproduce

The five hashes in `pilot.json` (`code_sha256`) are those of the files at commit `cecb32bc` of the repository; the
adapters changed afterwards. Run the block below from a checkout of that commit: the record does not hold all the
scripts and tests it calls. In the Zenodo record `pilot.json` and `package-lock.json` are flat files: put both in a
directory `pilot/` next to the code (`pilot/pilot.json`, `pilot/package-lock.json`). The lockfile is that of the clean
npm install of the pilot (sha256 `962ec69d…0bad8e`).

```
python3 run_pilot.py --data DATA --pkg PKG/node_modules/nox-mem --work NEW_DIR --out pilot.json --budget 1.9
python3 verify_pilot.py pilot.json
python3 -m pytest -q test_arms.py test_build_manifest.py
```
