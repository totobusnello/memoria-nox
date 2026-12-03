# Supplementary material S5: erratum to the technical report in S1 (anonymized)

> Anonymized copy prepared for double-anonymized review, with the same replacements as S1 to S4. The
> erratum was deposited with the report as a new version of its public record; the report text itself is
> unchanged, so S1 still reads as before. It lists the errors an audit of the report found; the revised
> manuscript already reflects them.

Sources. "L###" is a line number of S1's text source; each item also names the section and quotes the
text, which locate it in the S1 PDF. "rc5-results" is the results file of the second protocol (withheld
for review); the protocol was frozen in the repository before its first scored call, and the file includes
the post-hoc additions of 2026-12-02. "Ledger" is the audit's internal list of numbered divergences (D1-D86), which is
not deposited. Other evidence paths are relative to the repository unless stated otherwise.

## 1. Summary

**Erratum.** An audit of this report's claims against their primary sources found errors. The main one is in §6.3.2, the matched-embedder comparison (nox-mem 0.5013 vs Mem0 0.4331 nDCG@10). That Mem0 arm ran on a Chroma vector store, which has no keyword search in mem0 2.0.10, so Mem0's hybrid BM25 scoring was disabled; it stored raw passages, without Mem0's LLM fact extraction; and the report's table pins mem0ai 0.1.114, while §6.3.2 names 2.0.10 as the version that ran. Mem0's default store is Qdrant, which supports BM25. The "nox-mem" scored was the evaluation harness's own retrieval core, not the released package.

A second protocol, frozen before its first scored call, re-ran the comparison on the same 6,830 documents and 2,482 queries (retrieval nDCG@10; brackets are 95% cluster-bootstrap intervals). It does not decompose the earlier lead. Against Mem0 with LLM extraction and the matched Gemini embedder, the overall interval for the released package (nox-mem 3.11.2) includes zero (+0.021 [−0.009; 0.052]); so does the interval for Mem0 at its documented default, with OpenAI embeddings and two repairs that let it store memories and run BM25 (−0.019 [−0.049; 0.015]). An interval that includes zero shows no difference; it does not show equivalence. By dataset the results run in opposite directions: both Mem0 configurations score above the package on LongMemEval (+0.230 [0.199; 0.259]; +0.187 [0.157; 0.216]), while on LoCoMo the interval for Mem0 with extraction includes zero and Mem0 at its default scores lower (−0.070 [−0.107; −0.031]). Mem0 storing raw passages on its default store with BM25 scores above the released package (+0.0516 [0.0326; 0.0685], exploratory); its interval against the harness core includes zero (+0.0050 [−0.0054; 0.0145], exploratory). In that configuration, turning BM25 off costs Mem0 0.056 [0.041; 0.070]. The released package scores 0.047 [0.030; 0.060] below the harness core.

The statements that nox-mem outperforms Mem0 on both datasets and in all five categories should not be relied on. The report has other errors (shadow phase, watcher debounce, EverOS's "mandatory" re-ranker, the knowledge-graph term in the scored run, the Wave A headline, and the EverMemBench scoring behind the comparison with MemOS), itemized in the attached list.

## 2. Itemized erratum (29 items)

Format: **E#** · ledger id · where · quote · what is wrong · corrected statement · evidence.

### E1 · rc5 + D4, D14 · the lead over Mem0
- **Where:** abstract L16; §6.3.2 L1021; §6.4 L1121; §6.5 L1133; §8 L1271.
- **Quote (L1021):** "nox-mem outperforms Mem0 on both benchmarks (LongMemEval +0.123, LoCoMo +0.055 nDCG@10)"
- **Quote (L1271):** "with the embedding provider equalized, nox-mem outperforms Mem0 on both datasets and all five represented categories"
- **Quote (L1121):** "nox-mem leads every represented category."
- **Wrong:** the matched run did not compare the two systems as the report describes. Mem0 ran on Chroma with its BM25 leg disabled and stored raw passages without LLM extraction (E2, E3); the nox-mem scored was the harness's retrieval core, not the released package (E8). The report presents the result as a comparison of the two systems.
- **Corrected:** the second protocol (frozen before its first scored call) re-ran the comparison on the same 6,830 documents and 2,482 queries; it does not decompose the earlier lead. Brackets are 95% cluster-bootstrap intervals (10,000 resamples, seed 42). The arms: M1 = Mem0 with LLM extraction and the Gemini 3072-d embedder matched to nox-mem; M-default = Mem0 at its documented default, with OpenAI `text-embedding-3-small` (not embedder-matched) and two repairs (fastembed, which enables its BM25 leg; `is_reasoning_model` for gpt-5-mini, without which the literal default stores no memory); M0 = Mem0 storing raw passages on its default store with BM25 and the Gemini embedder. N-prod = nox-mem 3.11.2 as installed from npm, knowledge-graph path off; N-core = the harness retrieval core. Overall: M1 − N-prod = +0.021 [−0.009; 0.052] and M-default − N-prod = −0.019 [−0.049; 0.015]; both intervals include zero, which shows no difference and does not show equivalence. By dataset: on LongMemEval, M1 − N-prod = +0.230 [0.199; 0.259] and M-default − N-prod = +0.187 [0.157; 0.216]; on LoCoMo, M1 − N-prod = −0.031 [−0.067; 0.003] (interval includes zero), M-default − N-prod = −0.070 [−0.107; −0.031], M1 − N-core = −0.077 [−0.106; −0.052]. Exploratory, not pre-specified: M0 − N-prod = +0.0516 [0.0326; 0.0685]; M0 − N-core = +0.0050 [−0.0054; 0.0145] (interval includes zero). Within the M0 configuration, M0 − M0-off = +0.056 [0.041; 0.070] (BM25 off costs Mem0 0.056), and turning extraction on lowered Mem0's overall score: M1 − M0 = −0.031 [−0.049; −0.011]. N-prod − N-core = −0.047 [−0.060; −0.030]. The statements "nox-mem outperforms Mem0 on both datasets" and "leads every represented category" should not be relied on.
- **Evidence:** rc5-results "Runs" and "Pre-specified contrasts"; the exploratory post-hoc table (`data/rc5/posthoc-2026-12-02.json`).

### E2 · D4 · "default backend"
- **Where:** §6.3.2 confound (a)–(c), L1023.
- **Quote:** "and at its default backend"
- **Wrong:** the matched run used Chroma, which has no `keyword_search` in mem0 2.0.10, so Mem0's hybrid BM25 scoring was disabled. Mem0's default store is Qdrant, which supports it. The report quotes the Chroma warning but does not state this consequence.
- **Corrected:** Mem0 ran on Chroma, not on its default backend, with BM25 scoring disabled.
- **Evidence:** `output/rc4-run.log:266` ("Hybrid (BM25) scoring will be disabled"); mem0ai 2.0.10 `vector_stores/configs.py:9` (`default="qdrant"`), `memory/main.py:499`.

### E3 · D3 · "publicly documented default configuration"
- **Where:** §6.2 L944; §6.5 principle 3 L1131; principle 1 L1129.
- **Quote (L944):** "Each system runs with its publicly documented default configuration (principle 3 of §6.5)"
- **Quote (L1129):** "All systems receive the same `chunks.text` ingested via each system's native API."
- **Wrong:** the matched run ingested with `infer=False` (raw passages, no LLM fact extraction): its launcher sets the flag. For the canonical run no record of the effective environment survives; the adapter's default at that time was also raw passages. Mem0's default is extraction on. Not declared in the report.
- **Corrected:** the matched Mem0 arm stored raw passages without LLM extraction, and the canonical arm most likely did too. Mem0 with extraction (M1) and Mem0 at its documented default with two repairs (M-default; see E1) were measured only in the second protocol.
- **Evidence:** `eval/q4-comparison/run_rc4_full.sh:19` (`MEM0_SKIP_LLM_EXTRACTION=1`); `adapters/mem0.py:185` default "1" since `[commit withheld]` (2026-05-23, before the canonical run).

### E4 · D14 · why Mem0 ranked by dense similarity alone
- **Where:** §6.4, L1121.
- **Quote:** "naive semantic similarity (Mem0's Gemini-only path)"
- **Wrong:** spaCy was absent in the matched run, so Mem0's query-entity boost was off too; with Chroma (E2), Mem0 ranked by dense similarity alone. The report calls this "Mem0's Gemini-only path" without saying that it resulted from the run's configuration.
- **Corrected:** state that the dense-only ranking resulted from Chroma without BM25 and from spaCy being absent.
- **Evidence:** `rc4-run.log:267-268`; mem0 2.0.10 `memory/main.py:1581-1611`.

### E5 · D5 · Mem0 row of the competitor table
- **Where:** §6.2 table, L938.
- **Quote:** "OpenAI text-embedding-3-small 1536d + faiss (Chroma swapped to avoid telemetry thread-leak, §6.9)"
- **Wrong:** faiss is not Mem0's default (Qdrant); faiss was a swap on the canonical pod to stop the thread leak. The row also lists `pip install mem0ai==0.1.114` as the pinned version while the matched run executed under mem0ai 2.0.10 (§6.3.2 (a) says so; the table was not changed).
- **Corrected:** Mem0's documented default store is Qdrant; faiss (canonical run) and Chroma (matched run) were swaps.
- **Evidence:** mem0ai 2.0.10 `vector_stores/configs.py:9`; report §6.9 (swap).

### E6 · D13 · "The run issued the 2.x form"
- **Where:** §6.3.2 (a), L1023.
- **Quote:** "The run issued the 2.x form, at the intended parameterisation"
- **Wrong:** the adapter at the run commit calls `search(query, user_id=, limit=k)`, the 0.1.x signature that 2.0.10 rejects; the code that produced `output/rc4/mem0.json` is not in the repository at that commit. The 2.x-signature adapter in the repository was committed about 1 h 50 min after the run (4a D6, PARTLY).
- **Corrected:** the 2.x call is an inference from the clean exit; the adapter that makes it was committed after the run.
- **Evidence:** `git show [commit withheld]:eval/q4-comparison/adapters/mem0.py` L334.

### E7 · D12 · a fifth confound is missing
- **Where:** §6.3.2, L1023 (and L1012, L1021: "four residual confounds").
- **Quote:** "Four factors remain that prevent attributing the inversion purely to the embedding"
- **Wrong:** in the matched run both systems searched one union store (Mem0 `user_id=q4-eval`, no dataset filter), while in the canonical run nox-mem filtered by dataset namespace and Mem0 used one store per dataset, so the candidate set changed between the two runs. Not among the declared confounds. (The ledger marks its off-dataset percentages "to recompute"; they are not repeated here.)
- **Corrected:** add store composition (union store, no dataset filter) as a confound of the matched run.
- **Evidence:** `run_rc4_full.sh:3-5`; `rc4-run.log:271`.

### E8 · D9 · what "nox-mem" was in the scored runs
- **Where:** §6.3.2 table L1016 ("nox-mem (hybrid FTS5 + Gemini + RRF)"); §6.5 L1129; abstract L16.
- **Quote (L1129):** "All systems receive the same `chunks.text` ingested via each system's native API."
- **Wrong:** the scored nox-mem is the harness adapter's `hybrid` mode: its own SQLite (`eval_chunks`, FTS5, vec0 3072-d), its own ingest (`INSERT OR IGNORE`), its own BM25 + dense + RRF search. None of the boosts, salience, sanitizer or dedup of §3–§4 runs; the npm/HTTP stack is the separate `prod` mode. The version was never resolved.
- **Corrected:** the §6 nox-mem numbers measure the harness's retrieval core, not the released system. The second protocol also scored the package as installed from npm: N-prod (nox-mem 3.11.2) 0.4546 vs N-core 0.5013; N-prod − N-core = −0.047 [−0.060; −0.030].
- **Evidence:** `run_rc4_full.sh:16`; `git show [commit withheld]:eval/q4-comparison/adapters/nox_mem.py` (docstring L14-37); `rc4-run.log:13`; `cache/rc4-nox-hybrid.db` (`vec0(embedding float[3072])`); rc5-results nDCG@10 table.

### E9 · D29 · the knowledge-graph term
- **Where:** §6.3.3 L1050; §6.3.4 L1092.
- **Quote (L1050):** "what its adapter calls rerank is RRF re-ordering plus a 1-hop KG-neighbourhood multiplier"
- **Quote (L1092):** "nox-mem fuses by RRF with a KG neighbourhood term and no cross-encoder"
- **Wrong:** the matched run had no KG: `NOX_RETRIEVAL_KG` defaults to 0 and is not set in `run_rc4_full.sh`; `rc4-nox-hybrid.db` has no KG table; `rc4-run.log` has no KG line. When on, the KG path multiplies by 1.5; it is not an added term.
- **Corrected:** the scored nox-mem ran without the KG path.
- **Evidence:** `git show [commit withheld]:eval/q4-comparison/adapters/nox_mem.py` L101, L558-558; sqlite `immutable=1` query.

### E10 · D31 · EverOS and its cross-encoder
- **Where:** abstract L16; §6.2 table L942; §6.3.3 L1050; §6.3.4 L1091; §8 L1271.
- **Quote (L1091):** "cannot run without one"
- **Quote (L1050):** "EverOS requires a cross-encoder"
- **Wrong:** true only of the **knowledge** surface that was scored. EverOS's memory search runs keyword search with no embedding, re-ranker or LLM client.
- **Corrected:** "the scored knowledge-search surface requires the re-ranker".
- **Evidence:** `.venv/.../everos/service/search.py:1-20` (KEYWORD works without the three clients).

### E11 · D6 · EverOS pipeline confound
- **Where:** §6.3.3, L1050; ingest description L993.
- **Quote (L1050):** "The two pipelines differ in shape, and the difference is the cross-encoder re-ranking stage"
- **Wrong:** EverOS is also the only system that built memory with an LLM at ingest (one extraction per document, `gemini-2.5-flash-lite`), and it was scored through its knowledge surface (ranks extracted topics, mapped back to `doc_id`), not its episodic memory surface.
- **Corrected:** name LLM extraction at ingest and the knowledge surface as differences beside the re-ranker.
- **Evidence:** `adapters/evermind.py:20-55`; `eval/q4-comparison/<results file of the 2026-09-10 runs>:140-150` (environ of the live process).

### E12 · 4b D32 · "exactly 50 hits"
- **Where:** §6.3.1, L1003.
- **Quote:** "exactly 50 hits under `method=hybrid`"
- **Wrong:** the adapter requested and observed 50 topic hits per query (`topics_seen` = 50 on all 2,482 queries), then returned ten distinct documents. The report infers a binding ceiling at 50 from saturation at a request of 50; that sweep alone cannot show what a request above 50 would return. The over-fetch/collapse code was first committed 26 minutes after the run ended, so the executed adapter is not recoverable from git (4b D47).
- **Corrected:** 50 topic hits were requested and observed per query and collapsed to ten documents; whether 50 is a ceiling is not established.
- **Evidence:** `eval/q4-comparison/output-2026-09-10/evermind.json` (`topics_seen`); `adapters/evermind.py:445`; ledger "EverOS execution (4b D32, D33, D34, D47)".

### E13 · 4b D34 · EverOS and Zep latency window
- **Where:** §6.3.4, L1074; §6.5 principle 6, L1134.
- **Quote (L1074):** "Its p50 of 6,002 ms is 3.8× EverOS's 1,592 ms in the same harness"
- **Wrong:** the EverOS and Zep runs overlapped on one host, so the latency columns were taken in an overlapping window.
- **Corrected:** state that the two p50 values were measured concurrently; do not compare them as if measured separately. The second protocol timed one process at a time on one host, but only for nox-mem and Mem0 (see E25); it gives no replacement EverOS–Zep comparison.
- **Evidence:** run timestamps in `eval/q4-comparison/<results file of the 2026-09-10 runs>:390`; ledger "EverOS execution (4b D32, D33, D34, D47)".

### E14 · D1 · how the canonical sample was drawn
- **Where:** §6.3 L952; §6.5 principle 2 L1130.
- **Quote (L952):** "n=100 queries per dataset, k=10"
- **Quote (L1130):** "Same queries, same gold sets, same random seed (`42` for LongMemEval shuffle)."
- **Wrong:** the canonical 100 per dataset are the first 100 lines of query files built on the pod; the files and per-query outputs are lost. The plan pre-specified "LoCoMo full" and LongMemEval n=100 shuffled (seed 42). The mapping document wrongly attributed the run to files generated 2026-06-28.
- **Corrected:** state how the sample was taken and that it departs from the plan for LoCoMo. For LongMemEval, whether the pod-built file had been shuffled with seed 42 cannot be verified, because the file is lost.
- **Evidence:** `specs/2026-05-23-Q4-comparison-execution-plan.md:49`; the correction in `eval/q4-comparison/docs/rc2-per-category-mapping.md:141`; `git log` of `eval/q4-comparison/cache/queries-*-categorized.jsonl` (2026-06-28) vs run date 2026-06-15; runner at `[commit withheld]` defaulted to the 10-query `dry-run-sample.json`.

### E15 · 4a D13 · LoCoMo margin
- **Where:** §6.3.2 L1021.
- **Quote:** "LoCoMo +0.055 nDCG@10"
- **Wrong:** from the per-query rc4 outputs the LoCoMo lead is 0.495158 − 0.440695 = +0.054463.
- **Corrected:** +0.054 (superseded by E1).
- **Evidence:** the rc4 per-query outputs of both systems (backed up, not in the repository); ledger "Plan vs runs", item 4a D13.

### E16 · D7, D11 · agentmemory
- **Where:** §6.2 table L941; §6.3 table L960.
- **Quote (L941):** "union store + namespace filter"
- **Quote (L960):** "daemon REST; weak retriever"
- **Wrong:** it was scored through `/agentmemory/search` (BM25 only), not `smart-search`, the hybrid search its README presents; `remember` makes no LLM call but supersedes near-duplicates (Jaccard > 0.7) and rewrites observation types to "fact". "Weak retriever" describes the BM25-only surface.
- **Corrected:** name the surface scored.
- **Evidence:** `adapters/agentmemory.py:357`; agentmemory 0.9.21 README L33, L503; audit report.

### E17 · 4a D5, D14 · Zep and EverOS "default config"
- **Where:** §6.2 table, L939 and L942.
- **Quote (L939):** "Local self-host mode; `text-embedding-3-small` 1536d, no reranker"
- **Quote (L942):** "`gemini-embedding-001` 3072d + `Qwen/Qwen3-Reranker-4B` rerank"
- **Wrong:** the table presents these as default configurations. Zep 0.27.2's default is a local 384-d embedder with extractors on; the harness used OpenAI 1536-d (named at L939 and L1087) with extractors off (L1089-1089), but the report does not say that both depart from Zep's default. EverOS 1.3.1 defaults to `Qwen3-Embedding-4B`; Gemini was an env override.
- **Corrected:** separate "documented default" from "as run" in the table.
- **Evidence:** ledger "Third-party defaults (4a D5, D14)".

### E18 · 4b D35–D43 · §6.8 operational table (Table 2 of the report)
- **Where:** §6.8 L1172, L1176; §6.9 L1185, L1189; abstract L16; L481; §8 L1269.
- **Quote (L1189):** "Zep cannot boot without a paid LLM key (§6.8)"
- **Quote (L1172):** "1 (a paid LLM key: OpenAI *or* Anthropic; the server aborts at startup without it)"
- **Quote (L1176):** "nox-mem runs as one Node process over one SQLite file, needs no third-party key when embeddings are off (FTS5-only retrieval, §4)"
- **Wrong:** (i) the audit booted Zep 0.27.2 with a dummy key; "the server aborts at startup without it" holds for a missing key, not for a valid paid one, which the report says is required. (ii) "one process" (L16 "a single self-hosted process", L481 "in one process", L1176): the query-serving process has the 399 MB resident set; the watcher and scheduled jobs run beside it. (iii) the keyless FTS5-only mode is disclosed, but not that, in the period described, the lexical layer required every query word.
- **Corrected:** Zep needs a key to be present, and a paid key to extract with an LLM; nox-mem runs a serving process plus a watcher and scheduled jobs, and the 399 MB figure is the serving process; the keyless lexical mode matched only passages containing every query word. The Mem0, Letta, EverOS and LightRAG rows are not corrected here.
- **Evidence:** ledger "Table 9 (4b D35–D43, mixed)" and "Abstract, highlights, §1 — the three wrong phrases".

### E19 · 1-3 D4 · watcher debounce
- **Where:** abstract L16; L66; L72; §3.1 L334, L335.
- **Quote (L334):** "2-second delay to batch rapid successive writes"
- **Quote (L16):** "event-driven writeback (inotifywait, 2-second debounce)"
- **Wrong:** the watcher is inotifywait on `.md`/`.json` with a 15 s leading-edge debounce, 2026-03-31 to 2026-10-14; never a 2-second trailing delay.
- **Corrected:** 15 s leading-edge debounce on `.md`/`.json`, until 2026-10-14.
- **Evidence:** ledger "Watcher (1-3 D4)".

### E20 · 1-3 D5 · shadow gate
- **Where:** abstract L16; L74; L121; §3.4.3.
- **Quote (L16):** "Ranking changes pass a mandatory shadow phase before production activation."
- **Quote (L74):** "every ranking change rolls out first in `NOX_SALIENCE_MODE=shadow` with /api/health telemetry"
- **Wrong:** the additive salience and the boost stack went live default-on on 2026-05-19, the mutex and per-file cap on 05-20/21, none through shadow; `NOX_SALIENCE_MODE=active` already ran on 05-19.
- **Corrected:** the shadow practice existed, but was bypassed in May 2026 for these changes.
- **Evidence:** ledger "Shadow gate (1-3 D5, PARTLY)".

### E21 · D70 + 1-3 D6, D7, D17 · description of search
- **Where:** §4.1 L429, L453.
- **Quote (L453):** "Content-prefix deduplication (first 50 characters) prevents near-duplicate results."
- **Quote (L429):** "Recency boost: chunks from the last 7 days receive"
- **Wrong:** production search also ran an LLM query expansion on by default (`expansion_enabled` default true, up to two variants, so up to four fused lists), an entity mutex and a 4-layer diversity filter (at most 2 results per file, 3 for chunks that carry an entity-file section; the filter can be disabled by a flag); "last 7 days" was applied to undated typed files; the lexical layer required every query word.
- **Corrected:** as stated in the wrong column. (The `source_type` boost is described at L318.)
- **Evidence:** `<deployment repository>/tools/nox-mem/src/search-expansion.ts:54-60,155-156`; `src/search-dedup.ts:2,34-36`; `staged/1.7a/edits/search-dedup.ts:66`; ledger "Undisclosed ranking parts (1-3 D6, D7, D17)".

### E22 · D49, D50 · Wave A headline
- **Where:** §5.1 L495, L503, L505, L517, L521; §8 L1269.
- **Quote (L495):** "A8 full stack with active salience reaches nDCG@10 = 0.6237 on the entity-flavored golden set (n=100)"
- **Wrong:** (D49) the set is synthetic (`paper/publication/baselines/entity_flavored_eval_set.py`, seed 42, `[commit withheld]`, 2026-05-19): 500 chunks and 100 queries, with gold picked "so a correctly-tuned hybrid pipeline (section_boost + …) would rank them higher"; "the eval REWARDS the boost stack", so the section-boost finding is partly by construction. (D50) 0.6237 was measured on `g5.db` (a production clone) and 0.5845 on `entity-eval.db` (500 chunks); the internal investigation found the two not comparable and rejected 0.6237 as the baseline for the later runs, without invalidating it as a measurement on `g5.db`. No versioned result file holds 0.6237. The report (L493) records only that run records disagree on which database was used.
- **Corrected:** the ablation is a mechanism test on a synthetic set whose gold favors the boost stack by construction. 0.6237 (on `g5.db`) and 0.5845 (on `entity-eval.db`) are measurements on different corpora and cannot be compared; the +78.8% headline, which rests on that comparison, should not be relied on.
- **Evidence:** script docstring L11-60; `docs/research/2026-05-20-g6-regression-investigation.md:11,112,128,131`.

### E23 · 5-7 D3 · §5.1.9 add-ons ran with the cross-encoder on
- **Where:** §5.1.9 L597–L608; §5.4 L738.
- **Quote (L738):** "Retrieval-stage knobs (KG, MQ, MAP) and their combinations reached at most about 8% F_MH on gpt-4.1-mini"
- **Wrong:** MAP, KG+MAP and the triple ran with the cross-encoder on; the report does not say so.
- **Corrected:** state that these runs had the cross-encoder on.
- **Evidence:** ledger "§5.2 add-ons (5-7 D3)".

### E24 · 5-7 D8 · latency "n" counts repetitions
- **Where:** §5.7 L845, L846, L850.
- **Quote (L846):** "n=100 after a 10-query warm-up, 2026-05-29, same artifact (corpus 69,135 chunks)"
- **Quote (L845):** "n=120, 2026-05-29"
- **Wrong:** n = 100 is 25 queries run four times; the KG row is 8 pairs run 15 times.
- **Corrected:** report the counts of distinct queries and pairs.
- **Evidence:** ledger "Repetitions presented as samples (5-7 D8)".

### E25 · ledger "Latency run of 2026-05-29" · expansion was on
- **Where:** §5.7 L846 (and L850).
- **Quote (L846):** "n=100 after a 10-query warm-up, 2026-05-29, same artifact (corpus 69,135 chunks)"
- **Wrong:** the report does not say whether query expansion was on when the hybrid path was timed. Expansion was on by default in production search at the time (E21). The production search log for that night shows one burst of 645 searches between 2026-05-30 02:17 and 02:47 UTC: 259 expanded (16 into two variants, 243 into three), 383 skipped as shorter than three words, 3 fell back after `gemini_failed`. The audit attributes the 100 timed requests to that window; the log carries no request ids that link the two.
- **Corrected:** the hybrid p50 of 529 ms was most likely measured with expansion on, and an expansion call ran only for queries of three or more words. A post-hoc one-host measurement (not pre-specified; rc5 §12.2, 2026-12-02, 300 queries, one process at a time; brackets are 95% bootstrap intervals of the median, 10,000 resamples, seed 42) gives median 1,271 [1,262; 1,287] ms for N-prod (3.11.2, expansion on), 996 [924; 1,014] ms with expansion off, 1,404 [1,390; 1,423] ms for M0, 2,268 [2,241; 2,283] ms for M1 and 5,578 [5,397; 5,760] ms for M-default.
- **Evidence:** `search_telemetry` (read-only); `benchmark/latency-cost/results/RESULTS-PRODUCTION-SOTA.json` (529.21 ms, 100 requests); ledger "Latency run of 2026-05-29: expansion was on"; rc5-results "Latency on one host".

### E26 · D2 · four LoCoMo questions dropped without a statement
- **Where:** §5.3 L692; §5.3.1 L696; §6.3.2 L1012, L1014.
- **Quote (L692):** "1,986 question-answer pairs"
- **Quote (L1014):** "LoCoMo nDCG@10 (n=1,982)"
- **Wrong:** the report gives 1,986 pairs for LoCoMo (and "1,966 with gold evidence" at L696, for the earlier track) and scores 1,982 in §6.3.2, without saying why four are missing. The four (`conv-26::q30`, `conv-26::q46`, `conv-50::q39`, `conv-50::q42`) have an empty `evidence` list, so they have no gold document; the mapping document had called them "compound/malformed".
- **Corrected:** state that four LoCoMo questions with an empty evidence list were left out of the scored 1,982.
- **Evidence:** ledger D2; `cache/raw/locomo10.json`.

### E27 · D30 · "no per-category breakdown" for EverOS and Zep
- **Where:** §6.4 L1110; §6.6 L1151.
- **Quote (L1151):** "the other systems have no per-category breakdown."
- **Wrong:** a per-category breakdown exists. The EverOS and Zep outputs carry per-query categories; with the corrected category map, EverOS is above nox-mem in all 5 categories and Zep is below nox-mem in all 5.
- **Corrected:** the §6.4 table omits EverOS and Zep; their per-category results can be computed and point as stated above.
- **Evidence:** ledger D30 (closed 2026-12-01); `paper/measurement/recompute-sep-categories.py`; `paper/measurement/out/recompute-sep-categories.json` (corrected category map).

### E28 · 5-7 D4, D5, D19 · EverMemBench scoring
- **Where:** opening of §5, L476, L477; §5.1.6 L548; §5.1.10 L623.
- **Quote (L476):** "Overall 51.68% (95% CI [49.87, 53.48]) against 42.55% for MemOS on the same backbone, +9.13 pp."
- **Wrong:** 1,937 of the 3,121 questions (62.1%) are multiple choice, scored by letter match; the report states n = 3,121 but not this share or the scoring. The Overall figures can be recomputed from the retained correct-answer totals (1,613 / 3,121 = 51.68%; 1,975 / 3,121 = 63.28%), but the per-question files are not retained, so no question can be rescored. Comparability with the published MemOS row is unverified (its judge is unknown, per the ledger).
- **Corrected:** state the multiple-choice share and the letter-match scoring; state that the Overall figures rest on retained totals without per-question files, and that the comparison with MemOS is unverified.
- **Evidence:** `eval/evermembench/RESULTS-BACKBONE-MATRIX.md:68,86`; `eval/evermembench/RESULTS-PHASEH-v2-5BATCH.md:86`; ledger "EverMemBench scoring (5-7 D4, D5, D19)".

### E29 · 1-3 D9 · "chunk_id on every result"
- **Where:** L72.
- **Quote (L72):** "`chunk_id` and `source_file` on every result"
- **Wrong:** CLI and MCP search showed no chunk id until 2026-11-07.
- **Corrected:** at the time of v1.0.6 the CLI and MCP search output did not show `chunk_id`.
- **Evidence:** ledger "Time filters and chunk ids (1-3 D8, D9)".
