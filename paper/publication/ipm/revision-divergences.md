# IP&M revision: divergences between the manuscript and its sources

Opened 2026-11-29, after the desk check of IPM-D-26-10125. Every entry is checked against a
**primary** source (code, run script, run log, output file), not against the technical report,
which can carry the same error. Status: `open` (not yet fixed in manuscript.md), `fixed (PR)`,
or `declared` (cannot be fixed, disclosed in the text).

## Order of work (owner's decision, 2026-11-29 09:59 BRT)

**Studies and tests first; all repairs to the text together, after they close.** PR #777 (part 1)
stays a draft and is not merged as it stands: its highlight 1 (re-ranker, D31), its Table 4
ablation row (D49) and highlight 5 (D49) are now known to be wrong.

1. Protocol v2 for the new runs (after Codex and Kimi), approved by the owner, committed to `main`
   before any scored call. Scope agreed: Mem0 arms B0/B1 **and** nox-mem through its production
   path (`prod` mode, isolated database), so that the system of §3 is measured, not only the
   harness core (D9).
2. Run the studies; preserve per-query outputs, configuration and fact-to-chunk maps.
3. Verify every entry still marked `to verify` against its primary source.
4. Rewrite §3–§6 to describe what was measured; §5.1 ablation kept as a mechanism test on a
   synthetic set built for the boosts (D49), without the 0.6237 / +78.8% headline (D50); new
   highlights; abstract; literature and APA; copy edit.
5. Voices on the whole manuscript; then the Response to the Editor.
6. Errata or new version of the technical report on Zenodo (v1.0.6) and of S1, which carry the
   same errors; before the resubmission, since the manuscript cites them.

Pending from the owner: the date the repository became public (D10) — answered 2026-12-01.

Audit reports (four, read-only) and the Codex opinion on protocol v1 are kept outside the
repository, with sha256, in `~/Backups/paper1-ipm-revision-2026-11-29/`.

| id | where in manuscript | what the manuscript says | what the source shows | evidence | status |
|---|---|---|---|---|---|
| D1 | §4.3 (new), §6.3 | (nothing on how the canonical sample was drawn) | Canonical 100/dataset = first 100 lines of query files built on the pod; files and per-query outputs lost. `rc2-per-category-mapping.md` §6 wrongly attributed the run to files generated 2026-06-28. | `git log` of `eval/q4-comparison/cache/queries-*-categorized.jsonl` (2026-06-28) vs run date 2026-06-15; runner at `b5d9d7b1` defaulted to 10-query `dry-run-sample.json` | declared (#777); errata in #776 |
| D2 | §4.3 (new) | 4 LoCoMo questions dropped | The four (`conv-26::q30`, `conv-26::q46`, `conv-50::q39`, `conv-50::q42`) have an **empty** `evidence` list; the mapping doc said "compound/malformed" | `cache/raw/locomo10.json` | fixed (#777) |
| D3 | §4.1, §2.1, Table 3, §4.4, §4.5, highlights, abstract | Each system "at its publicly documented default configuration"; Mem0 described as extracting facts with an LLM | Both scored Mem0 runs ingested with `infer=False`: raw passages, **no LLM fact extraction** (Mem0's default is extraction on). Undeclared in manuscript, S1 and report | `eval/q4-comparison/run_rc4_full.sh:19` (`MEM0_SKIP_LLM_EXTRACTION=1`); `adapters/mem0.py:185` default `"1"` since `827ede75` (2026-05-23, before the canonical run) | text repaired 2026-11-30 (section "Text repairs of §3–§5…") |
| D4 | §4.5 ("Mem0 at version 2.0.10 on its default backend") | default backend | Matched run used **Chroma**, which has no `keyword_search` in mem0 2.0.10, so Mem0's **hybrid BM25 scoring was disabled**; Mem0's default store is Qdrant, which supports it | `output/rc4-run.log:266` ("Hybrid (BM25) scoring will be disabled"); mem0ai 2.0.10 `vector_stores/configs.py:9` (`default="qdrant"`), `memory/main.py:499` | text repaired 2026-11-30 (section "Text repairs of §3–§5…") |
| D5 | Table 3, Mem0 row | default configuration "OpenAI `text-embedding-3-small` 1536-d + faiss" | faiss is not Mem0's default (Qdrant); faiss was a swap on the canonical pod to stop the thread leak | mem0ai 2.0.10 `vector_stores/configs.py:9`; S1/report §6.9 (swap) | text repaired 2026-11-30 (section "Text repairs of §3–§5…") |
| D6 | §4.6 (pipeline confound), §2.1 | EverOS differs by a mandatory re-ranker | EverOS is also the **only** system that built memory with an LLM at ingest (one extraction per document, `gemini-2.5-flash-lite`), and it was scored through its **knowledge** surface (ranks extracted topics, mapped back to `doc_id`), not its episodic memory surface | `adapters/evermind.py:20-55`; `RESULTADOS-Q4-2026-09-10.md:140-150` (environ of the live process) | text repaired 2026-11-30 (section "Text repairs of §3–§5…") |
| D7 | §4.4 / Table 5 (agentmemory) | — | Settled by the audit: `/agentmemory/remember` makes no LLM call (the LLM compression belongs to the `/observe` pipeline, not used); see D11 for what it did do | agentmemory 0.9.21 `mem::remember` | merged into D11 |
| D8 | Tables 3, 9 vs scored runs | — | Table 9 lists documented deployments; EverOS was scored as the pip library v1.3.1, nox-mem's scored runs used a provider key. Already stated in §6.1; keep it when §6 is rewritten | manuscript §6.1 | declared |
| D9 | §3 vs §4, Table 3 ("nox-mem \| npm \| as of each run"), §4.1 ("ingested through each system's native API") | the system of §3 was compared | The scored "nox-mem" in the matched run is the harness adapter's `hybrid` mode: its own SQLite (`eval_chunks`, FTS5, vec0 3072-d), its own ingest (`INSERT OR IGNORE`) and its own BM25 + dense + RRF search. None of §3's boosts, salience, sanitizer or dedup run; the npm/HTTP stack is the separate `prod` mode. Version never resolved (`"git-sha (resolve at runtime…)"`) | `run_rc4_full.sh:16`; `git show a6e7e4d4:eval/q4-comparison/adapters/nox_mem.py` (docstring L13-37); `rc4-run.log:13`; `cache/rc4-nox-hybrid.db` (`vec0(embedding float[3072])`) | text repaired 2026-11-30 (section "Text repairs of §3–§5…") |
| D10 | §4.1 ("committed to the public repository on 2026-05-21, before the first run") | public before the runs | Plan committed 2026-05-21 (`09c8311a`), but the "public-readiness ... pré-go-public" commit is 2026-06-30 (`d5bba830`), after both runs; history rewritten 2026-11-08 | `git log` of both commits | closed 2026-12-01: owner (11:22 BRT) — public in Dec 2025, then private, then public again; private in May 2026 is also recorded in the session log of 2026-05-05 ("o repo é privado"); §4.1 states the three phases, conclusion unchanged (not a public pre-registration) |
| D11 | Table 3 / §4.4 (agentmemory) | "union store with namespace filter" | Scored through `/agentmemory/search` (BM25 only), not `smart-search` (the hybrid search its README presents); `remember` makes no LLM call but supersedes near-duplicates (Jaccard > 0.7) | `adapters/agentmemory.py:357`; agentmemory 0.9.21 README L32, L502; audit report | text repaired 2026-11-30 (section "Text repairs of §3–§5…") |
| D12 | §4.5 ("Four other things changed") | four changes | A fifth: in the matched run both systems searched one union store (Mem0 `user_id=q4-eval`, no dataset filter), while the canonical run filtered to the active dataset. Audit measured off-dataset top-10 results: nox-mem 20.52%, Mem0 9.00% (to recompute) | `run_rc4_full.sh:3-5`; `rc4-run.log:271` | text repaired 2026-11-30 (section "Text repairs of §3–§5…") |
| D13 | §4.5(a) ("the run used the 2.x signature with the intended parameters") | | The adapter at the run commit calls `search(query, user_id=, limit=k)`, the 0.1.x signature 2.0.10 rejects: the code that produced `output/rc4/mem0.json` is not in the repository | `git show a6e7e4d4:eval/q4-comparison/adapters/mem0.py` L333 | text repaired 2026-11-30 (section "Text repairs of §3–§5…") |
| D14 | §4.5 / Table 3 (Mem0) | | spaCy absent in the matched run, so Mem0's query-entity boost was off too; with Chroma (D4), Mem0 ranked by dense similarity alone | `rc4-run.log:267-268`; mem0 2.0.10 `memory/main.py:1581-1611` | text repaired 2026-11-30 (section "Text repairs of §3–§5…") |
| D15–D28 | §4.1–4.5 | | Reported by the audit, verified 2026-11-30 (see "Verification of the audit-only items"): Zep 0.27.2 default is a local 384-d embedder with extractors on (not OpenAI 1536-d); plan pre-specified "LoCoMo full" and LongMemEval n=100 shuffled (seed 42); plan required worst-case latency; "hardware declared per run" not in plan nor met (matched run on the author's Mac); "four runs" are five (generic re-run); LoCoMo lead +0.054 not +0.055; EverOS Gemini embedder is an override; the canonical k = 30 re-query has no code; agentmemory version unrecorded; Letta's agent-turn retrieval is the harness's choice; Mem0 telemetry disabled; (b)'s rationale; scorer's no re-pad detail | `scratchpad/audit-sec4a.md` | verified, see below |
| D29 | §4.6 ("its fusion is RRF plus a one-hop knowledge-graph term") | KG term in the scored nox-mem | The matched run had **no KG**: `NOX_RETRIEVAL_KG` defaults to 0 and is not set in `run_rc4_full.sh`; `rc4-nox-hybrid.db` has no KG table; `rc4-run.log` has no KG line. When on, the KG path multiplies by 1.5, it is not an added term | `git show a6e7e4d4:eval/q4-comparison/adapters/nox_mem.py` L100, L557-558; sqlite `immutable=1` query | text repaired 2026-11-30 (section "Text repairs of §3–§5…") |
| D30 | §4.7 (EverOS and Zep "not broken down by category") | no per-category breakdown | Their outputs carry per-query categories and `output-2026-09-10/_aggregate.md` prints a per-category table (with the old category map); audit: with the corrected map EverOS beats nox-mem in all 5 categories, Zep is below nox-mem in all 5 (to recompute) | `output-2026-09-10/_aggregate.md:31-33` | closed 2026-12-01: Table 8 now has EverOS and Zep columns from `paper/measurement/recompute-sep-categories.py` (reproduces Table 8 and Table 7 overall to 4 decimals); the audit's claim holds (EverOS above nox-mem in 5/5, by 0.134–0.155 [first written 0.133; the smallest margin is 0.133518, corrected 2026-12-02 by `paper/measurement/revision-number-sources.py`]; Zep below in 5/5, open-domain by 0.0014) |
| D31 | abstract, highlight 1, §1, §4.2, §4.6, §6.1, §7 ("EverOS cannot search without a cross-encoder re-ranker") | EverOS needs a re-ranker to search | True only of the **knowledge** surface we scored; EverOS's memory search runs keyword search with no embedding, re-ranker or LLM client | `.venv/.../everos/service/search.py:1-20` (KEYWORD works without the three clients) | closed 2026-12-01: abstract, highlight 1 and §1 now say the scored knowledge-search surface requires the re-ranker; §4.6 and §6.1 already did |
| D32–D48 | §4.6–4.8, Tables 8–9 | | Reported by the audit, verified 2026-11-30 (see "Verification of the audit-only items"): EverOS "exactly 50 hits" are 50 topics requested then collapsed; EverOS still needed three third-party credentials and a hosted re-ranker API (DeepInfra); EverOS and Zep runs overlapped on one host (latency window); Table 9 Zep services 3 not 2, Zep starts with a dummy key; §4.8 "not Docker" vs §4.3; Table 9 Mem0, Letta, EverOS and LightRAG rows not matching documented defaults; Table 9 "optional re-ranker" vs abstract; Table 9 nox-mem "one Node process" vs the scored Python path (see D9); Table 8 "numeric" has zero queries; Zep "none a retrieval failure" and "highest worker count" unverifiable; committed EverOS adapter is not the code that produced the output; §4.8 anecdotes thinly sourced | `scratchpad/audit-sec4b.md` §4-§20 | verified, see below |
| D49 | §5.1 ("no record documents how the queries were selected"), Table 4 row "Ablation set" (written in this revision) | selection undocumented | The set is **synthetic**: `paper/publication/baselines/entity_flavored_eval_set.py` (seed 42, `bc2591d5`, 2026-05-19) generates 500 chunks and 100 queries and picks gold "so a correctly-tuned hybrid pipeline (section_boost + …) would rank them higher"; "this eval REWARDS the boost stack". The section-boost finding is partly by construction | script docstring L10-60 | text repaired 2026-11-30 (section "Text repairs of §3–§5…") |
| D50 | §5.1 (0.6237, +78.8%, 0.3488) | headline of the ablation | The internal investigation rejected 0.6237 as a baseline (measured on `g5.db`, a production clone) and set 0.5845 on `entity-eval.db` (500 chunks) as the canonical baseline; no versioned result file holds 0.6237 | `docs/research/2026-05-20-g6-regression-investigation.md:11,128,131` | text repaired 2026-11-30 (section "Text repairs of §3–§5…") |
| D51–D68 | §5–7, end matter | | Reported by the audit, verified 2026-11-30 (see "Verification of the audit-only items"): §5.2 add-ons (MAP, KG+MAP, triple) ran with the cross-encoder on, and the GPT-4.1-mini cross-encoder result (multi-hop +4.02 pp, Overall −1.24 pp, Memory Awareness −6.55 pp) is not reported; "in this corpus" pain/recency shares come from the production store; EverMemBench is 62% multiple-choice by exact match, not only LLM-judged; judge model undisclosed (Gemini-2.5-flash); "every combination sub-additive" contradicts S2; HotPotQA comparator also on test split; Table 10 n = 100 is 25 queries cycled four times (n = 120 cycled KG pairs); §6.1 misdescribes the anti-cherry-pick rules and one was not followed; generative-AI declaration omits reviews by Anthropic models; "long queries" unsupported; embedding price not recorded; interval wording; §6.2 "two systems on separate databases" not true of scored Mem0; run dates; session-brief account is in S3 not S1; S4 verifier checks the report's §6; S4 plan is the 2026-11-08 revision; EverMemBench headline not recomputable from released files | `scratchpad/audit-sec5-7.md` | verified, see below |
| D69 | §2.3 ("its construction steps … add to the store without replacing the source passages"), §3.2 | nox-mem never replaces source passages | `nox-mem compact` ran every Sunday from April to October 2026 and replaced 10,204 chunks with 210 LLM summaries, deleting the originals; paused 2026-10-14 | `docs/DECISIONS.md:80` and D-2026-10-14 (L1980-1996) | text repaired 2026-11-30 (section "Text repairs of §3–§5…") |
| D70 | §3.3 (retrieval) | lexical + dense, RRF, near-duplicate removal by first 50 characters | Production search also ran an LLM query expansion on by default (`expansion_enabled` default true, up to two variants, so up to four fused lists), a `source_type` boost, and a 4-layer diversity filter (at most 2 results per file, 3 for entity files) | `nox-workspace/tools/nox-mem/src/search-expansion.ts:54-60,155-156`; `src/search-dedup.ts:2,34-36` | text repaired 2026-11-30 (section "Text repairs of §3–§5…") |
| D71–D86 | §1-3, §7, abstract | | Reported by the audit, verified 2026-11-30 (see "Verification of the audit-only items"): watcher is inotifywait with a 15 s rising-edge debounce on .md/.json (text: "2 seconds after its last write"); additive salience merged 2026-05-19 and `active` in production 2026-05-21, boosts on by default 19-21/05 without a shadow phase (contradicts "every change to the ranking runs first in a shadow mode"); `--as-of`/`--changed-since` exist only in the npm package from 2026-09-28, not in the production mirror; CLI and MCP showed no chunk id in the period; other items in the report | `scratchpad/audit-sec1-3.md` | verified, see below |

## Verification of the audit-only items (2026-11-30)

Step 3 of the order of work. Four read-only checks, one per audit report, each item traced to the
manuscript sentence and to a primary source (code at the run commit, git history, logs, per-query
outputs, the pinned third-party package). The audit was treated as a set of hypotheses. Reports kept
outside the repository, like the audit, in `~/Backups/paper1-ipm-revision-2026-11-29/auditoria/verificacao-2026-11-30/`
(sha256 prefix: `verify-sec1-3.md` 0757f67085d06d15, `verify-sec4a.md` 9a31a873896f8ae6,
`verify-sec4b.md` d65f4a65cec1b973, `verify-sec5-7.md` 890e69e5c9453057). Item numbers below are the
audit report's own; where the ledger already had a D-number it is given.

| report | items | confirmed | partly | refuted | unverifiable |
|---|---|---|---|---|---|
| §1–3 (`audit-sec1-3.md`) | 19 (2 = D69, D70, skipped) | 14 | 4 | 0 | canonical run only |
| §4.1–4.5 (`audit-sec4a.md`) | 20 | 15 | 5 | 0 | 0 |
| §4.6–4.8 (`audit-sec4b.md`) | 17 | 12 | 5 | 0 | 2 sub-claims |
| §5–7 (`audit-sec5-7.md`) | 19 + 2 | 13 | 6 | 0 | U1, U2 |

**Findings that change what the manuscript can claim** (all CONFIRMED unless marked):

- *The scored nox-mem* (1-3 D1, 4a D1, 4b D43; ledger D9): the §4 figures (0.5013) come from the
  harness's Python adapter (FTS5 with OR between tokens, unweighted BM25, dense leg, RRF; no salience,
  boosts, dedup filter or expansion), not from the npm package or production; no version recorded.
  Table 3 labels it "npm", Table 9 describes the npm product. Protocol v2 now also scores N-prod.
- *Watcher* (1-3 D4): inotifywait on `.md`/`.json`, 15 s leading-edge debounce, 2026-03-31 to
  2026-10-14; never "2 seconds after its last write".
- *Shadow gate* (1-3 D5, PARTLY): the additive salience and the boost stack went live default-on on
  2026-05-19, the mutex and per-file cap on 05-20/21, none through shadow; `NOX_SALIENCE_MODE=active`
  already ran on 05-19 (the ledger's 05-21 was late). "Every change to the ranking runs first in a
  shadow mode" is false for that period.
- *Undisclosed ranking parts* (1-3 D6, D7, D17): source-type boost, entity mutex, the 4-layer
  diversity filter (not only 50-character dedup), "last 7 days" applied to undated typed files.
- *Time filters and chunk ids* (1-3 D8, D9): `--as-of`/`--changed-since` exist only in npm from
  2026-09-28 (v3.4.0); CLI and MCP search showed no chunk id until 2026-11-07.
- *agentmemory* (4a D3): scored through BM25-only `/agentmemory/search`, not `/smart-search`; its
  ingest marks near-duplicates superseded (Jaccard > 0.7) and rewrites observation types to "fact".
- *Third-party defaults* (4a D5, D14): Zep 0.27.2 defaults to a local 384-d embedder with extractors
  on (harness: OpenAI 1536-d, extractors off, only the latter disclosed); EverOS 1.3.1 defaults to
  `Qwen3-Embedding-4B` (Gemini was an env override).
- *Plan vs runs* (4a D2, D9, D10, D12): plan public ~2026-06-30 (from commit messages), not before the
  runs; plan samples (LoCoMo full; LongMemEval n = 100, seed 42) and worst-case latency not met;
  "four runs" are five. LoCoMo lead recomputes to +0.0545 (+0.054, not +0.055) (4a D13).
- *EverOS execution* (4b D32, D33, D34, D47): 50 topics requested and collapsed to 10 documents, not
  "50 hits"; a Gemini key plus a DeepInfra key for a hosted re-ranker, neither named; EverOS and Zep
  ran overlapped on one host; the over-fetch/collapse code was first committed 26 minutes after the
  run ended, so the executed adapter is not recoverable from git.
- *Table 9* (4b D35–D43, mixed): Zep has 3 services and boots with any dummy key ("paid ... does not
  start without it" unsupported); Mem0, Letta (PARTLY), EverOS (PARTLY) and LightRAG (PARTLY) rows do
  not match documented defaults; Table 8 "numeric" has zero queries.
- *§5.2 add-ons* (5-7 D3): MAP, KG+MAP and triple ran with the cross-encoder on; MAP on GPT-4.1-mini
  (Overall −1.24 pp, multi-hop +4.02 pp, Memory Awareness −6.55 pp) is in S1/S2, not in §5.2.
- *EverMemBench scoring* (5-7 D4, D5, D19): 1,937 of 3,121 questions (62.1%) are multiple choice
  scored by letter match; the judge (gemini-2.5-flash) is not named; per-question files for the
  51.68% and 63.28% runs exist nowhere, so those figures cannot be recomputed. Comparability with the
  published MemOS row is UNVERIFIABLE (judge unknown).
- *Repetitions presented as samples* (5-7 D8): Table 10's n = 100 is 25 queries run four times; its
  KG row is 8 pairs run 15 times.
- *§6.1* (5-7 D9): the plan's rules are not "report every run"; worst-case latency and per-system
  per-category results are unmet.

**Where the audit was wrong or overreached:** "sub-additive" (§5.2) is right and S2's "additive" is
the error (5-7 D6); the rc4 `_aggregate.md` is stale and the manuscript's 0.4331 is right (1-3 D18);
the Mem0 2.x-signature adapter is in the repository, committed about 1 h 50 min after the run (4a D6,
PARTLY); Letta 0.6.6 has no archival-search endpoint, so the agent turn was the only path (4a D17);
Mem0 telemetry is already disclosed (4a D18); "separate databases" holds for Zep (5-7 D14); §6.3
already says the verifier checks the report's section (5-7 D17).

## Literature from IR/IS venues (2026-11-30)

Editor's comments 8 and 10. Candidates: the 25 of the owner's revision plan plus IP&M articles found
through Crossref (ISSN 0306-4573, 2025–2026). Each was read (full text for conference papers,
abstract for IP&M articles) before a citation was proposed; proposals and APA entries kept outside
the repository in `~/Backups/paper1-ipm-revision-2026-11-29/literatura-2026-11-30/`. 18 to cite, 4 of
them IP&M; 13 skipped with reasons (several candidates did not say what the plan expected).

Applied now, to §2 (text that does not depend on the new runs): Zerhoudi et al. (2026, SIGIR),
Xiong et al. (2026, ACL), Pan et al. (2025, ICLR; venue confirmed on OpenReview), Xu et al. (2026,
ACL), Mo et al. (2026, IP&M), Tan et al. (2025, Findings of ACL). Two §2 sentences contradicted by
the verification were repaired in the same edit: the shadow phase (§2.2; 1-3 D5) and "without
replacing the source passages" (§2.3; ledger D69), with "verbatim" changed to "as they were
ingested" (1-3 D16).

Pending, to place when the sections are rewritten (sentences ready in `lit-proposal.md`):
§3.3 or §6.2 — Wu & Wang (2026, IP&M) and Venktesh et al. (2026, SIGIR) on LLM query expansion,
beside the 3.11.2 diagnosis; §6.2 — Arjona-Giner et al. (2027, IP&M) on the
cost of LLM-based retrieval; §6.3 — Uddin et al. (2026), Z. He et al. (2026), Chen et al. (2026, WWW)
on how far back the benchmark evidence reaches (adding Z. He makes the Memory tax key "X. He et
al."); §6.4 — Uddin et al. (2026), Zhao et al. (2026), Ji et al. (2026). To confirm before
submission: AMA-Bench and MemoryArena proceedings entries, author-name order in Chain-of-Memory.

## Text repairs of §3–§5 and point fixes in §6–§7 and end matter (2026-11-30)

Applied from the verified items above and ledger rows D3–D6, D9–D14, D29, D31, D49, D50, D69, D70:
§3 opens by dating the system it describes (May–September 2026) and pointing to §4.1 for what each
comparison scored; watcher (15 s leading-edge, .md/.json, until 2026-10-14); ingest redaction and
encoding repair; full retention list, the override comment, and that retention deletes nothing;
the weekly compaction; FTS5 conjunction in the lexical layer; LLM query expansion on by default;
fusion key vs the 4-layer diversity filter; the "7 days" counted from source date; the source-type
delta and its entity condition; the vault-facts block; recency as a half-life; pain without an
interface until 2026-08-19; the shadow practice and its May 2026 bypass; the temporal filter only in
npm from 3.4.0; chunk ids in CLI/MCP from 2026-11-07. §4.1: repository private until about
2026-06-30, five departures from the plan stated up front. §4.2: the scored nox-mem is the harness's
retrieval core (no version recorded). Table 3 rebuilt (documented default and as run). §4.3: five
runs, hardware per run. §4.4: Letta's only search path; the k = 30 step rests on the report alone.
§4.5: +0.054; (a) the 2.x adapter committed after the run; (b) Chroma, no BM25, no entity boost,
raw passages, telemetry off; (e) store composition; closing sentence. §4.6: EverOS keys, LLM
extraction at ingest, re-ranker required only on the scored knowledge surface, 50 topics collapsed to
10 documents by code committed after the run, overlap with the Zep run; Zep at 96 workers, 47
failures described as measured, default embedder replaced. Table 8 numeric row. Table 9 rebuilt
from shipped configurations; §4.8 anecdotes attributed to working notes. §5.1: synthetic set built
for the boosts, no 0.6237 / +78.8% headline, used as a mechanism test only; production-store
shares. §5.2: 62.1% multiple choice, judge named, MemOS judge unknown, headline per-question files
not retained, section bypass ran with the cross-encoder (−1.24 / +4.02 / −6.55 pp), test-split
comparators, interval wording. Table 10 counts timings. §5.4: query lengths, cost at the recorded
$0.13. §6–§7 and end matter: point fixes only (anti-cherry-pick rules, Table 9 reading, harness
core, dates, verifier scope, shadow bypass, AI declaration incl. Fable and the Codex/Grok challenge,
S1/S3/S4 descriptions).

Still open, for the rewrite after the new runs: abstract, highlights and §1 (still say "cannot
search without a cross-encoder", "one process", "no third-party key"); §6 and §7 in full; Figure 1
(no query expansion, no diversity filter); per-category breakdown of EverOS and Zep with the
corrected map (D30, to compute); whether the 2026-05-29 latency run had query expansion on;
competing-interest declaration (U1: decided by the owner on 2026-11-30, 00:27 BRT: no mention of a
commercial plan, since the product was not built; the declaration stays as it is); supplement errata (S2 "additive" → "sub-additive"; S1/report items as
in the ledger) and the Zenodo technical report v1.0.6.

Errors introduced by the revision itself and caught before merge (part 1, #777): LongMemEval
300 = 10 cells × 30, not 12; highlight 5 "ranking gain" → "boost stack's gain"; "oracle is
easier to search" was unmeasured; "build notes" are not public; "written by the author" for the
internal sets had no record.

## Latency run of 2026-05-29: expansion was on (2026-12-01)

The open question "whether the 2026-05-29 latency run had query expansion on" is closed from the
production search log (`search_telemetry`, read-only). `benchmark/latency-cost/latency.py` called
the production `/api/search`; its results file is dated 2026-05-29 (BRT), and the log holds one burst
of 645 searches between 2026-05-30 02:17 and 02:47 UTC, against two background searches per hour on
either side. In that burst 259 searches were expanded (16 into two variants, 243 into three), 383
were skipped as shorter than three words, 3 fell back after `gemini_failed`. Mean latency 621 ms
expanded, 649 ms skipped (expansion runs beside the original searches). §5.4 now says the hybrid
path was timed with expansion on, with these counts. Table 10's numbers are unchanged.

**Placed 2026-12-01:** §4.6 — Oosterhuis et al. (2025, SIGIR) and Xiong et al. (2025, IP&M,
AFR-Rank) in the pipeline-confound paragraph, Rathee et al. (2025, SIGIR) after the cap of 50;
§5.2 — Z. Zhang et al. (2026, KDD), keyed with the initial because Y. Zhang et al. (2026) is already
cited. Four reference entries added in alphabetical position. Eight citations remain, all in
sections that wait for the new runs (§3.3/§6.2, §6.3, §6.4).

**Placed 2026-12-02 (the remaining eight):** §4.5.2 — Wu & Wang (2026, IP&M) and Venktesh et al. (2026,
SIGIR) beside the N-prod diagnosis, stated as reported in web search and with the measured effect
(+0.0766 on LoCoMo with the OR query); §6.2 — Arjona-Giner et al. (2027, IP&M), reframed for the tie;
§6.3 — Uddin et al. (2026), Z. He et al. (2026) and Chen et al. (2026, WWW) in one passage, with the
caution that Uddin's shares count the original benchmarks; §6.4 — Uddin et al. (2026), Zhao et al.
(2026) and Ji et al. (2026). The Memory-tax key is now "X. He et al. (2026)". MemoryArena, AMA-Bench
and Ji et al. are cited as arXiv: Crossref holds no proceedings record for them (queried 2026-12-02;
PMLR registers no DOIs). The literature numbers (2.7%, 94%, 85%, 23%) are sourced with their quotes in
`data/revision-number-sources-2026-12-02.json`.

**S2 erratum, 2026-12-01.** S2 is a verbatim copy, so it gets an erratum box like its earlier ones
instead of in-place edits: (R1) KG+MAP is sub-additive (+2.81 and +4.02 pp standalone, +4.04 pp
composed), not additive; (R2) the Wave C "+7.25 pp" ceiling is an F_MH level of about 7.25%, a lift
of about +4.04 pp from 3.21%. (R2) is new, found while placing (R1).

**Figure 1 redrawn, 2026-12-01.** It now shows what §3.3 describes: query expansion feeding the
lexical layer (on by default, May–September 2026), the lexical layer requiring every query word,
RRF over up to four lists, and the diversity filter after fusion. Caption updated to match.

**Abstract, highlights, §1 — the three wrong phrases, 2026-12-01.** "Cannot search without a
cross-encoder" (D31) now names the scored surface. "One process" is gone from the highlight; §1
says the query-serving process has the 399 MB resident set (Table 9 already lists the watcher and
scheduled jobs beside it). "Needs no third-party key when embeddings are switched off" became:
without a provider key it searches lexically only, and in the period described the lexical layer
required every query word. The numbers of the abstract, highlights and §1 still wait for the new runs.

## Protocol v2 results (2026-12-01)

All runs of protocol v2 finished with zero failures; the full read is in
`rc5-results-2026-12-01.md`, data in `data/rc5/`. With Mem0 on its default Qdrant store with BM25,
nox-mem and Mem0 tie overall (M1 − N-prod and M-default − N-prod: no difference shown); nox-mem is
ahead on LoCoMo, Mem0 with extraction on LongMemEval. The earlier matched lead (0.5013 vs 0.4331)
came mostly from the missing BM25 leg (M0 − M0-off = +0.056 [0.041; 0.070]). N-prod scores below
N-core (−0.047). Fact-to-source audit of M1: 44/60 supported (LoCoMo 24/40, LongMemEval 20/20);
the misattributions are ADDs stamped with the current document while the fact came from the last-10
message window (Mem0 2.0.10), single unblinded reader. **Next:** rewrite abstract, highlights, §1,
§4.5, §6, §7 from these numbers and place the eight remaining citations.
