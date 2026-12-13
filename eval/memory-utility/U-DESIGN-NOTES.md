# U, a lab study of memory utility: design notes for a future protocol

> **Notes for a future protocol, not a pre-registration.** Nothing here is approved, frozen or run, and no number or
> threshold below binds anyone. U comes, if at all, **after** the F0 need census of [`PROTOCOL.md`](PROTOCOL.md) v2,
> in its own protocol and its own review (PROTOCOL v2 §10 says what the census must show for U to keep priority).

Sources: v1 of the protocol (§2-§5, §7, §9, §12) and v1 `FEASIBILITY.md` (§1-§3), both at commit `4248b333` of this
branch; voice round 1 on v1, texts and receipts outside the repository in
`~/Backups/prereg-memory-utility-2026-12-13/voices-v1/` (Codex `codex-util-v1-full.md`; Grok `grok-*.out`, JSON
findings numbered here 1-10 in file order; Kimi `kimi-*.out`, from "Parecer independente"). `skill-eval-PROTOCOL.md`
is `../../note-unconsulted-memory/skill-eval-PROTOCOL.md`. Planning numbers: [`planning.py`](planning.py), output
[`planning-2026-12-13.json`](planning-2026-12-13.json).

## 1. The v1 design, condensed

**Question.** On frozen tasks, paired across arms, how much does memory change task success, and where is the value
lost? A U result speaks for the task population, one surface, one model, one store; transfer to real sessions is a
separate field stage.

**Surface and store.** Claude Code on the owner's Mac through the nox-mem MCP server (the only surface where searching
had a measured positive effect, `skill-eval-PROTOCOL.md` §8i). A frozen copy of a production daily snapshot (66,207
chunks on 2026-12-13, `../../audits/2026-12-13-notes-chunking-diagnostic.md` L113), one disposable copy per run:
MCP search records access counts that feed salience, so production is never opened.

**Strata.** M (memory-dependent: the answer or first action depends on a stored fact the prompt does not name) and G
(control: memory not needed, including requests near its scope). M sub-strata by gold kind (decision, lesson or
incident, preference or rule, entity, personal document, OCR, session) and a superseded family. Personal documents
and OCR are 41.0% and 16.3% of chunks (same audit, L150-151) and have no gold in any ruler.

**Task sources** (v1 `FEASIBILITY.md` §2): the skill-eval bank (40 K, 36 kept; post-selection for T2, smoke only);
the owner's own sessions (prospective anchor bank of 30-40, reported apart); VPS agent runs (not a U population);
synthetic tasks over the frozen store (confirmation bank; lexical leak and demand mismatch are its risks).

**Task form.** Answer-with-action: the first relevant decision is observable in the reply or in a call to a stubbed
tool that records and denies it (`../../eval/brief-action-probe/runtime/deny_hook.py`).

**Arms.** A no MCP; B MCP with T2 and the owner's scope; C as B plus a checkpoint hook that blocks the first relevant
action once (search first, or state a skip line); D as B plus the task's gold chunks in the first user turn, rendered
by the product's formatter; C′ as B plus the product's own search on the request, same channel and formatter as D.

**Outcomes.** Primary: task success on M, binary, criterion fixed per task, graded blind to arm by a model of another
family, verbatim-quote check. Secondary: correct first relevant action; on G, success, false triggers (any memory
call), token and time overhead; mechanics (search rate, search before action, skips, delivered characters, gets,
gold delivered); cost.

**Analysis.** Unit = task, bootstrap over tasks (clustered by source file), fixed sequence D − A then C − B, practical
threshold 0.10, G-success margin 0.10, token overhead ≤ 15%, false triggers ≤ +15 pp. Planning from the skill eval
(SD of per-task differences 0.36-0.49; replicas highly correlated, tasks buy almost everything): 102 tasks at SD
0.36 and 159 at 0.45 for δ = 0.10, two-sided 5%, power 80% (`planning-2026-12-13.json`, `power.tasks_mean_diff`).
Pilot 40 M + 20 G, 2 replicas; confirmation sized from the pilot SD.

**Gates (v1 §7).** G1 grader calibration; G2 leakage screen; G3 stream and telemetry agree; G4 pinned model; G5
failures ≤ 5% per arm; G6 isolation; G7 arm fidelity; G8 human agreement κ ≥ 0.6; G9 privacy.

**Cost** (v1 `FEASIBILITY.md` §3.2, measured US$ 0.070-0.106 per run on a 1,382-chunk store, US$ 0.15-0.40 assumed
on the 66k store): about US$ 175-1,180 notional end to end with 4 arms or with C′, plus under US$ 20 of grading;
6.5-11.5 engineering days (v1 `FEASIBILITY.md` §1.2, including V-live, now dropped). Not re-costed for the
corrections below (item 18).

## 2. Corrections from voice round 1 that a U protocol must carry

1. **Relabel the contrasts** (Codex Crítico 1; Grok 1; Kimi §1, item 1). D − A: oracle delivery of gold in the user
   turn against no MCP (not a ceiling: D can distract or anchor). B − A: the restored product in the harness. C − B:
   the effect of this checkpoint as a package (an instruction at the decision, an extra turn, a skip option, a chance
   to revise). D − C: a composite residual, not "retrieval loss". C − C′: two packages, not "query alone". Drop the
   promise of a partition; report D − B and C − A as well (Codex).
2. **C − B is the single confirmatory test**; D leaves the gating sequence (Codex Crítico 1; Grok 6: D − A > 0.10
   would pass almost always on pasted gold, so it screens nothing). D becomes a **ceiling gate**: D success on M ≥
   0.60, else the bank, gold, formatting or grader is broken and the result cannot be read as "memory has no value"
   (Kimi item 3).
3. **C′ is mandatory for any retrieval claim** (Kimi item 2; Grok 1). If the budget drops it before any result is
   read, freeze a reduced version that makes no retrieval or delivery claim. To compare queries, generate both
   before the reply, run them on the same frozen state and randomize which list reaches the same reader (Codex).
4. **Optional mechanism controls**, only if causal localization stays in the title (Codex Crítico 1): a neutral
   review block with the same timing and format as C; a placebo context for D (same origin, position, size and look,
   decisive fact removed) plus a no-context control; for retrieval, the natural list against the same list with one
   result replaced by valid evidence at a fixed position. Otherwise publish a descriptive sequence (attempts, full
   deliveries, successes by arm) with no causal attribution.
5. **Score the first committed action** (Codex Crítico 5). Success = correct simulated resolution up to the first
   commitment the policy released; a released material error fails even if retracted; an error blocked and corrected
   before exposure is a rescue. Record initial intent, the experimental block, the first action reaching the stub and
   the visible reply separately. Freeze a state machine (prior search, skip, parallel tools, second attempt, no new
   action, timeout, hook collisions; one global opportunity per run; the experimental block never replaces a safety
   denial; order by event; the search result must be available before the decision). A deterministic verifier on
   normalized arguments; rubrics that accept a correct alternative without reciting the fact; calibration of M and G
   separately with plausible negatives, stale facts, say-versus-do contradictions, wrongful refusals and success
   without citation. Adjudicate every `grader_invalid` before unblinding.
6. **Superseded family** (Grok 6): the criterion fails the old value and passes the new; if D fails calibration in
   that stratum, the stratum leaves the primary instead of reading as absence of value.
7. **Leakage screen** (Grok 7; Kimi item 4; Codex Crítico 3): 3 A runs per M task, excluded if ≥ 2 pass (the skill
   eval's rule); A floor ≤ 0.10 among kept tasks; all candidates reported; **never applied to G**, where passing
   without memory is the desired behaviour (at 0.9 per run a 2-of-2 rule would drop 81% of controls). The full bank
   is the main analysis and the filtered M is reported apart, or the restricted target is explicit and the excluded
   tasks run as a sensitivity.
8. **Lexical-leak rules** (Codex Crítico 3; Kimi §2 items 1-3, item 5; Grok 2). Generation blind to T2, C, D and any
   result; the extractor of facts is not the writer of requests, who sees a minimal scenario without the source
   sentence or the target value; every run of five consecutive content words shared with the gold is reviewed and
   any eight-token n-gram copied from it is banned, indispensable names excepted; shared rare words, exact sequences,
   the gold's lexical rank and explicit history mentions measured locally; overlap bands with a natural-request
   reference, quotas per band, the low band reported; paraphrase pairs with and without source vocabulary; a blind
   M/G classification of requests with names masked. The **primary is restricted to tasks that do not mention
   memory, nox, notes or recall**; overt-cue tasks are secondary. G is matched to M in project, entity, style, verb,
   length and specificity, including self-sufficient internal requests and requests where checking is reasonable
   but unnecessary.
9. **The owner reviews every confirmatory task** (gold, criterion, currency, M or G), not a sample (Kimi §2 item 6).
10. **Quotas frozen before generation** (Kimi §2 item 7; Codex Crítico 3): weights per kind (is "personal documents
    and OCR ≥ 20%" joint?), superseded share, explicit or implicit cue, near-scope controls, and the number of
    independent source files, with enough clusters for the cluster bootstrap; reserves and replacement order per
    stratum; pilot and confirmation split by source family, duplicates across OCR, notes and sessions included.
11. **Size by simulation, G guardrails included** (Codex Crítico 6; Kimi §3 items 1-2). Declare whether the power
    targets a true effect against zero or a lower bound above the threshold: for LB95 > 0.10 with a true 0.15 at SD
    0.45, about 636 tasks; the v1 δ = 0.10 line plans for a true 0.20 against a threshold of 0.10. Size G separately:
    157 pairs for a 0.10 margin at discordance 0.20 (`planning-2026-12-13.json`, `power.pairs_noninferiority`); 60
    pairs give about 41% power (Codex). One-sided 95% bounds for every guardrail; simulate the joint probability of
    meeting all limits under correlation, losses and a conservative SD; resample whole families within strata;
    conservative limits for rare events. If the cap prevents 80% joint power, declare the study exploratory.
12. **Promotion to the field** requires C − B LB95 > 0.10 **and** all guardrails (Kimi §3 item 1): G success LB >
    −0.10; false triggers UB ≤ +5 pp to promote, +15 pp only as a stop for unacceptable harm (Kimi §3 item 4); token
    overhead bounded on the mean as well as the median, with p90 and absolute tokens (Kimi §3 item 3; in the skill
    eval the median was +0.5% and the mean +19.6%, Codex Alto 7).
13. **Guardrails are not copied from T2** (Grok 5): pre-register C's message byte for byte, whether a skip counts as
    a trigger, the expected overhead of the extra turn; harm = G success and wrong actions, not compliance with the
    hook.
14. **Net effect uses the census prevalence** (Codex Alto 7): with 5% M, +15 pp on M and −2 pp on G, the net is
    −1.15 pp; break-even M share 11.8% (`f0-planning-2026-12-13.json`, `u_inputs`). A ceiling on total cost and
    latency is approved before any field stage; no extrapolation from the synthetic bank.
15. **Gates that separate connection, search, delivery and use** (Codex Alto 8). Separate counters for the agent's
    searches, automatic injections, gets, errors, refusals and repetitions; reconcile executed searches with
    attributed telemetry deltas; zero memory access in A. G7 compares against an independent, non-empty expected
    digest and checks what the client received; the transcript's `mcp_instructions_delta` now gives that per run
    (PROTOCOL v2 §2). Check that the decisive snippet survives every truncation and `get`. Freeze the handling of a
    failed gate and forbid selecting favourable reruns.
16. **Missing data** (Kimi §3 item 6; Codex Crítico 5): maximum rates per arm for `grader_invalid`, connection
    failures and quota `not_executed`; failure caused by the policy counts as failure; bounds analysis that blocks a
    decision if pessimistic and optimistic imputations disagree.
17. **Human sample covers G** (Kimi §3 item 5; Codex Crítico 5): stratified, fixed draw; κ ≥ 0.6 where defined, blind
    human adjudication otherwise. At 20% of 40 × 4 × 2 the pilot sample is 64 M replies, not about 50.
18. **Planning artifacts and costs** (Codex Alto 11; Kimi §3 item 7). `planning.py` and its output exist on this
    branch; the voices read the main clone, where they did not. The next review gets them in its working tree.
    Re-cost independent G, G grading, replacements, extra controls and the anchor bank (30-40 anchor tasks × 4 arms ×
    2 replicas are 240-320 runs, about US$ 36-48 at US$ 0.15, Codex Alto 11); reserve a tranche to measure the
    per-run cost on the private 66k store before any budget.
19. **Anchor bank** (Codex Alto 4): separate freeze dates for bank and confirmation; a consecutive or probabilistic
    draw fixed before any result; refusals and losses recorded; the snapshot is the latest completed before the
    request, with a maximum lag and a check that the gold was in it; derived chunks and duplicates removed; analysed
    apart; divergence read as a signal against generalization.
20. **Privacy harness rebuilt, not reused** (Codex Crítico 9; Kimi §4; Grok 9). Processes separated by capability;
    only the read tools needed and side-effect-free stubs; no prompt in argv; an in-memory parser before anything is
    written; no raw stream, `tool_input`, free stderr or tracing; directories 0700, files 0600; temporary databases
    destroyed after extraction, failures included; a data-flow matrix by destination, account and model (the agent's
    provider; Gemini for generation, grading and C′ query embeddings); no S2 or S4 material in external review
    rounds; `query_hash` omitted or replaced by a keyed HMAC in the study build; no digests of private texts in
    public manifests; a research-host copy only with encrypted transport, access control, retention and a deletion
    procedure; scans over the whole diff and CI logs; explicit owner authorization before personal-document or OCR
    text reaches the generator, or those strata excluded.
21. **Field stage after U** (Codex Alto 2): randomize B against C per new session (or per project-period if sessions
    contaminate each other), whole session, stratified by project and period, writes that affect later sessions
    documented; a resolution rubric blind to the search; G cost and harm; sample, deadline, reversal and inconclusive
    outcome fixed before deployment; otherwise call it adoption monitoring. Never infer real benefit by multiplying
    prevalence by a synthetic gain. Drop the causal reading of "0.75 in the lab against 0.053 in the field" (Kimi
    item 9): the field figure has unverified exposure (PROTOCOL v2 §4).

## 3. Open choices carried from v1 (starting points, not decisions)

v1 §12 recorded O1-O13 as accepted on 2026-12-13 11:25 BRT. v2 supersedes them for the protocol; for a future U they
are where a draft would start: surface Claude Code on the Mac (O1); synthetic confirmation bank, owner-anchored bank
apart, skill-eval bank for the smoke, personal documents and OCR at least 20% of M (O2, now subject to item 10);
frozen daily snapshot, fresh copy per run (O3); answer-with-action with stubbed tools (O4); checkpoint with a skip
line, C′ if the budget allows (O5, now subject to item 3); D in the user turn (O6); task success primary (O7);
thresholds of §1 (O8, now subject to items 11-13); pilot 40 M + 20 G (O9); Gemini only for generation and grading
(O10, now subject to item 20); V-live (O11, dropped for V-shadow in PROTOCOL v2 §7); census of 60 (O12, now
PROTOCOL v2 §5); caps after the smoke (O13).
